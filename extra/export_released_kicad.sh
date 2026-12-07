#!/bin/bash
# Writes copies of the design in released KiCad file formats, each with its own symbol, footprint and
# 3D model libraries:
#   boards/ull-dragon-kicad10/  KiCad 10.0
#   boards/ull-dragon-kicad9/   KiCad 9.0 (also the copy to use with Altium Designer's KiCad importer)
# The design itself is kept in a KiCad 10.99 development build; rerun this after every design change.
# KiCad 9.0 is the oldest format kicad-cli can write. It drops only the "exclude from position file"
# flag on 9 parts, which matters only for our own order files (built from boards/ull-dragon/).
set -e
cd "$(dirname "$0")/.."
SRC=boards/ull-dragon
for V in 10 9; do
  OUT=boards/ull-dragon-kicad$V; T=build/kicad$V
  rm -rf $T $OUT; mkdir -p $T $OUT
  kicad-cli sch downgrade --target $V.0 --force -o $T/sch --libraries $SRC/lib $SRC/ull-dragon.kicad_sch
  kicad-cli pcb downgrade --target $V.0 --force -o $T/pcb/ull-dragon.kicad_pcb --libraries $SRC/lib $SRC/ull-dragon.kicad_pcb
  cp -r $T/sch/. $OUT/
  cp $T/pcb/ull-dragon.kicad_pcb $OUT/
  cp $SRC/fp-lib-table $SRC/sym-lib-table $SRC/ull-dragon.kicad_dru $OUT/
  [ -f $OUT/ull-dragon.kicad_pro ] || cp $SRC/ull-dragon.kicad_pro $OUT/
  echo "KiCad $V.0 copy written to $OUT"
done
