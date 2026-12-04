"""Runs the checks an order needs and writes them down in mfg/<date>/checks.md:
board DRC with schematic parity, ERC, panel DRC, and the exported files against a fresh export.
Exits non-zero when anything fails."""
import collections, datetime, filecmp, json, os, re, subprocess, sys, tempfile
OUT = sys.argv[1]
BOARD = 'boards/ull-dragon/ull-dragon.kicad_pcb'; SCH = 'boards/ull-dragon/ull-dragon.kicad_sch'
PANEL = 'boards/ull-dragon-panel/ull-dragon-panel.kicad_pcb'
tmp = tempfile.mkdtemp(prefix='checks-', dir='build')
def run(*a): return subprocess.run(a, capture_output=True, text=True)
def drc(pcb, name, parity=False, pro=None):
    out = f'{tmp}/{name}.json'
    a = ['kicad-cli', 'pcb', 'drc', '--format', 'json', '--severity-all', '-o', out, pcb]
    if parity: a.insert(3, '--schematic-parity')
    run(*a); return json.load(open(out))
lines = []; ok = True
def rec(name, good, detail):
    global ok
    ok &= good; lines.append(f'- **{name}**: {"pass" if good else "FAIL"} - {detail}')

d = drc(BOARD, 'board', parity=True)
v, u, p = d['violations'], d.get('unconnected_items', []), d.get('schematic_parity', [])
rec('Board DRC', not (v or u or p), f'{len(v)} violations, {len(u)} unconnected, {len(p)} schematic parity')
run('kicad-cli', 'sch', 'erc', '--format', 'json', '--severity-all', '-o', f'{tmp}/erc.json', SCH)
e = sum(len(s.get('violations', [])) for s in json.load(open(f'{tmp}/erc.json')).get('sheets', []))
rec('Schematic ERC', e == 0, f'{e} violations')

d = drc(PANEL, 'panel')
v, u = d['violations'], d.get('unconnected_items', [])
rec('Panel DRC (panel project settings)', not (v or u), f'{len(v)} violations, {len(u)} unconnected')

# The panel project switches three checks off. Run them anyway and require that every hit is one that
# only a panel can produce; anything else fails.
pro = json.load(open('boards/ull-dragon-panel/ull-dragon-panel.kicad_pro'))
full = json.load(open('boards/ull-dragon/ull-dragon.kicad_pro'))
SWITCHED = ('courtyards_overlap', 'npth_inside_courtyard', 'items_not_allowed')
strict = f'{tmp}/strict'; os.makedirs(strict)
for ext in ('kicad_pcb', 'kicad_dru'):
    subprocess.run(['cp', f'boards/ull-dragon-panel/ull-dragon-panel.{ext}', f'{strict}/p.{ext}'])
sev = dict(full['board']['design_settings']['rule_severities'])
for k in SWITCHED: sev[k] = 'error'
full['board']['design_settings']['rule_severities'] = sev
json.dump(full, open(f'{strict}/p.kicad_pro', 'w'))
open(f'{strict}/fp-lib-table', 'w').write('(fp_lib_table\n\t(version 7)\n\t(lib (name "ull-dragon")(type "KiCad")(uri "' + os.path.abspath('boards/ull-dragon/lib/ull-dragon.pretty') + '")(options "")(descr ""))\n)\n')
d = drc(f'{strict}/p.kicad_pcb', 'panel-strict')
why = collections.Counter(); bad = []
def board_of(desc):
    m = re.search(r'\b[A-Z]+\d+_(\d)\b', desc); return m.group(1) if m else None
for x in d['violations'] + d.get('unconnected_items', []):
    t = x['type']; ds = [i['description'] for i in x['items']]; txt = x.get('description', '') + ' ' + ' / '.join(ds)
    kik = any('KiKit' in s for s in ds)
    boards = {'2' if r.endswith('_2') else '1' for r in re.findall(r"(?:Footprint|of) ([A-Z]+\d+(?:_2)?)\b", txt)}
    if t == 'npth_inside_courtyard' and kik: why['tab or tooling hole inside a courtyard that reaches past the board edge'] += 1
    elif t == 'courtyards_overlap' and (kik or len(boards) == 2): why['courtyard of one board over the neighbouring board or a rail fiducial (module antenna area)'] += 1
    elif t == 'items_not_allowed' and kik and 'Antenna' in txt: why['rail tooling hole or fiducial inside the module antenna keepout'] += 1
    elif t == 'items_not_allowed' and 'Antenna' in txt and len(boards) == 2: why['one board inside the neighbouring module antenna keepout'] += 1
    else: bad.append(f'{t}: {txt[:160]}')
rec('Panel DRC with the three switched-off checks on', not bad,
    (f'{len(bad)} not explained: ' + '; '.join(bad[:5])) if bad else 'every hit is a panel-only one: ' + '; '.join(f'{n} x {k}' for k, n in why.items()))

# exported files against a fresh export of the saved panel
fresh = f'{tmp}/fresh'; os.makedirs(fresh)
LAYERS = 'F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts'
run('kicad-cli', 'pcb', 'export', 'gerbers', '--output', fresh, '--layers', LAYERS, '--subtract-soldermask', '--precision', '5', PANEL)
run('kicad-cli', 'pcb', 'export', 'drill', '--output', fresh, '--format', 'excellon', '--drill-origin', 'absolute', '--excellon-units', 'mm',
    '--excellon-zeros-format', 'decimal', '--gerber-precision', '5', PANEL)
def body(f): return [l for l in open(f, errors='replace').read().splitlines() if not re.search(r'CreationDate|Created by|TF\.GenerationSoftware|^; DRILL file|^; #@! TF\.', l)]
diff = [f for f in sorted(os.listdir(fresh)) if not f.endswith('.gbrjob') and (not os.path.exists(f'{OUT}/gerbers/{f}') or body(f'{fresh}/{f}') != body(f'{OUT}/gerbers/{f}'))]
nfiles = len([f for f in os.listdir(fresh) if not f.endswith('.gbrjob')])
rec('Gerber and drill files against the panel board', not diff, f'{nfiles} files identical to a fresh export' if not diff else 'differ: ' + ', '.join(diff))
newer = os.path.getmtime(PANEL) >= os.path.getmtime(BOARD) and os.path.getmtime(PANEL) >= os.path.getmtime('extra/panel/panelize.json')
rec('Panel is newer than the board', newer, 'panel built after the last board save' if newer else 'rebuild the panel')
cpl = open(f'{OUT}/cpl.csv').read().splitlines()[1:]
refs = [l.split(',')[0] for l in cpl]
rec('CPL references', len(refs) == len(set(refs)), f'{len(refs)} rows, {len(set(refs))} unique references')
open(f'{OUT}/checks.md', 'w').write(f'# Order checks, {datetime.date.today()}\n\nRun by `extra/panel/checks.py` with kicad-cli ({run("kicad-cli","version").stdout.strip()}).\n\n' + '\n'.join(lines) + '\n')
print('\n'.join(lines)); subprocess.run(['rm', '-rf', tmp])
sys.exit(0 if ok else 1)
