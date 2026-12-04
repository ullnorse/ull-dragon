# Goal
A small ESP32-C6 dev board for learning, in the style of the Reil Industrial ESP32-C6 dev board but not a 1:1 copy, with sensors on board and dragon artwork in silk on the back.

# Parts
- Dev board: `boards/ull-dragon/` (name is a placeholder), schematic and layout done. Ordered assembled as the panel below.
- Assembly panel: `boards/ull-dragon-panel/`, two boards in a 70 x 70 mm panel with rails (generated; the fab's standard assembly needs it). To be ordered, assembled: 3 panels = 6 boards.

# Notes
- For personal use and learning, not for sale.
- USB-C for power and programming; no battery.
- Module ESP32-C6-MINI-1-N4, same as ull-pocket.
- Temperature/humidity sensor on board, same as ull-pocket (SHT40).
- Wants 9-axis motion sensing: BMI270 (accelerometer + gyroscope) plus a magnetometer.
- Two RGB LEDs placed like two eyes.
- Back silk: the Blue-Eyes Toon Dragon picture the owner supplied (`extra/art/dragon-source.png`), as one-colour art.
- Blue solder mask with white silk; silk should be fun and decorative. Back reads "Blue-Eyes White Dragon" and labels every pin.
- Header 3D models are left out of the 3D view.
- Form factor follows the Reil board: about 23 x 43 mm, module antenna overhanging the top, USB-C at the bottom, four corner holes. No side (Qwiic) connector; both headers are 12 pins.
- Ordering: the owner plans to use the fab the project is already set up for; headers are soldered by the owner, not the fab.
