MIDXEMPIRE — VPS-FRIENDLY VERSION (x86_64 VPS pe chalega)
=========================================================

Kya hai ye:
  Aapka upload kiya MIDXEMPIRE_PLAIN (Termux ARM64/Android build) ko
  x86_64 VPS pe chalayog banaya gaya:
   - saare 12 modules ko stock glibc pe chalayog banaya gaya
     (bionic version-tags + Android RELR ko standard me retag kiya)
   - poora ARM64 runtime BUNDLE kiya gaya hai (qemu + python3.13 + glibc
     + saare python libs) — VPS pe kuch download karne ki zaroorat NAHI
   - midx_guard ka Termux-only check neutralize (manifest hash-check ab
     patched modules ke hashes se hai)
   - run_vps.py me hardening layers (neeche dekho)

Chalane ka tarika (x86_64 VPS, root ki zaroorat NAHI):
  1) unzip MIDXEMPIRE_VPS_READY.zip
  2) cd MIDXEMPIRE_VPS
  3) bash setup_runtime.sh      (ek baar; sab bundled archives se banta hai)
  4) bash start_vps.sh          (console app khul jayega — wahi menu)

Self-check (app chalane se pehle confirm):
  bash start_vps.sh --check     -> "[OK] Self-check pass"

ARM64 VPS ho to (native, bina qemu):
  pip install requests urllib3 pycryptodome PySocks
  python3 run_vps.py

Menu (same as original):
  GEN · START · SET MAP · ADD IDS (menu v4.0)

Files:
  modules/                 -> 12 compiled modules (glibc-patched) + manifest
  modules/accounts.json    -> aapke saved accounts ({uid, password})
                              (APP YAHI FILE PADHTA/LIKHTA HAI!)
  modules/map_config.json  -> current map (Q07D64)
  modules/proxies.txt      -> proxy pool (protocol.login/grant proxy use
                              karte hain — VPS IP flag ho to yahan daalo)
  accounts.json, map_config.json, proxies.txt (root) -> modules/ wali
                              files ke symlinks (root se dekh/edit = same)
  pylibs/                  -> requests, urllib3, pycryptodome, PySocks (aarch64)
  runtime/                 -> setup_runtime.sh isme runtime banata hai
  logs/                    -> har session ka poora console log (VPS-FIX)
  app.py / midx_guard.py   -> VPS versions (Termux checks neutralized)

IMPORTANT — accounts kahan se load hote hain:
  App data files apne modules/ folder me dhoondta hai (module dir ke
  relative), CWD se NAHI. Isliye real files modules/ me hain.
  Menu ka ADD IDS aur SET MAP bhi modules/accounts.json aur
  modules/map_config.json ko hi update karta hai.

HARDENING LAYERS (run_vps.py):
  - login()/grant() retry wrapper -> network/5xx transient fail pe 2 extra
    retry (2s/6s backoff). Wrappers installed on: protocol.login,
    protocol.grant, engine.login, launcher_engine.login, main.login
  - FD limit 65535          -> bade account sets pe socket/FD exhaustion nahi
  - crash auto-restart      -> app crash ho to 5 baar tak khud wapas menu
                               (XNF_APP_RESTARTS se badhao)
  - session logs logs/ me   -> exact error line wahi milegi

ACCOUNT HEALTH-CHECK (dead accounts alag karo):
  bash start_vps.sh --check-accounts 100    -> pehle 100 test
  bash start_vps.sh --check-accounts all    -> poora list
  Result me banta hai:
    accounts_alive.json  -> ye chalte hain
    accounts_dead.json   -> ye dead hain
  Sirf alive chalane ke liye:
    cp accounts_alive.json accounts.json   (backup pehle le lena)

  (Live test: aapke zip ke 5 accounts me 4 ALIVE mile — 1111111111 wala
   placeholder DEAD tha.)

Tunables (env, sab optional):
  XNF_LOGIN_RETRY=2     -> login wrapper ke extra retries
  XNF_APP_RESTARTS=5    -> crash auto-restart count
  HTTPS_PROXY=...       -> oauth/major proxy se jayenge (game TCP/UDP direct)

NOTES:
  - x86_64 VPS pe ye qemu-user emulation se chalta hai (thoda slow chal
    sakta hai, kaam pura karta hai)
  - Original COMPILED_README.txt bhi bundled hai (Termux instructions)
  - Agar error aaye: logs/ me latest vps_session_*.log kholo — exact
    ERROR line wahi hoti hai
