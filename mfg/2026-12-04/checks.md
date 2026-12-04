# Order checks, 2026-12-04

Run by `extra/panel/checks.py` with kicad-cli (10.99.0).

- **Board DRC**: pass - 0 violations, 0 unconnected, 0 schematic parity
- **Schematic ERC**: pass - 0 violations
- **Panel DRC (panel project settings)**: pass - 0 violations, 0 unconnected
- **Panel DRC with the three switched-off checks on**: pass - every hit is a panel-only one: 10 x rail tooling hole or fiducial inside the module antenna keepout; 2 x one board inside the neighbouring module antenna keepout; 3 x courtyard of one board over the neighbouring board or a rail fiducial (module antenna area); 26 x tab or tooling hole inside a courtyard that reaches past the board edge
- **Gerber and drill files against the panel board**: pass - 12 files identical to a fresh export
- **Panel is newer than the board**: pass - panel built after the last board save
- **CPL references**: pass - 78 rows, 78 unique references
