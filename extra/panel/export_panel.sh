#!/bin/bash
# Exports the panel's manufacturing files into mfg/<date>/.
# The panel itself is made with KiKit:  kikit panelize -p extra/panel/panelize.json <KiCad 10.0 copy of the board> <panel>
# (extra/panel/build_panel.sh does all of it).
set -e
cd "$(dirname "$0")/../.."
PCB=boards/ull-dragon-panel/ull-dragon-panel.kicad_pcb
OUT=mfg/$(date +%F)
rm -rf "$OUT"; mkdir -p "$OUT/gerbers"
kicad-cli pcb export gerbers --output "$OUT/gerbers" \
  --layers F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts \
  --subtract-soldermask --precision 5 "$PCB"
kicad-cli pcb export drill --output "$OUT/gerbers" --format excellon --drill-origin absolute \
  --excellon-units mm --excellon-zeros-format decimal --gerber-precision 5 "$PCB"
kicad-cli pcb export pos --output "$OUT/positions_raw.csv" --format csv --units mm --side both --exclude-dnp "$PCB"
python3 extra/panel/panel_bom_cpl.py "$PCB" "$OUT/positions_raw.csv" "$OUT/bom.csv" "$OUT/cpl.csv"
rm -f "$OUT/positions_raw.csv"
(cd "$OUT" && zip -q -r gerbers.zip gerbers)
ls "$OUT"
