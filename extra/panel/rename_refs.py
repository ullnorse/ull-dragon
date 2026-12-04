"""Finishes KiKit's panel file: points 3D models at the board's library folder and gives every part
a reference of its own. The first board keeps the schematic's references (C1), the second gets _2
(C1_2), so no reference repeats on the panel and the first board still reads like the schematic."""
import re
import sys

src, dst = sys.argv[1:3]
s = open(src).read()
s = s.replace('${KIPRJMOD}/lib/', '${KIPRJMOD}/../ull-dragon/lib/')
s = re.sub(r'(\(property "Reference" "[A-Z]+\d+)_0"', r'\1"', s)
s = re.sub(r'(\(property "Reference" "[A-Z]+\d+)_1"', r'\1_2"', s)
open(dst, 'w').write(s)
