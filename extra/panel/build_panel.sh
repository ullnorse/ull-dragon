#!/bin/bash
# Rebuilds the 2-up 70 x 70 mm assembly panel from the board, checks it, and exports its files.
# KiKit runs from build/kikit-env, which extra/panel/setup_kikit_env.sh makes (and remakes if it is missing).
set -e
cd "$(dirname "$0")/../.."
[ -x build/kikit-env/kikit ] || bash extra/panel/setup_kikit_env.sh
KIKIT=build/kikit-env/kikit
SRC=boards/ull-dragon/ull-dragon.kicad_pcb
W=build/panel; P=boards/ull-dragon-panel
mkdir -p $W $P
rm -f $W/ull-dragon-k10.kicad_pcb
kicad-cli pcb downgrade --target 10.0 -o $W/ull-dragon-k10.kicad_pcb $SRC
rm -f $W/panel.kicad_pcb $W/~*.lck
$KIKIT panelize -p extra/panel/panelize.json $W/ull-dragon-k10.kicad_pcb $W/panel.kicad_pcb
# 3D models and the project footprint library live with the board; one reference per part
python3 extra/panel/rename_refs.py $W/panel.kicad_pcb $P/ull-dragon-panel.kicad_pcb
cp boards/ull-dragon/ull-dragon.kicad_dru $P/ull-dragon-panel.kicad_dru
python3 - <<'E'
import json
d=json.load(open('boards/ull-dragon/ull-dragon.kicad_pro'))
sev=d['board']['design_settings']['rule_severities']
# panel only: these compare one board's parts with the neighbouring board, the tabs and the rails
# (courtyards that reach past the board edge, the module's antenna keepout over the top rail)
for k in ('courtyards_overlap','npth_inside_courtyard','items_not_allowed'): sev[k]='ignore'
d['meta']['filename']='ull-dragon-panel.kicad_pro'
json.dump(d,open('boards/ull-dragon-panel/ull-dragon-panel.kicad_pro','w'),indent=2)
E
printf '(fp_lib_table\n\t(version 7)\n\t(lib (name "ull-dragon")(type "KiCad")(uri "${KIPRJMOD}/../ull-dragon/lib/ull-dragon.pretty")(options "")(descr "ull-dragon project footprints"))\n)\n' > $P/fp-lib-table
kicad-cli pcb drc --refill-zones --save-board --format json --severity-all -o $W/panel-drc.json $P/ull-dragon-panel.kicad_pcb
python3 -c "
import json,collections,sys;d=json.load(open('$W/panel-drc.json'))
c=collections.Counter(v['type'] for v in d['violations']);u=len(d.get('unconnected_items',[]))
print('panel DRC',dict(c),'unconnected',u); sys.exit(1 if (c or u) else 0)"
rm -f $W/~*.lck
bash extra/panel/export_panel.sh
python3 extra/panel/checks.py mfg/$(date +%F)
