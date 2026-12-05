#!/bin/bash
# Writes boards/ull-dragon-kicad10/: a copy of the design in KiCad 10.0 (stable) file format, with its
# own symbol, footprint and 3D model libraries, for people who use a released KiCad.
# The design itself is kept in a KiCad 10.99 development build; rerun this after every design change.
set -e
cd "$(dirname "$0")/.."
SRC=boards/ull-dragon; OUT=boards/ull-dragon-kicad10; T=build/kicad10
rm -rf $T $OUT; mkdir -p $T $OUT
kicad-cli sch downgrade --target 10.0 -o $T/sch --libraries $SRC/lib $SRC/ull-dragon.kicad_sch
kicad-cli pcb downgrade --target 10.0 -o $T/pcb/ull-dragon.kicad_pcb --libraries $SRC/lib $SRC/ull-dragon.kicad_pcb
cp -r $T/sch/. $OUT/
cp $T/pcb/ull-dragon.kicad_pcb $OUT/
cp $SRC/fp-lib-table $SRC/sym-lib-table $SRC/ull-dragon.kicad_dru $OUT/
[ -f $OUT/ull-dragon.kicad_pro ] || cp $SRC/ull-dragon.kicad_pro $OUT/
echo "KiCad 10.0 copy written to $OUT"
