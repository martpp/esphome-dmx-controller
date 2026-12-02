# ESPHome DMX Controller

[![CI](https://github.com/martpp/esphome-dmx-controller/actions/workflows/ci.yml/badge.svg)](https://github.com/martpp/esphome-dmx-controller/actions/workflows/ci.yml)

ESPHome firmware that turns an ESP32 and a cheap TTL→RS485 module into a DMX512 controller for
Home Assistant. Every DMX fixture becomes a normal RGBW light entity. A built-in party animation
slowly cross-fades all fixtures through color presets, and because it runs on the ESP itself the
fades stay smooth and in sync.

Built and tested with four inexpensive 8-channel RGBW PAR lights. The electronics cost a few euros,
plus a DMX cable. A snap-fit 3D printed case is on
[MakerWorld](https://makerworld.com/en/models/3730205-esphome-dmx-controller-case-esp32-rs485#profileId-4289437).

![Wiring](docs/wiring.png)

## Contents

- [Features](#features)
- [Hardware](#hardware)
- [Wiring](#wiring)
- [Installation](#installation)
- [Configuration](#configuration)
- [Party animation](#party-animation)
- [Home Assistant](#home-assistant)
- [Enclosure](#enclosure)
- [Troubleshooting](#troubleshooting)
- [Credits](#credits)
- [License](#license)

## Features

- **One RGBW light per fixture** in Home Assistant, with transitions and effects
  (strobe, flicker, random color, pulse)
- **The fixture's own channels** as number entities: master dimmer, strobe, macro/program, speed
- **Party animation on the ESP**: cross-fades through ten saturated presets. Most pair the
  fixtures two by two, some use four different colors. Fade time, hold time, brightness and
  random order are adjustable.
- **Raw channel tester** (`DMX Test Channel` / `DMX Test Value`) to find the channel layout of an
  unknown fixture
- **Web UI on port 80** with its assets stored in flash, so it also works without internet
- Any number of fixtures and any channel layout, through one small package per fixture
- **Every entity name is a substitution**, so the whole device can be renamed, e.g. into German
- Example automations:
  - party mode that also switches a smart plug for the fixtures
  - fixture power that follows the lights, so the fans are silent while nothing is lit

## Hardware

| Part | Notes |
|---|---|
| ESP32 DevKit (ESP32-WROOM-32, 30 or 38 pin) | any ESP32 with a free hardware UART |
| TTL → RS485 module with **automatic flow control** | the small 3.3 V/5 V modules with a 4-pin header (VCC/TXD/RXD/GND) and a screw terminal (A+/GND/B−); no DE/RE pin needed |
| DMX pigtail cable | 110 Ω DMX cable with a **female XLR** on one end, which plugs into the fixture's DMX IN |
| 4 short wires | ESP32 ↔ module |
| 120 Ω ¼ W resistor + male XLR | termination plug for the last fixture's DMX OUT |
| 5 V USB power supply | for the ESP32 |

A MAX3485 module with DE tied high also works and is the more robust choice for long cable runs.

## Wiring

| ESP32 | RS485 module | DMX cable |
|---|---|---|
| 3V3 | VCC | |
| GND | GND | |
| GPIO17 (TX2) | TXD | |
| GPIO16 (RX2) | RXD | |
| | A+ | XLR pin 3 (Data+) |
| | B− | XLR pin 2 (Data−) |
| | GND (sometimes labeled 地) | XLR pin 1 (shield) |

- **Power:** feed the module from **3V3**, not 5 V, so its logic levels match the ESP32.
- **Do not use TX0/RX0.** They carry the ESPHome log and the USB serial chip, so the fixtures would
  receive log text instead of DMX.
- **RXD:** DMX doesn't need it, but wire it anyway. The TXD/RXD labels on these modules are not
  consistent, and with both lines connected you can swap `dmx_tx_pin` and `dmx_rx_pin` in the YAML
  instead of resoldering.
- **A+/B−:** DMX core colors are not standardized. Check with a multimeter which core goes to XLR
  pin 2 and which to pin 3, or swap A+ and B− if the fixtures don't react. Swapping does no harm.
- **Chaining:** connect the fixtures in a daisy chain (controller → fixture 1 IN, fixture 1 OUT →
  fixture 2 IN, …) and put the 120 Ω termination plug into DMX OUT of the last one.

## Installation

1. Copy `esphome/dmx-controller.yaml` and the `esphome/dmx-controller/` folder into your ESPHome
   config directory, and rename the device file (e.g. `livingroom-dmx.yaml`).
2. Add the entries from `esphome/secrets.yaml.example` to your `secrets.yaml`. Generate the API key
   with `openssl rand -base64 32`.
3. Adjust `name` / `friendly_name` and the fixture packages (see below).
4. Flash once over USB: ESPHome dashboard → Install → Manual download, then flash the file with
   [web.esphome.io](https://web.esphome.io). Later updates go over the air.
5. Adopt the device in Home Assistant.

## Configuration

### Fixtures

Each fixture is one include of `fixture-rgbw.yaml`:

```yaml
packages:
  fx1: !include
    file: dmx-controller/fixture-rgbw.yaml
    vars: {n: 1, address: 1, ch_dimmer: 1, ch_r: 2, ch_g: 3, ch_b: 4, ch_w: 5,
           ch_strobe: 6, ch_mode: 7, ch_speed: 8, dimmer_default: 255, mode_default: 0}
```

- **`address`** is the DMX start address set on the fixture's display (`d001`, `d009`, …).
- **`ch_*`** are the channel numbers **from the fixture's manual**, where 1 is its first channel.
  The channel sent on the bus is `address + ch − 1`.
- **Example layout:** the device file uses the layout of the common 8-channel RGBW PAR
  ("DMX 2" / 8CH mode):

  | Ch | Function |
  |---|---|
  | 1 | master dimmer |
  | 2–5 | red, green, blue, white |
  | 6 | strobe (0–15 off) |
  | 7 | macro: 0–3 = DMX control, higher values = built-in colors/programs, 211–255 = sound mode |
  | 8 | program speed |

- **Addresses:** with 8 channels per fixture use 1, 9, 17 and 25. Put all fixtures on the same
  address if they should always show the same thing.
- **Unknown layout:** turn everything off, then set `DMX Test Channel` to 1, 2, 3 … and move
  `DMX Test Value` to see what each channel does. Most fixtures stay dark until the master dimmer
  is above 0.

### Options

Set these in the `substitutions:` of your device file. The defaults are in `dmx-controller/core.yaml`.

| Substitution | Default | Meaning |
|---|---|---|
| `dmx_tx_pin` / `dmx_rx_pin` | `GPIO17` / `GPIO16` | data pins; swap them if nothing reacts |
| `dmx_frame_channels` | `"64"` | channels per frame; must cover your highest channel |
| `dmx_refresh_ms` | `"100"` | keep-alive interval; changes are sent immediately |
| `dmx_break_us` / `dmx_mab_us` | `"176"` / `"24"` | break and mark-after-break, in µs |
| `status_led_pin` | `GPIO2` | on-board LED |

The break and mark-after-break are longer than the 92/12 µs minimum because some cheap fixtures
misread short breaks.

### Entity names (e.g. German)

All entity names are substitutions. Example for German:

```yaml
substitutions:
  label_fixture: "Scheinwerfer"
  label_master: "Master-Dimmer"
  label_strobe: "Strobe (Gerät)"
  label_macro: "Modus (Gerät)"
  label_speed: "Speed (Gerät)"
  label_fx_flicker: "Flackern"
  label_fx_random_slow: "Zufallsfarbe langsam"
  label_fx_random_fast: "Zufallsfarbe schnell"
  label_fx_pulse: "Pulsieren"
  label_party: "Party-Animation"
  label_party_random: "Party zufällige Reihenfolge"
  label_party_fade: "Party Überblendzeit"
  label_party_hold: "Party Haltezeit"
  label_party_brightness: "Party Helligkeit"
  label_group_fixtures: "Scheinwerfer"
  label_group_fixture_functions: "Geräte-Funktionen"
  label_all_off: "Alle Scheinwerfer aus"
  label_test_channel: "DMX Test Kanal"
  label_test_value: "DMX Test Wert"
  label_wifi_signal: "WLAN-Signal"
  label_ip: "IP-Adresse"
  label_restart: "Neustart"
```

## Party animation

`party.yaml` adds the switch **Party Animation** and its settings: fade time (default 6 s),
hold time (10 s), brightness and random order. When the animation starts, it switches off the
fixtures' own strobe and programs and raises the master dimmer. It then cross-fades all four
fixtures to the next preset at the same time.

The presets are a small table at the top of `party.yaml`, one row per preset with `{R, G, B, W}`
for fixtures 1–4. They use no white and at most two color channels per color, because anything
else looks washed out on these LEDs.

The animation expects fixtures 1 to 4 (`fx1_light` … `fx4_light`).

## Home Assistant

[`homeassistant/examples/automations.yaml`](homeassistant/examples/automations.yaml) contains two
automations:

- **Party mode:** switches on the smart plug of the fixtures, waits for them to boot and starts the
  animation. When the party ends, it fades the fixtures out and cuts their power.
- **Fixture power follows the lights:** the plug switches on as soon as a fixture is turned on, and
  off once all fixtures have been off for 2 minutes.

Keep the ESP32 itself on permanent power. That way it is always available in Home Assistant, and
the fixtures pick up the current state the moment they boot, because DMX is sent continuously.

## Enclosure

A 3D printed enclosure and a small termination-plug cap are on MakerWorld:
**[ESPHome DMX Controller Case – ESP32 + RS485](https://makerworld.com/en/models/3730205-esphome-dmx-controller-case-esp32-rs485#profileId-4289437)**

![Enclosure](docs/enclosure.png)

- **Mounting:** both boards **click in** with snap hooks, so there is no tape and no screws through
  the boards. The design is measured for an ESP32 DevKit 30-pin (51.8 × 28.2 mm) and an RS485 module
  of 42.6 × 15.8 mm.
- **Access:** USB stays reachable with the lid closed, and the lid has holes over the LED and the
  EN/BOOT buttons.
- **Strain relief:** a clamp bar screwed down over the DMX cable.
- **Size and screws:** 138.4 × 48 × 25.5 mm closed. You need 4 × M3×10 countersunk screws, plus
  2 × M3×12 with washers for the clamp bar.

![Termination cap](docs/terminator.png)

The termination cap is a clamshell split along the cable, so it closes around a cable that already
has its XLR plug. It snaps shut and takes a 2.5 mm cable tie as strain relief.

The parametric FreeCAD scripts and the STEP/STL files are in [`hardware/`](hardware); the script
comments are in German. To regenerate the enclosure, run `freecadcmd hardware/enclosure/dmx_gehaeuse.py`.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Fixture runs its sound/auto mode (it blinks when you tap it) | It receives no valid DMX. Check the TX pin (not TX0), swap `dmx_tx_pin`/`dmx_rx_pin`, swap A+/B−. |
| Fixture blinks white or shows random colors | It receives DMX, but the values land on the wrong channels. Check the fixture's channel mode (8CH) and the `ch_*` vars, and make sure no light effect is running. |
| Everything stays dark | The master dimmer is at 0, or the macro channel is outside its DMX range (0–3 on the example fixture). |
| Occasional flicker | Missing termination or a weak auto-direction module. Try with and without the 120 Ω plug, then another module or a MAX3485. |
| Colors look pale | The white channel is on. Set white to 0 for saturated colors. |

## Credits

- DMX output uses [andyboeh/esphome-dmx512](https://github.com/andyboeh/esphome-dmx512),
  pinned to a tested commit.

## License

[MIT](LICENSE): firmware, Home Assistant examples and CAD files.
