#!/bin/bash
# Makes build/kikit-env: everything KiKit needs to run here, without installing anything system-wide.
#   - KiKit itself comes from pipx (pipx install kikit==1.8.1 if it is missing).
#   - KiKit needs KiCad's pcbnew Python module, which Backplane's KiCad does not ship. The KiCad 10.0
#     package is downloaded from the apt source already configured on this machine and only unpacked.
#   - pcbnew's shared libraries (wxWidgets, OpenCascade ...) are linked from Backplane's own KiCad.
#   - KiKit imports wx for one cosmetic call; a two-line stand-in module covers it.
# Safe to re-run: it rebuilds the folder from scratch.
set -e
cd "$(dirname "$0")/../.."
ENV=$PWD/build/kikit-env
KIKIT_BIN=$(command -v kikit || true)
if [ -z "$KIKIT_BIN" ]; then pipx install kikit==1.8.1; KIKIT_BIN=$(command -v kikit); fi
KIKIT_PY=$(head -1 "$KIKIT_BIN" | sed 's/^#!//')
BP_CLI=${BACKPLANE_KICAD_CLI:-$(sed -n "s/^exec '\(.*\)' .*/\1/p" "$(command -v kicad-cli)")}
BP_LIB=$(dirname "$(dirname "$BP_CLI")")/lib
[ -d "$BP_LIB" ] || { echo "cannot find Backplane KiCad libraries (looked in $BP_LIB)"; exit 1; }
rm -rf "$ENV"; mkdir -p "$ENV/deb" "$ENV/deps" "$ENV/stub"
(cd "$ENV/deb" && apt-get download kicad >/dev/null && dpkg -x kicad_*.deb x && rm kicad_*.deb)
X=$ENV/deb/x
printf 'def DisableAsserts(*a, **k):\n    pass\n' > "$ENV/stub/wx.py"
export LD_LIBRARY_PATH=$X/usr/lib/x86_64-linux-gnu:$ENV/deps
for round in 1 2 3 4 5 6 7 8; do
  miss=$( (ldd "$X/usr/lib/python3/dist-packages/_pcbnew.so"; for f in "$ENV"/deps/* "$X"/usr/lib/x86_64-linux-gnu/*.so*; do [ -e "$f" ] && ldd "$f" 2>/dev/null; done) | awk '/not found/{print $1}' | sort -u)
  [ -z "$miss" ] && break
  for m in $miss; do [ -e "$BP_LIB/$m" ] && ln -sf "$BP_LIB/$m" "$ENV/deps/$m" || { echo "library $m not found"; exit 1; }; done
done
cat > "$ENV/kikit" <<W
#!/bin/bash
export LD_LIBRARY_PATH=$X/usr/lib/x86_64-linux-gnu:$ENV/deps
export PYTHONPATH=$X/usr/lib/python3/dist-packages:$ENV/stub
exec $KIKIT_PY $KIKIT_BIN "\$@"
W
chmod +x "$ENV/kikit"
"$ENV/kikit" --version
PYTHONPATH=$X/usr/lib/python3/dist-packages:$ENV/stub $KIKIT_PY -c "import pcbnew; print('pcbnew', pcbnew.Version())"
