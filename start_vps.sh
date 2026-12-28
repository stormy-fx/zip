#!/usr/bin/env bash
# XNFXCRAFT OB56 — VPS starter (ARM64 modules under qemu, x86_64 VPS)
cd "$(dirname "$0")"
BASE="$PWD"
case "$BASE" in
    /mnt/*) RT="$HOME/.midx_runtime" ;;
    *)      RT="$BASE/runtime" ;;
esac

QEMU="$RT/qemu/usr/bin/qemu-aarch64"
PYBIN="$RT/python/bin/python3.13"

if [ ! -x "$QEMU" ] || [ ! -x "$PYBIN" ]; then
    echo "[!] Runtime abhi built nahi hai. Pehle chalao:  bash setup_runtime.sh"
    exit 1
fi

export LD_LIBRARY_PATH="$RT/shim${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export PYTHONHOME="$RT/python"
export PYTHONPATH="$BASE/pylibs:$BASE"
export PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python
export MIDX_EMU_QEMU="$QEMU"
export MIDX_EMU_PYTHON="$PYBIN"
export MIDX_EMU_GLIBC="$RT/glibc"

exec "$QEMU" -L "$RT/glibc" "$PYBIN" run_vps.py "$@"
