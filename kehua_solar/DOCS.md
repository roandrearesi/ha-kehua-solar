# Kehua Solar

Reads your Kehua inverter from the Kehua cloud (the same data you see in the **SolarWise** app or on
**energy.kehua.com**) and creates an inverter device in Home Assistant with sensors for power,
energy, PV strings, grid and temperatures.

## Requirements

- An **MQTT broker** in Home Assistant (for example the official *Mosquitto broker* add-on) and the
  **MQTT integration** set up.
- Your SolarWise / energy.kehua.com login.

## Configuration

| Option | What to fill in |
| --- | --- |
| `username` | Your SolarWise / energy.kehua.com login. |
| `password` | Your password. |
| `station_id` | Leave **0**. The add-on finds your plant by itself. Only fill it in if the log says your login can see more than one plant: open your plant on energy.kehua.com and copy the number from the address. |
| `interval_minutes` | How often to read the cloud (default 5; the cloud updates about every 5 minutes). |
| `language` | `en` or `pt` for the sensor names. |

## Energy dashboard

In **Settings → Dashboards → Energy → Solar production**, add the sensor **Solar energy total**
(*Energia solar total*).

## Notes

- At night the inverter switches off and the cloud keeps repeating the last values. When the last
  reading is older than 20 minutes, the power sensors show 0 and *Generating* turns off.
- Your login is only sent to the Kehua cloud. The add-on never reads plants other than yours.
- This is an unofficial add-on, not made or supported by Kehua.

---

# Kehua Solar (Português)

Lê o seu inversor Kehua pela nuvem da Kehua (os mesmos dados do app **SolarWise** ou do site
**energy.kehua.com**) e cria um aparelho no Home Assistant com sensores de potência, energia,
strings PV, rede e temperaturas.

## O que precisa

- Um **broker MQTT** no Home Assistant (por exemplo o add-on oficial *Mosquitto broker*) e a
  **integração MQTT** configurada.
- O seu login do SolarWise / energy.kehua.com.

## Configuração

| Opção | O que colocar |
| --- | --- |
| `username` | Seu login do SolarWise / energy.kehua.com. |
| `password` | Sua senha. |
| `station_id` | Deixe **0**. O add-on encontra sua usina sozinho. Só preencha se o log disser que o seu login enxerga mais de uma usina: abra sua usina no energy.kehua.com e copie o número que aparece no endereço. |
| `interval_minutes` | De quanto em quanto tempo ler a nuvem (padrão 5). |
| `language` | `pt` ou `en` para os nomes dos sensores. |

## Painel de Energia

Em **Configurações → Painéis → Energia → Produção solar**, adicione o sensor **Energia solar total**.

## Observações

- À noite o inversor desliga e a nuvem repete os últimos valores. Se a última leitura tiver mais de
  20 minutos, os sensores de potência mostram 0 e *Gerando* desliga.
- Seu login só é enviado para a nuvem da Kehua. O add-on nunca lê usinas que não são suas.
- Add-on não oficial, sem relação com a Kehua.
