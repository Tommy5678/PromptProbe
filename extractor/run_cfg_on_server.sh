#!/bin/bash
# =====================================================================
# run_cfg_on_server.sh - runs extractor/cfg_dump.py (control-flow dump) headless on every sample.
# Runs on the machine with IDA (a Linux server in our setup).  Same layout as run_on_server.sh:
#   ~/promptprobe/extractor/   cfg_dump.py promptprobe_extract.py lab4_plugin.py pp_core.py patterns.py (this file)
#   ~/promptprobe/bin/         S1.exe ... S20.exe
# Output:
#   ~/promptprobe/out_cfg/<sample>_cfg.json
#   ~/promptprobe/logs_cfg/<sample>.log
# Usage:  bash ~/promptprobe/extractor/run_cfg_on_server.sh            (all samples)
#         bash ~/promptprobe/extractor/run_cfg_on_server.sh S1 S7      (some samples)
# =====================================================================
set -u
IDA_DIR=/tools/software/hex-rays/idapro/latest
PP="$HOME/promptprobe"
SCRIPT="$PP/extractor/cfg_dump.py"
OUT="$PP/out_cfg"; LOGS="$PP/logs_cfg"; DB="$PP/db_cfg"
mkdir -p "$OUT" "$LOGS" "$DB"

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
    cp "$exe" "$DB/$name.exe"
    rm -f "$DB/$name.i64" "$DB/$name.idb" "$OUT/${name}_cfg.json"
    start=$(date +%s)
    TVHEADLESS=1 timeout 900 "$IDAT" -c -A -L"$LOGS/$name.log" \
        -S"$SCRIPT $OUT" "$DB/$name.exe" >/dev/null 2>&1
    took=$(( $(date +%s) - start ))
    if [ -f "$OUT/${name}_cfg.json" ]; then
        echo "[$name] OK (${took}s)"
        grep "\[cfg_dump\]" "$LOGS/$name.log" | tail -2
        ok=$((ok+1))
    else
        echo "[$name] FAILED (${took}s) - last lines of $LOGS/$name.log:"
        tail -25 "$LOGS/$name.log" 2>/dev/null
        fail=$((fail+1))
    fi
done
echo
echo "done: $ok ok, $fail failed. Results in $OUT"
