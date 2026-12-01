"""Kehua Solar add-on for Home Assistant.

Reads the inverter data from the Kehua cloud (SolarWise app / energy.kehua.com portal)
and publishes it to Home Assistant with MQTT discovery.

Only the plant (station) that belongs to the configured account is read. If the account
can see more than one plant, nothing is read until `station_id` is set.
"""
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None

from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

API = "https://energy.kehua.com/necp"
# Fixed key used by the Kehua web portal itself to encrypt the password before login.
AES_KEY = b"clxslychxyl11988"
UA = "Mozilla/5.0 (Home Assistant add-on kehua_solar)"
BASE_T = "kehua_solar"
DRY_RUN = os.environ.get("KEHUA_DRY_RUN") == "1"  # prints instead of publishing (for testing)

OPTIONS_FILE = os.environ.get("KEHUA_OPTIONS", "/data/options.json")
OPT = json.load(open(OPTIONS_FILE, encoding="utf-8"))
STATION = int(OPT.get("station_id") or 0)
INTERVAL = max(2, int(OPT.get("interval_minutes", 5))) * 60
LANG = "pt" if str(OPT.get("language", "en")).lower().startswith("pt") else "en"


def _tz():
    name = os.environ.get("TZ")
    if name and ZoneInfo:
        try:
            return ZoneInfo(name)
        except Exception:  # noqa: BLE001
            pass
    return datetime.now().astimezone().tzinfo or timezone.utc


TZ = _tz()

# key -> (portal property, English name, Portuguese name, unit, device_class, state_class, diagnostic)
SENSORS = {
    "solar_power": ("pvActivePower", "Solar power", "Potência solar", "kW", "power", "measurement", False),
    "output_power": ("outputActivePower", "Grid output power", "Potência injetada na rede", "kW", "power", "measurement", False),
    "energy_today": ("dayElec", "Solar energy today", "Energia solar hoje", "kWh", "energy", "total_increasing", False),
    "energy_total": ("totalElec", "Solar energy total", "Energia solar total", "kWh", "energy", "total_increasing", False),
    "pv1_voltage": ("YC4520", "PV1 voltage", "PV1 tensão", "V", "voltage", "measurement", True),
    "pv1_current": ("YC4521", "PV1 current", "PV1 corrente", "A", "current", "measurement", True),
    "pv1_power": ("YC4522", "PV1 power", "PV1 potência", "kW", "power", "measurement", True),
    "pv2_voltage": ("YC4523", "PV2 voltage", "PV2 tensão", "V", "voltage", "measurement", True),
    "pv2_current": ("YC4524", "PV2 current", "PV2 corrente", "A", "current", "measurement", True),
    "pv2_power": ("YC4525", "PV2 power", "PV2 potência", "kW", "power", "measurement", True),
    "grid_voltage": ("YC4502", "Grid voltage", "Tensão da rede", "V", "voltage", "measurement", False),
    "grid_current": ("YC4503", "Grid current", "Corrente da rede", "A", "current", "measurement", False),
    "grid_frequency": ("YC4504", "Grid frequency", "Frequência da rede", "Hz", "frequency", "measurement", True),
    "power_factor": ("YC4519", "Power factor", "Fator de potência", None, "power_factor", "measurement", True),
    "internal_temperature": ("YC4534", "Internal temperature", "Temperatura interna", "°C", "temperature", "measurement", False),
    "heatsink_temperature": ("YC5504", "Heatsink temperature", "Temperatura do dissipador", "°C", "temperature", "measurement", True),
    "running_hours": ("YC4542", "Running hours", "Horas de funcionamento", "h", "duration", "total_increasing", True),
}
# Values forced to zero when the inverter is off (the cloud keeps repeating the last reading at night).
ZERO_WHEN_STOPPED = {"solar_power", "output_power", "pv1_power", "pv2_power", "pv1_current", "pv2_current", "grid_current"}
TEXT = {
    "en": {"device": "Kehua inverter", "last": "Last inverter reading", "running": "Generating"},
    "pt": {"device": "Inversor Kehua", "last": "Última leitura do inversor", "running": "Gerando"},
}[LANG]


