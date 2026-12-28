"""VPS checks for the compiled MIDXEMPIRE distribution; not tamper-proof.

Termux version PREFIX/private-home enforce karti thi — VPS pe wo checks
nahi chalte, isliye ye version sirf manifest (patched module hashes) +
requirements verify karta hai.
"""
import hashlib
import importlib
import importlib.metadata
import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODULES = {
    'httpx': 'httpx',
    'google-play-scraper': 'google_play_scraper',
    'pycryptodome': 'Crypto',
    'protobuf-decoder': 'protobuf_decoder',
    'protobuf': 'google.protobuf',
    'requests': 'requests',
    'aiohttp': 'aiohttp',
    'urllib3': 'urllib3',
}


def verify():
    manifest_path = ROOT / 'manifest.json'
    if not manifest_path.is_file():
        return
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    for name, expected in manifest.items():
        path = ROOT / 'modules' / name
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise RuntimeError('Compiled module missing or modified: ' + name)


def _parse_pkg_name(raw_line):
    line = raw_line.split('#', 1)[0].strip()
    if not line or line.startswith('-'):
        return None
    return re.split(r'[<>=!~;\s\[]', line, maxsplit=1)[0].strip()


def missing_requirements():
    missing = []
    req_file = ROOT / 'requirements.txt'
    if not req_file.is_file():
        return missing
    for raw in req_file.read_text(encoding='utf-8').splitlines():
        name = _parse_pkg_name(raw)
        if not name:
            continue
        try:
            importlib.metadata.version(name)
            mod_name = MODULES.get(name.lower())
            if mod_name and importlib.util.find_spec(mod_name) is None:
                missing.append(name)
        except (importlib.metadata.PackageNotFoundError, ImportError,
                ModuleNotFoundError, ValueError):
            missing.append(name)
    return missing


def ensure_requirements():
    """Bundled pylibs pe requirements already hain — sirf verify, pip
    install VPS pe offline fail hota isliye skip."""
    missing = missing_requirements()
    if missing:
        print('  WARNING: ye requirements bundled pylibs me nahi mile: '
              + ', '.join(missing), flush=True)
    return missing
