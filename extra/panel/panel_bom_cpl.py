"""BOM and placement (CPL) files for the panel, read from the panel board itself.

Every part on the panel has its own reference (C1 on the first board, C1_2 on the second), so no
designator repeats. The BOM has one line per stock part with all its references; the CPL one row per part.
Rotations and positions are turned into the fab's footprint frame with extra/panel/rotations.csv:
    CPL rotation = KiCad rotation - offset
    CPL position = KiCad origin + the origin shift, turned with the part."""
import csv, math, re, sys, collections
pcb, raw, bom_out, cpl_out = sys.argv[1:5]
rot_tab = {(r['kicad_footprint'], r['lcsc']): r for r in csv.DictReader(open('extra/panel/rotations.csv'))}
s = open(pcb).read()
parts = {}
for blk in re.split(r'\n\t\(footprint ', s)[1:]:
    name = re.match(r'"([^"]+)"', blk).group(1).split(':')[-1]
    ref = re.search(r'\(property "Reference" "([^"]*)"', blk).group(1)
    attr = re.search(r'\n\t\t\(attr ([^)]*)\)', blk)
    attr = attr.group(1).split() if attr else []
    if 'exclude_from_bom' in attr or 'dnp' in attr or 'board_only' in attr or ref.startswith('KiKit'):
        continue
    f = dict(re.findall(r'\(property "([^"]+)" "([^"]*)"', blk))
    if not f.get('LCSC') or not f.get('MPN'):
        sys.exit(f'{ref}: no stock number or MPN')
    if (name, f['LCSC']) not in rot_tab:
        sys.exit(f'{ref}: {name} / {f["LCSC"]} is not in extra/panel/rotations.csv; run fab_rotations.py and check it')
    if ref in parts:
        sys.exit(f'{ref}: reference used twice on the panel')
    parts[ref] = dict(value=f.get('Value', ''), fp=name, lcsc=f['LCSC'], mpn=f['MPN'])
nat = lambda r: [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', r)]
groups = collections.defaultdict(list)
for ref, p in parts.items():
    groups[(p['lcsc'], p['mpn'], p['fp'])].append(ref)
with open(bom_out, 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC', 'MPN'])
    for (lcsc, mpn, fp), refs in sorted(groups.items(), key=lambda kv: nat(sorted(kv[1], key=nat)[0])):
        vals = {parts[r]['value'] for r in refs}
        w.writerow([vals.pop() if len(vals) == 1 else mpn, ','.join(sorted(refs, key=nat)), fp, lcsc, mpn])
n = 0; turned = collections.Counter()
with open(raw) as fh, open(cpl_out, 'w', newline='') as out:
    w = csv.writer(out)
    w.writerow(['Designator', 'Val', 'Package', 'Mid X', 'Mid Y', 'Rotation', 'Layer'])
    for row in sorted(csv.DictReader(fh), key=lambda r: nat(r['Ref'])):
        p = parts.get(row['Ref'])
        if not p:
            continue
        t = rot_tab[(p['fp'], p['lcsc'])]
        r = float(row['Rot']); off = float(t['offset_deg']); sx = float(t['origin_dx_mm']); sy = float(t['origin_dy_mm'])
        c, sn = math.cos(math.radians(r)), math.sin(math.radians(r))
        dx, dy = sx * c + sy * sn, -sx * sn + sy * c          # footprint frame (y down) to board frame
        x = float(row['PosX']) + dx; y = float(row['PosY']) - dy   # the position file's Y points up
        w.writerow([row['Ref'], row['Val'], row['Package'], f'{x:.4f}', f'{y:.4f}', f'{(r - off) % 360:.1f}', row['Side']])
        n += 1
        if off or sx or sy: turned[row['Ref'].split('_')[0]] += 1
if n != len(parts):
    sys.exit(f'{len(parts)} parts on the panel but {n} placement rows')
print(f'BOM lines {len(groups)}; CPL rows {n}; unique references {len(parts)}; corrected: {sorted(turned)}')