def log(*a):
    print(datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S"), *a, flush=True)


class Kehua:
    def __init__(self, user, pwd):
        self.user, self.pwd, self.token = user, pwd, None

    def _enc(self, s):
        p = padding.PKCS7(128).padder()
        data = p.update(s.encode()) + p.finalize()
        e = Cipher(algorithms.AES(AES_KEY), modes.ECB()).encryptor()
        return base64.b64encode(e.update(data) + e.finalize()).decode()

    def _post(self, path, params, auth=True):
        h = {"User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded"}
        if auth:
            h["Authorization"] = self.token
        req = urllib.request.Request(API + path, data=urllib.parse.urlencode(params).encode(), method="POST", headers=h)
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode("utf-8")), r.headers

    def login(self):
        resp, hdr = self._post("/server-user/auth/web/login",
                               {"username": self.user, "password": self._enc(self.pwd)}, auth=False)
        if resp.get("code") != "0":
            raise RuntimeError(f"login failed: {resp.get('code')} {resp.get('message')}")
        self.token = hdr.get("Authorization") or resp["data"]["token"]
        log("login ok")

    def call(self, path, params):
        for attempt in range(2):
            if not self.token:
                self.login()
            try:
                resp, _ = self._post(path, params)
            except urllib.error.HTTPError as e:
                if e.code in (401, 403) and attempt == 0:
                    self.token = None
                    continue
                raise
            if resp.get("code") == "0":
                return resp.get("data")
            if attempt == 0:  # expired or invalid token: log in again
                log("cloud answered", resp.get("code"), resp.get("message"), "- logging in again")
                self.token = None
                continue
            raise RuntimeError(f"{path}: {resp.get('code')} {resp.get('message')}")


def find_station(k):
    """Returns the station id to read, or None.

    Never reads, logs or stores data from plants other than the account's own one.
    """
    if STATION:
        return STATION
    data = k.call("/server-maintenance/monitor/listStationInfoByCondition", {"pageNum": 1, "pageSize": 2}) or {}
    ids = [s.get("stationId") for s in data.get("result") or [] if s.get("stationId")]
    if len(ids) == 1:
        log("plant found automatically")
        return int(ids[0])
    if not ids:
        log("no plant found for this account")
    else:
        log("this account can see more than one plant. Set 'station_id' in the add-on configuration "
            "(the number shown in the portal address when you open your plant). Nothing will be read until then.")
    return None


def mqtt_client():
    import paho.mqtt.client as mqtt

    req = urllib.request.Request("http://supervisor/services/mqtt",
                                 headers={"Authorization": "Bearer " + os.environ["SUPERVISOR_TOKEN"]})
    with urllib.request.urlopen(req, timeout=30) as r:
        m = json.loads(r.read())["data"]
    if hasattr(mqtt, "CallbackAPIVersion"):  # paho 2.x
        cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="kehua_solar_addon")
    else:  # paho 1.x
        cli = mqtt.Client(client_id="kehua_solar_addon")
    cli.username_pw_set(m.get("username"), m.get("password"))
    cli.will_set(f"{BASE_T}/status", "offline", retain=True)
    cli.connect(m["host"], int(m["port"]))
    cli.loop_start()
    log("MQTT connected")
    return cli


class DryRun:
    def publish(self, topic, payload, retain=False):
        if "/config" not in topic:
            print("PUBLISH", topic, payload, flush=True)


def flatten(ycinfos):
    """Turns the portal answer into {property: value}."""
    out = {}
    for g in ycinfos or []:
        dp = g.get("dataPoint")
        points = dp if isinstance(dp, list) else [p for lst in (dp or {}).values() for p in lst]
        for p in points:
            try:
                out[p["property"]] = float(p["val"])
            except (TypeError, ValueError, KeyError):
                pass
    return out


