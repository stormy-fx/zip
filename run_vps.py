#!/usr/bin/env python3
"""MIDXEMPIRE — VPS entry point (x86_64 VPS pe qemu runtime se, ya ARM64 native).

  python run_vps.py                  -> console app (wahi menu)
  python run_vps.py --check          -> import test only (no UI)
  python run_vps.py --check-accounts [N|all] -> account health-check
                           (accounts_alive.json / accounts_dead.json banata hai)

Hardening layers (Termux build pe jo cheezein chhupi thi, VPS pe yahi kaam
karti hain):
  1. RLIMIT_NOFILE raise          -> bade account sets pe FD exhaustion nahi
  2. login()/grant() retry wrapper-> transient network/5xx fail pe bounded
                                     retry (2 extra, 2s/6s backoff)
  3. crash auto-restart supervisor-> app crash ho to 5 baar tak khud wapas
  4. session logs logs/ me        -> poora console output save
Proxy: protocol.login/grant me proxy param built-in hai — proxies.txt
(app khud load karta hai) ya HTTPS_PROXY env dono kaam karte hain.
"""
import os
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
os.chdir(BASE)

# ---- 1) FD limit raise ----
try:
    import resource
    _soft, _hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    _target = min(65535, _hard if _hard > 0 else 65535)
    if _soft < _target:
        resource.setrlimit(resource.RLIMIT_NOFILE, (_target, _hard))
except Exception:
    pass

sys.path.insert(0, str(BASE))          # vps_compat / run_vps helpers
import vps_compat  # noqa: F401  (android suffixes + spawn shim)
sys.path.insert(0, str(BASE / 'modules'))
sys.path.insert(0, str(BASE / 'pylibs'))

os.environ.setdefault('PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION', 'python')

# ---- manifest verify (patched modules ke hashes) ----
import hashlib  # noqa: E402
import json  # noqa: E402


def _verify_manifest():
    mpath = BASE / 'manifest.json'
    if not mpath.is_file():
        return
    try:
        manifest = json.loads(mpath.read_text(encoding='utf-8'))
    except Exception:
        print('[!] manifest.json padh nahi paye — skip')
        return
    bad = []
    for name, expected in manifest.items():
        p = BASE / 'modules' / name
        if not p.is_file():
            bad.append(name)
            continue
        if hashlib.sha256(p.read_bytes()).hexdigest() != expected:
            bad.append(name)
    if bad:
        print('[!] WARNING: ye modules manifest se match nahi karte '
              f'(modified/corrupt?): {", ".join(bad[:4])}{"..." if len(bad) > 4 else ""}')
        print('    (run phir bhi continue karega — VPS patched builds ke '
              'hashes bundled manifest me hain)')


_verify_manifest()

print('[*] Modules load ho rahe hain...')
try:
    import midx_app
    import protocol
    import engine as _engine
    import launcher_engine as _launcher
    import main as _mainmod
except Exception as exc:
    print('[!] module import FAIL:', exc)
    raise SystemExit(1)
print('[*] midx_app OK')


# ---- 2) login/grant hard-retry wrapper ----
def _install_login_hardening():
    hints = (
        'http 500', 'http 502', 'http 503', 'http 504',
        'internal server error', 'bad gateway', 'service unavailable',
        'gateway timeout', 'timeout', 'timed out',
        'connection reset', 'connection aborted', 'connection refused',
        'connection error', 'remote end closed', 'broken pipe',
        'temporarily unavailable', 'ssl', 'getaddrinfo', 'network',
    )
    extra = int(os.environ.get('XNF_LOGIN_RETRY', '2') or '2')
    waits = (2.0, 6.0, 12.0, 20.0)

    def _make(orig, label):
        def hardened(*a, **kw):
            attempt = 0
            while True:
                try:
                    return orig(*a, **kw)
                except Exception as exc:
                    low = str(exc).lower()
                    if attempt >= extra or not any(h in low for h in hints):
                        raise
                    wait = waits[min(attempt, len(waits) - 1)]
                    attempt += 1
                    print(f'[VPS-FIX] {label} fail ({str(exc)[:70]}); '
                          f'retry {attempt}/{extra} {wait:.0f}s baad...',
                          flush=True)
                    time.sleep(wait)
        return hardened

    patched = []
    for mod, fname in ((protocol, 'login'), (protocol, 'grant'),
                       (_engine, 'login'), (_launcher, 'login'),
                       (_mainmod, 'login')):
        orig = getattr(mod, fname, None)
        if orig is None:
            continue
        setattr(mod, fname, _make(orig, f'{mod.__name__}.{fname}'))
        patched.append(f'{mod.__name__}.{fname}')
    return patched


