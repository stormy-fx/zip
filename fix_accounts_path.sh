#!/usr/bin/env bash
# MIDXEMPIRE VPS — accounts fix (purane deployed bundle pe ek baar chalao)
#
# Problem: app data files apne modules/ folder me dhoondta hai, bundle
# root me nahi — isliye menu "accounts 0 · proxies 0 · map default"
# dikha raha tha.
#
# Ye script: modules/ me REAL data files rakhta hai (app ki asli working
# files) aur root wali files ko unke symlinks bana deta hai (taaki aap
# root se bhi dekh/edit kar sako). Idempotent — kitni baar bhi chalao.
#
# Chalao:  bash fix_accounts_path.sh
cd "$(dirname "$0")" || exit 1

for f in accounts.json map_config.json proxies.txt; do
    # 1) modules/ wala symlink hatao (asli file yahan rakhni hai)
    if [ -L "modules/$f" ]; then
        rm -f "modules/$f"
    fi
    # 2) root me real file ho to usse modules/ me shift karo
    if [ -f "$f" ] && [ ! -L "$f" ]; then
        if [ -s "modules/$f" ]; then
            # modules me pehle se real data hai — root wali copy ki zaroorat nahi
            rm -f "$f"
        else
            mv "$f" "modules/$f" 2>/dev/null || { cp "$f" "modules/$f" && rm -f "$f"; }
        fi
    fi
    # 3) root me symlink banao -> modules/ real file
    if [ -s "modules/$f" ]; then
        ln -sfn "modules/$f" "$f"
        echo "[OK] $f -> modules/$f  (app yahi file padhta/likhta hai)"
    else
        echo "[!] $f: kahin data nahi mila — app me iske bina counts 0 rahenge"
    fi
done

echo
echo "Ab chalao: bash start_vps.sh"
echo "Menu ab aapke accounts/proxies/map dikhayega."
