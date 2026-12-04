"""Works out, for every BOM part, how the fab's own footprint for that stock number is turned
relative to the KiCad footprint on the board, by lining up same-numbered pads.

  CPL rotation = KiCad rotation - offset        (offset: turn of the KiCad footprint that makes it
                                                 coincide with the fab's footprint at 0 degrees)

It also reports the shift between the two footprints' origins and, where the fab's symbol could be
read, pin names that differ from the schematic's. Fab footprints/symbols are fetched by stock number
with easyeda2kicad into build/fab-fp/ (cached). Writes extra/panel/rotations.csv."""
import csv, math, os, re, subprocess, sys
pcb = sys.argv[1] if len(sys.argv) > 1 else 'boards/ull-dragon/ull-dragon.kicad_pcb'
net = sys.argv[2] if len(sys.argv) > 2 else None
CACHE = 'build/fab-fp'
os.makedirs(CACHE, exist_ok=True)

def pads_of(text):
    out = {}
    for m in re.finditer(r'\(pad "?([^"\s)]*)"? (\w+) \w+\s*\(at ([-\d.]+) ([-\d.]+)', text):
        if m.group(2) == 'np_thru_hole' or not m.group(1):
            continue
        out.setdefault(m.group(1), []).append((float(m.group(3)), float(m.group(4))))
    return out

def fetch(lcsc):
    d = f'{CACHE}/{lcsc}'
    if not os.path.isdir(d + '.pretty'):
        subprocess.run(['easyeda2kicad', '--footprint', '--symbol', '--lcsc_id=' + lcsc, '--output', d, '--overwrite'],
                       capture_output=True, text=True)
    fp = os.listdir(d + '.pretty')
    sym = open(d + '.kicad_sym').read() if os.path.exists(d + '.kicad_sym') else ''
    return open(f'{d}.pretty/{fp[0]}').read(), fp[0], sym

def rot(p, th):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    return (p[0] * c + p[1] * s, -p[0] * s + p[1] * c)       # KiCad's sense: y down, positive = counter-clockwise

s = open(pcb).read()
parts = {}
for blk in re.split(r'\n\t\(footprint ', s)[1:]:
    name = re.match(r'"([^"]+)"', blk).group(1)
    f = dict(re.findall(r'\(property "([^"]+)" "([^"]*)"', blk))
    attr = re.search(r'\n\t\t\(attr ([^)]*)\)', blk)
    attr = attr.group(1).split() if attr else []
    if 'exclude_from_bom' in attr or 'dnp' in attr or not f.get('LCSC'):
        continue
    key = (name.split(':')[-1], f['LCSC'])
    parts.setdefault(key, {'refs': [], 'pads': pads_of(blk)})['refs'].append(f['Reference'])

pinnames = {}
if net:
    n = open(net).read()
    for m in re.finditer(r'\(node\s*\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)\s*\(pinfunction "([^"]*)"', n):
        pinnames.setdefault(m.group(1), {})[m.group(2)] = m.group(3)

rows = []
for (fpname, lcsc), p in sorted(parts.items(), key=lambda kv: kv[1]['refs'][0]):
    ftext, fabname, sym = fetch(lcsc)
    fab = pads_of(ftext)
    common = [k for k in p['pads'] if k in fab and len(p['pads'][k]) == 1 and len(fab[k]) == 1]
    note = ''
    if len(common) < 2:
        rows.append([p['refs'][0], fpname, lcsc, fabname, '', '', '', '', 'no common single pads: ' + ','.join(sorted(fab))[:60]]); continue
    kc = [p['pads'][k][0] for k in common]; fc = [fab[k][0] for k in common]
    kcx = (sum(x for x, _ in kc) / len(kc), sum(y for _, y in kc) / len(kc))
    fcx = (sum(x for x, _ in fc) / len(fc), sum(y for _, y in fc) / len(fc))
    best = None
    for th in (0, 90, 180, 270):
        err = 0
        for a, b in zip(kc, fc):
            r = rot((a[0] - kcx[0], a[1] - kcx[1]), th)
            err = max(err, math.hypot(r[0] - (b[0] - fcx[0]), r[1] - (b[1] - fcx[1])))
        if best is None or err < best[1]:
            best = (th, err)
    th, err = best
    # origin shift: where the fab footprint's origin sits, seen from the KiCad footprint's origin (KiCad footprint frame)
    ko = rot((-kcx[0], -kcx[1]), th)        # KiCad origin relative to pad centroid, turned into the fab frame
    shift_fab = (-fcx[0] - ko[0], -fcx[1] - ko[1])    # fab origin minus KiCad origin, fab frame
    shift = rot(shift_fab, -th)
    # pin names from the fab's symbol against the schematic's
    fabpins = dict((num, nm) for nm, num in re.findall(r'\(pin \w+ \w+[\s\S]*?\(name "([^"]*)"[\s\S]*?\(number "([^"]*)"', sym))
    ours = pinnames.get(p['refs'][0], {})
    diff = [f'{k}:{ours[k]}/{fabpins[k]}' for k in sorted(ours) if k in fabpins and ours[k] and fabpins[k]
            and re.sub(r'[^A-Z0-9]', '', ours[k].upper()) != re.sub(r'[^A-Z0-9]', '', fabpins[k].upper())]
    rows.append([p['refs'][0], fpname, lcsc, fabname, th, f'{err:.3f}', f'{shift[0]:.3f}', f'{shift[1]:.3f}',
                 ('pins ' + ' '.join(diff)) if diff else ('pins ok' if ours and fabpins else 'pins not compared')])
with open('extra/panel/rotations.csv', 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['first_ref', 'kicad_footprint', 'lcsc', 'fab_footprint', 'offset_deg', 'pad_fit_mm', 'origin_dx_mm', 'origin_dy_mm', 'pins'])
    w.writerows(rows)
for r in rows:
    print(' | '.join(str(x)[:44] for x in r))
