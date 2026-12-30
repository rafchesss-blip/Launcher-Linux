#!/bin/bash
# Startet den Launcher. Nach einem Absturz startet er neu, nach Strg+Umschalt+F12 nicht.
cd "$(dirname "$(readlink -f "$0")")" || exit 1
exec 9>"${XDG_RUNTIME_DIR:-/tmp}/launcher-linux-$(id -u).lock"
flock -n 9 || exit 0
for versuch in 1 2 3 4 5; do
    /usr/bin/python3 launcher.py 9>&- && exit 0
    sleep 2
done
/usr/bin/python3 launcher.py --zurueckstellen 9>&-
exit 1
