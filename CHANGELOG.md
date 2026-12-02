# Changelog

## 1.0.0 – 2026-12-02

First release.

- ESP32 + TTL→RS485 (auto flow control) DMX512 output via `andyboeh/esphome-dmx512` (pinned)
- `fixture-rgbw.yaml`: one RGBW light per fixture plus master dimmer, strobe, macro and speed channels,
  any start address and channel layout
- `party.yaml`: on-device party animation with ten saturated presets, fade/hold/brightness/random order
- Raw DMX channel tester, web UI on port 80 with local assets, all entity names as substitutions
- Longer DMX break/MAB (176/24 µs) for cheap PAR fixtures
- Home Assistant examples: party mode with a smart plug, fixture power that follows the lights
- Wiring diagram, parametric FreeCAD enclosure (snap-in boards) and termination-plug cap
