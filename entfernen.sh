#!/bin/bash
# Entfernt den Launcher und stellt Leiste, Tastenkürzel und Passwort-Abfrage wieder zurück.
# Meldungen in der Sprache des Computers: s "Deutsch" "English" "Русский"
s() { case "${LANGUAGE:-${LC_ALL:-${LC_MESSAGES:-$LANG}}}" in de*) echo "$1" ;; ru*) echo "$3" ;; *) echo "$2" ;; esac; }
ZIEL="$HOME/.local/share/launcher-linux"
KONF="${XDG_CONFIG_HOME:-$HOME/.config}"
[ -f "$ZIEL/launcher.py" ] && /usr/bin/python3 -B "$ZIEL/launcher.py" --zurueckstellen
# Nur wenn das Passwort überhaupt abgeschaltet wurde
if [ -f "$ZIEL/passwort-weg.sh" ] && [ -f "$KONF/launcher-linux/sperre-vorher" ]; then
    bash "$ZIEL/passwort-weg.sh" --zurueck || exit 1
fi
for o in "$HOME/.config/mozilla/firefox" "$HOME/.mozilla/firefox" "$HOME/snap/firefox/common/.mozilla/firefox"; do rm -rf "$o/launcher-linux"; done
rm -f "$KONF/autostart/launcher-linux.desktop" "$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")/Launcher.desktop"
rm -rf "$ZIEL" "$KONF/launcher-linux"
s "Der Launcher ist entfernt." "The launcher has been removed." "Лаунчер удалён."
