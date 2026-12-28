#!/usr/bin/env bash
# XNFXCRAFT OB56 — x86_64 VPS runtime setup (OFFLINE: sab archives bundled)
# Ek baar chalao:  bash setup_runtime.sh
set -e
cd "$(dirname "$0")"
BASE="$PWD"
case "$BASE" in
    /mnt/*) RT="$HOME/.midx_runtime" ;;
    *)      RT="$BASE/runtime" ;;
esac

ARCH=$(uname -m)
if [ "$ARCH" != "x86_64" ]; then
    echo "[!] Ye bundle x86_64 VPS ke liye hai (aapki machine: $ARCH)."
    echo "[!] ARM64 VPS ho to seedha chalao: python3 run_vps.py"
    exit 1
fi

echo "[1/4] qemu-aarch64 extract..."
if [ ! -x "$RT/qemu/usr/bin/qemu-aarch64" ]; then
    mkdir -p "$RT/qemu"
    tar xzf "$BASE/runtime/downloads/qemu-aarch64-9.1.2-r1.apk" -C "$RT/qemu" 2>/dev/null \
        || tar xf "$BASE/runtime/downloads/qemu-aarch64-9.1.2-r1.apk" -C "$RT/qemu"
fi
[ -x "$RT/qemu/usr/bin/qemu-aarch64" ] || { echo "[!] qemu extract FAIL"; exit 1; }
echo "      qemu ready"

echo "[2/4] Python 3.13 (aarch64) extract..."
if [ ! -x "$RT/python/bin/python3.13" ]; then
    mkdir -p "$RT/python"
    tar xzf "$BASE/runtime/downloads/py313.tar.gz" -C "$RT/python" --strip-components=1
fi
echo "      python ready"

echo "[3/4] glibc + libgcc extract..."
if [ ! -e "$RT/glibc/lib/aarch64-linux-gnu/libc.so.6" ]; then
    mkdir -p "$RT/libc6" "$RT/libgcc" "$RT/glibc/lib/aarch64-linux-gnu"
    dpkg -x "$BASE/runtime/downloads/libc6.deb" "$RT/libc6"
    dpkg -x "$BASE/runtime/downloads/libgcc.deb" "$RT/libgcc"
    cp -a "$RT/libc6/usr/lib/aarch64-linux-gnu/." "$RT/glibc/lib/aarch64-linux-gnu/"
    cp -a "$RT/libgcc/usr/lib/aarch64-linux-gnu/libgcc_s.so.1" \
        "$RT/glibc/lib/aarch64-linux-gnu/" 2>/dev/null || true
    ln -sfn ../lib/aarch64-linux-gnu/ld-linux-aarch64.so.1 "$RT/glibc/lib/ld-linux-aarch64.so.1"
    ln -sfn lib "$RT/glibc/lib64"
fi
echo "      glibc ready"

echo "[4/4] Library shims..."
mkdir -p "$RT/shim"
ln -sfn "$RT/python/lib/libpython3.13.so.1.0" "$RT/shim/libpython3.13.so"
ln -sfn "$RT/glibc/lib/aarch64-linux-gnu/libc.so.6" "$RT/shim/libc.so"
ln -sfn "$RT/glibc/lib/aarch64-linux-gnu/libc.so.6" "$RT/shim/libandroid-support.so"
ln -sfn "$RT/glibc/lib/aarch64-linux-gnu/libc.so.6" "$RT/shim/libandroid-posix-semaphore.so"
ln -sfn "$RT/glibc/lib/aarch64-linux-gnu/libc.so.6" "$RT/shim/libdl.so"
echo "      shims ready"

echo
echo "[OK] Setup complete!  Ab chalao:  bash start_vps.sh"
