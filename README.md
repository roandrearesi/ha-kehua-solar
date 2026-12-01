# Kehua Solar for Home Assistant

[![Add repository to my Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Froandrearesi%2Fha-kehua-solar)

Home Assistant add-on that shows the production of your **Kehua** solar inverter, using the same
login as the **SolarWise** app / **energy.kehua.com**.

*Português abaixo.*

## Sensors

Solar power · grid output power · energy today · energy total · PV1/PV2 voltage, current and power ·
grid voltage, current and frequency · power factor · internal and heatsink temperature ·
running hours · last reading · generating (on/off).

## Install

1. You need an MQTT broker (e.g. the *Mosquitto broker* add-on) and the MQTT integration.
2. Click the button above, or go to **Settings → Add-ons → Add-on store → ⋮ → Repositories** and add
   `https://github.com/roandrearesi/ha-kehua-solar`.
3. Install **Kehua Solar**, open **Configuration**, fill in your SolarWise username and password and
   start it.
4. The device appears under **Settings → Devices → MQTT**. For the Energy dashboard use
   **Solar energy total**.

See [DOCS.md](kehua_solar/DOCS.md) for all options.

## Privacy

- Your username and password are stored only in your Home Assistant and sent only to the Kehua cloud
  (`energy.kehua.com`).
- The add-on reads only your own plant. If the login can see more than one plant (installer
  accounts), it reads nothing until you set `station_id`.
- No data is sent anywhere else.

## Disclaimer

Unofficial project. Not made, endorsed or supported by Kehua. The cloud API may change at any time.

---

# Kehua Solar para Home Assistant

Add-on do Home Assistant que mostra a produção do seu inversor solar **Kehua**, usando o mesmo login
do app **SolarWise** / **energy.kehua.com**.

## Como instalar

1. Você precisa de um broker MQTT (por exemplo o add-on *Mosquitto broker*) e da integração MQTT.
2. Clique no botão acima, ou vá em **Configurações → Add-ons → Loja de add-ons → ⋮ → Repositórios** e
   adicione `https://github.com/roandrearesi/ha-kehua-solar`.
3. Instale o **Kehua Solar**, abra **Configuração**, coloque o usuário e a senha do SolarWise, escolha
   `language: pt` e inicie.
4. O aparelho aparece em **Configurações → Dispositivos → MQTT**. No painel de Energia use
   **Energia solar total**.

## Privacidade

- Seu usuário e senha ficam só no seu Home Assistant e só são enviados para a nuvem da Kehua.
- O add-on lê apenas a sua usina. Se o login enxergar mais de uma (contas de instaladora), ele não lê
  nada até você preencher `station_id`.
- Nenhum dado é enviado para outro lugar.

Projeto não oficial, sem relação com a Kehua.

## License

MIT
