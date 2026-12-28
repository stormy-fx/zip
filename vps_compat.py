"""Load compiled Android/Termux .so modules on a stock x86_64 VPS.

Registers the Android extension suffixes with the import system (so
`import xnf_app` finds xnf_app.cpython-313-aarch64-linux-android.so) and
re-maps python interpreter spawns through qemu so worker subprocesses
also run inside the emulated runtime. On a native ARM64 machine this is
a no-op passthrough.
"""
import importlib.machinery as _machinery
import sys as _sys

_ANDROID_SUFFIXES = ('.cpython-313-aarch64-linux-android.so',
                     '.cpython-313-aarch64-linux-android_abi3.so')


def patch():
    missing = [s for s in _ANDROID_SUFFIXES
               if s not in _machinery.EXTENSION_SUFFIXES]
    if not missing:
        return False
    _machinery.EXTENSION_SUFFIXES[:0] = missing
    loader_details = [
        (_machinery.SourceFileLoader, _machinery.SOURCE_SUFFIXES),
        (_machinery.SourcelessFileLoader, _machinery.BYTECODE_SUFFIXES),
        (_machinery.ExtensionFileLoader,
         tuple(_machinery.EXTENSION_SUFFIXES)),
    ]
    _sys.path_hooks.insert(0, _machinery.FileFinder.path_hook(*loader_details))
    _sys.path_importer_cache.clear()
    try:
        import importlib
        importlib.invalidate_caches()
    except Exception:
        pass
    return True


def _maybe_install_spawn_shim():
    """Re-map interpreter spawns to [qemu, -L, glibc, python, ...] when
    running inside the bundled emulated runtime (env vars from start_vps.sh)."""
    import os as _os

    qemu = _os.environ.get('MIDX_EMU_QEMU')
    python = _os.environ.get('MIDX_EMU_PYTHON')
    glibc = _os.environ.get('MIDX_EMU_GLIBC')
    if not (qemu and python and _os.path.exists(qemu)
            and _os.path.exists(python)):
        return False
    prefix = [qemu, '-L', glibc, python] if (
        glibc and _os.path.exists(glibc)) else [qemu, python]

    interp_names = {'python', 'python3', 'python3.13'}
    try:
        interp_real = {_os.path.realpath(_sys.executable or '')}
    except Exception:
        interp_real = set()

    def _wrap(args):
        try:
            first = args[0]
            if isinstance(first, bytes):
                first = first.decode('utf-8', 'replace')
            if isinstance(first, str) and first:
                base = _os.path.basename(first)
                if base in interp_names or _os.path.realpath(first) in interp_real:
                    return prefix + list(args[1:])
        except Exception:
            pass
        return list(args)

    import subprocess as _subprocess
    if getattr(_subprocess.Popen, '_midx_shimmed', False):
        return True
    _orig_init = _subprocess.Popen.__init__

    def _popen_init(self, args, *a, **kw):
        try:
            if isinstance(args, (list, tuple)) and args:
                args = _wrap(args)
        except Exception:
            pass
        return _orig_init(self, args, *a, **kw)

    _subprocess.Popen.__init__ = _popen_init
    _subprocess.Popen._midx_shimmed = True
    return True


patch()
_maybe_install_spawn_shim()
