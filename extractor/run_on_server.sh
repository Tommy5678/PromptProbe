#!/bin/bash
# =====================================================================
# run_on_server.sh - runs the PromptProbe IDA extractor headless on every
# sample.  Runs on the machine with IDA (a Linux server in our setup).
#
# Expected layout on the server (copy the files there first, e.g. with scp):
#   ~/promptprobe/extractor/   promptprobe_extract.py lab4_plugin.py pp_core.py patterns.py (this file)
#   ~/promptprobe/bin/         S1.exe ... S5.exe
# Output:
#   ~/promptprobe/out/<sample>.json     extractor results
#   ~/promptprobe/logs/<sample>.log     IDA log (look here if a sample fails)
#
# Usage:  bash ~/promptprobe/extractor/run_on_server.sh            (all samples)
#         bash ~/promptprobe/extractor/run_on_server.sh S1         (one sample)
# =====================================================================
set -u
IDA_DIR=/tools/software/hex-rays/idapro/latest
PP="$HOME/promptprobe"
SCRIPT="$PP/extractor/promptprobe_extract.py"
OUT="$PP/out"; LOGS="$PP/logs"; DB="$PP/db"
mkdir -p "$OUT" "$LOGS" "$DB"

# IDA 9 has one 'idat'; older versions have idat (32-bit) / idat64.
IDAT="$IDA_DIR/idat"
[ -x "$IDAT" ] || IDAT="$IDA_DIR/idat64"
if [ ! -x "$IDAT" ]; then
    echo "ERROR: no idat / idat64 in $IDA_DIR. Contents:"; ls "$IDA_DIR"; exit 1
fi
[ -f "$SCRIPT" ] || { echo "ERROR: $SCRIPT not found"; exit 1; }

if [ $# -gt 0 ]; then
    SAMPLES=(); for s in "$@"; do SAMPLES+=("$PP/bin/$s.exe"); done
else
    SAMPLES=("$PP"/bin/*.exe)
fi

ok=0; fail=0
for exe in "${SAMPLES[@]}"; do
    name=$(basename "$exe" .exe)
    if [ ! -f "$exe" ]; then echo "[$name] missing: $exe"; fail=$((fail+1)); continue; fi
    # IDA writes its database next to the input file: work on a copy in db/
    cp "$exe" "$DB/$name.exe"
    rm -f "$DB/$name.i64" "$DB/$name.idb" "$OUT/$name.json"
    echo "[$name] running IDA headless ..."
    start=$(date +%s)
    TVHEADLESS=1 timeout 900 "$IDAT" -c -A -L"$LOGS/$name.log" \
        -S"$SCRIPT $OUT" "$DB/$name.exe" >/dev/null 2>&1
    took=$(( $(date +%s) - start ))
    if [ -f "$OUT/$name.json" ]; then
        echo "[$name] OK (${took}s) -> $OUT/$name.json"
        grep "\[PromptProbe\] summary" "$LOGS/$name.log" | tail -1
        ok=$((ok+1))
    else
        echo "[$name] FAILED (${took}s) - last lines of $LOGS/$name.log:"
        tail -25 "$LOGS/$name.log" 2>/dev/null
        fail=$((fail+1))
    fi
done
echo
echo "done: $ok ok, $fail failed. Results in $OUT"