def announce(cli, inv):
    sn = inv["sn"]
    dev = {"identifiers": [f"kehua_{sn}"], "name": TEXT["device"], "manufacturer": "Kehua Tech",
           "model": inv.get("deviceModel"), "serial_number": sn}
    st_t = f"{BASE_T}/{sn}/state"
    avail = f"{BASE_T}/status"
    for key, (_, en, pt, unit, dc, sc, diag) in SENSORS.items():
        cfg = {"name": pt if LANG == "pt" else en, "unique_id": f"kehua_{sn}_{key}", "state_topic": st_t,
               "value_template": "{{ value_json.%s }}" % key, "availability_topic": avail, "device": dev,
               "device_class": dc, "state_class": sc}
        if unit:
            cfg["unit_of_measurement"] = unit
        if diag:
            cfg["entity_category"] = "diagnostic"
        cli.publish(f"homeassistant/sensor/kehua_{sn}/{key}/config", json.dumps(cfg), retain=True)
    cli.publish(f"homeassistant/sensor/kehua_{sn}/last_reading/config", json.dumps({
        "name": TEXT["last"], "unique_id": f"kehua_{sn}_last_reading", "state_topic": st_t,
        "device_class": "timestamp", "value_template": "{{ value_json.last_reading }}",
        "availability_topic": avail, "device": dev, "entity_category": "diagnostic"}), retain=True)
    cli.publish(f"homeassistant/binary_sensor/kehua_{sn}/running/config", json.dumps({
        "name": TEXT["running"], "unique_id": f"kehua_{sn}_running", "state_topic": st_t,
        "value_template": "{{ 'ON' if value_json.running else 'OFF' }}", "device_class": "running",
        "availability_topic": avail, "device": dev}), retain=True)
    log("sensors announced for inverter", inv.get("deviceModel") or "")


def read_inverter(k, station, inv):
    rt = k.call("/server-maintenance/monitor/getDeviceRealtimeData", {"deviceId": inv["deviceId"], "stationId": station})
    vals = flatten((rt or {}).get("ycInfos"))
    reading = None
    try:
        reading = datetime.strptime(inv.get("updateTimeStr", ""), "%Y-%m-%d %H:%M:%S").replace(tzinfo=TZ)
    except (TypeError, ValueError):
        pass
    # When the inverter turns off (night) the cloud stops updating and repeats the last value:
    # if the reading is older than 20 minutes, power is considered zero.
    stopped = reading is None or datetime.now(TZ) - reading > timedelta(minutes=20)
    state = {}
    for key, (prop, *_r) in SENSORS.items():
        v = vals.get(prop)
        if v is None and prop == "dayElec":
            try:
                v = float(inv.get("dayElec") or 0)
            except (TypeError, ValueError):
                v = None
        if stopped and key in ZERO_WHEN_STOPPED:
            v = 0.0
        state[key] = v
    state["last_reading"] = reading.isoformat() if reading else None
    state["running"] = (not stopped) and (state.get("solar_power") or 0) > 0
    return state, stopped


def main():
    if not OPT.get("username") or not OPT.get("password"):
        log("set 'username' and 'password' (the same login used in the SolarWise app) in the add-on configuration")
        while True:
            time.sleep(3600)
    k = Kehua(OPT["username"], OPT["password"])
    cli = DryRun() if DRY_RUN else mqtt_client()
    announced = set()
    station = None
    while True:
        try:
            if station is None:
                station = find_station(k)
            if station is None:
                if DRY_RUN:
                    return
                time.sleep(max(INTERVAL, 1800))
                continue
            devs = k.call("/server-maintenance/monitor/listDeviceInfoByCondition",
                          {"stationId": station, "pageNum": 1, "pageSize": 20}) or {}
            inverters = [d for d in devs.get("result") or [] if d.get("sn") and d.get("deviceId")]
            if not inverters:
                raise RuntimeError("no inverter found in the plant")
            for inv in inverters:
                sn = inv["sn"]
                if sn not in announced:
                    announce(cli, inv)
                    announced.add(sn)
                state, stopped = read_inverter(k, station, inv)
                cli.publish(f"{BASE_T}/{sn}/state", json.dumps(state), retain=True)
                log(f"solar {state.get('solar_power')} kW | today {state.get('energy_today')} kWh | "
                    f"total {state.get('energy_total')} kWh" + (" | inverter stopped" if stopped else ""))
            cli.publish(f"{BASE_T}/status", "online", retain=True)
        except Exception as e:  # noqa: BLE001 - keep the service running and try again
            log("error:", repr(e))
        if DRY_RUN:
            return
        time.sleep(INTERVAL)


if __name__ == "__main__":
    sys.exit(main())