_patched = _install_login_hardening()
print('[*] VPS hardening ON: retry wrappers ->',
      ', '.join(_patched) if _patched else '(none found)')


# ---- 4) session log tee ----
class _Tee:
    def __init__(self, *streams):
        self._streams = streams

    def write(self, s):
        for st in self._streams:
            try:
                st.write(s)
            except Exception:
                pass
        return len(s)

    def flush(self):
        for st in self._streams:
            try:
                st.flush()
            except Exception:
                pass

    def isatty(self):
        return False

    @property
    def encoding(self):
        return getattr(self._streams[0], 'encoding', 'utf-8')


def _open_session_log():
    log_dir = BASE / 'logs'
    try:
        log_dir.mkdir(exist_ok=True)
        logs = sorted(log_dir.glob('vps_session_*.log'))
        for old in logs[:-9]:
            try:
                old.unlink()
            except Exception:
                pass
        stamp = time.strftime('%Y%m%d_%H%M%S')
        fh = open(log_dir / f'vps_session_{stamp}.log', 'a',
                  buffering=1, encoding='utf-8', errors='replace')
        return fh
    except Exception:
        return None


def _check_accounts(arg_n):
    """Account health-check: protocol.login(uid, pwd) per account."""
    import json as _json
    acc_path = BASE / 'accounts.json'
    try:
        accs = _json.load(open(acc_path, encoding='utf-8'))
    except Exception as exc:
        print(f'[!] accounts.json nahi padh paye: {exc}')
        raise SystemExit(1)
    todo = accs if arg_n == 'all' else accs[:max(1, int(arg_n))]
    print(f'[*] Account health-check: {len(todo)} / {len(accs)} test honge...')
    alive, dead = [], []
    for i, a in enumerate(todo):
        uid, pwd = a.get('uid'), a.get('password')
        try:
            protocol.login(uid, pwd)
            alive.append(a)
            tag = 'ALIVE'
        except Exception as exc:
            dead.append(a)
            tag = f'DEAD ({str(exc)[:48]})'
        print(f'  [{i + 1}/{len(todo)}] {uid} {tag}', flush=True)
        time.sleep(0.4)
    _json.dump(alive, open(BASE / 'accounts_alive.json', 'w'), indent=2)
    _json.dump(dead, open(BASE / 'accounts_dead.json', 'w'), indent=2)
    print(f'\n[OK] alive={len(alive)} dead={len(dead)}')
    print('    -> accounts_alive.json (ye chalte hain)')
    print('    -> accounts_dead.json  (ye dead hain)')
    print('    Alive list use karne ke liye:')
    print('       cp accounts_alive.json accounts.json')


if __name__ == '__main__':
    if '--check-accounts' in sys.argv:
        idx = sys.argv.index('--check-accounts')
        arg_n = sys.argv[idx + 1] if len(sys.argv) > idx + 1 else '100'
        _check_accounts(arg_n)
        raise SystemExit(0)

    if '--check' in sys.argv:
        print('[OK] Self-check pass — sab modules load ho gaye + hardening active.')
        raise SystemExit(0)

    _fh = _open_session_log()
    if _fh is not None:
        sys.stdout = _Tee(sys.__stdout__, _fh)
        sys.stderr = _Tee(sys.__stderr__, _fh)
        print(f'[VPS-FIX] session log: {_fh.name}')

    # ---- 3) crash auto-restart supervisor ----
    MAX_RESTARTS = int(os.environ.get('XNF_APP_RESTARTS', '5') or '5')
    restarts = 0
    while True:
        try:
            rc = midx_app.main()
        except KeyboardInterrupt:
            print('\n[*] Ctrl+C — band kar rahe hain.')
            rc = 0
        except SystemExit as exc:
            rc = exc.code if isinstance(exc.code, int) else 0
        except Exception:
            import traceback
            traceback.print_exc()
            rc = 70
        if rc in (0, None) or restarts >= MAX_RESTARTS:
            if rc not in (0, None):
                print('[!] App bar bar crash ho raha hai — restart limit '
                      f'({MAX_RESTARTS}) pura. Log dekho: logs/')
            raise SystemExit(0 if rc in (0, None) else int(rc))
        restarts += 1
        print(f'[VPS-FIX] app crash (rc={rc}) — 3s me wapas start '
              f'({restarts}/{MAX_RESTARTS})...', flush=True)
        time.sleep(3.0)
