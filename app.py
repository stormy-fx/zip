#!/usr/bin/env python3
"""Launch the compiled MIDXEMPIRE terminal — VPS version.

Termux wali app.py Termux-private-home check karti thi; VPS pe ye shim
seedha run_vps.py (hardening + supervisor + logs) ke through chalata hai.
"""
import run_vps  # noqa: F401  (import par hi hardening install ho jati hai)

if __name__ == '__main__':
    import sys
    import midx_app
    raise SystemExit(midx_app.main())
