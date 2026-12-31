#!/bin/bash
# Richtet den Launcher für den angemeldeten Benutzer ein. Geht auch zum Aktualisieren.
set -e
# Meldungen in der Sprache des Computers: s "Deutsch" "English" "Русский"
s() { case "${LANGUAGE:-${LC_ALL:-${LC_MESSAGES:-$LANG}}}" in de*) echo "$1" ;; ru*) echo "$3" ;; *) echo "$2" ;; esac; }
QUELLE="$(dirname "$(readlink -f "$0")")"
ZIEL="$HOME/.local/share/launcher-linux"
KONF="${XDG_CONFIG_HOME:-$HOME/.config}"

if [ "$(id -u)" = 0 ]; then s "Bitte ohne sudo starten." "Please run this without sudo." "Запустите без sudo."; exit 1; fi
if [ "$XDG_SESSION_TYPE" = wayland ]; then
    s "Achtung: Die Sitzung läuft mit Wayland. Bitte abmelden, beim Anmelden die normale Sitzung (X11) wählen und neu starten." \
      "This session uses Wayland. Please log out, choose the normal session (X11) when logging in and start again." \
      "Этот сеанс работает на Wayland. Выйдите, при входе выберите обычный сеанс (X11) и запустите снова."
    exit 1
fi

s "Jetzt kommt einmal die Frage nach dem Passwort dieses Computers (beim Tippen sieht man nichts)." \
  "You will now be asked once for the password of this computer (nothing is shown while you type)." \
  "Сейчас один раз спросят пароль этого компьютера (при вводе ничего не видно)."
sudo -v
sudo apt-get update || s "Hinweis: Die Paketliste konnte nicht ganz erneuert werden." \
    "Note: The package list could not be fully updated." "Внимание: список пакетов обновлён не полностью."
sudo apt-get install -y mpv python3-gi gir1.2-gtk-3.0 pulseaudio-utils x11-xkb-utils libxtst6

mkdir -p "$ZIEL" "$KONF/autostart" "$KONF/launcher-linux"
rm -f "$ZIEL"/maus-*.sh
cp "$QUELLE"/{launcher.py,aktualisieren.py,kurse.py,texte.py,system.py,wetter.py,youtube.py,x11.py,yt-dlp,start.sh,entfernen.sh,passwort-weg.sh} "$ZIEL/"
chmod +x "$ZIEL"/*.sh "$ZIEL/launcher.py" "$ZIEL/yt-dlp"

# ---------- Ohne Passwort? Nur auf ausdrücklichen Wunsch ----------
echo
s "Soll der Computer künftig OHNE Passwort starten und sich ohne Passwort entsperren?
Jeder, der an das Gerät kommt, kann dann alles darauf öffnen, auch Mail und WhatsApp.
Nur sinnvoll bei einem Gerät, das zu Hause steht. Der Launcher läuft auch mit Passwort." \
  "Should this computer start and unlock WITHOUT a password from now on?
Anyone who gets hold of the device can then open everything on it, including mail and WhatsApp.
Only sensible for a device that stays at home. The launcher also works with a password." \
  "Включать и разблокировать компьютер БЕЗ пароля?
Тогда любой, у кого он окажется в руках, откроет на нём всё, даже почту и WhatsApp.
Подходит только для компьютера, который стоит дома. Лаунчер работает и с паролем."
read -r -p "$(s "Passwort abschalten? [j/N]: " "Turn the password off? [y/N]: " "Отключить пароль? [д/N]: ")" OHNE || OHNE=""
case "$OHNE" in
j|J|ja|Ja|JA|y|Y|yes|Yes|YES|д|Д|да|Да|ДА)
    bash "$ZIEL/passwort-weg.sh" || s "Hinweis: Das Passwort konnte nicht abgeschaltet werden." \
        "Note: The password could not be turned off." "Внимание: пароль отключить не удалось." ;;
*)
    s "Am Passwort wird nichts geändert. Später geht es mit: bash passwort-weg.sh" \
      "The password setting is left as it is. You can change it later with: bash passwort-weg.sh" \
      "С паролем ничего не меняется. Позже можно: bash passwort-weg.sh" ;;
esac

# ---------- Wetter ----------
HAT_ORT="$(PYTHONPATH="$ZIEL" /usr/bin/python3 -B -c 'import system; print((system.lade()["ort"] or {}).get("name", ""))')"
echo
read -r -p "$(s "Stadt für das Wetter (jetzt: ${HAT_ORT:-keine}, Enter = so lassen): " \
    "Town for the weather (now: ${HAT_ORT:-none}, Enter = keep): " \
    "Город для погоды (сейчас: ${HAT_ORT:-нет}, Enter = оставить): ")" STADT || STADT=""
GEFUNDEN="$(s "Wetter für:" "Weather for:" "Погода для:")" NICHTS="$(s "Stadt nicht gefunden. Du kannst sie im Launcher beim Wetter eingeben." \
    "Town not found. You can enter it in the launcher under Weather." "Город не найден. Его можно ввести в лаунчере в разделе «Погода».")" \
STADT="$STADT" PYTHONPATH="$ZIEL" /usr/bin/python3 -B - <<'E'
import os, system, texte, wetter
werte = system.lade()
texte.nimm(werte["oberflaeche"])
if os.environ["STADT"].strip():
    try:
        orte = wetter.suche(os.environ["STADT"].strip())
    except Exception:
        orte = []
    if orte:
        werte["ort"] = orte[0]
        print(f"{os.environ['GEFUNDEN']} {orte[0]['name']} ({orte[0]['land']})")
    else:
        print(os.environ["NICHTS"])
system.sichere(werte)
E

EINTRAG="[Desktop Entry]
Type=Application
Name=Launcher
Exec=\"$ZIEL/start.sh\"
Icon=preferences-desktop
Terminal=false"
echo "$EINTRAG" > "$KONF/autostart/launcher-linux.desktop"
SCHREIBTISCH="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
if [ -d "$SCHREIBTISCH" ] && [ "$SCHREIBTISCH" != "$HOME" ]; then
    echo "$EINTRAG" > "$SCHREIBTISCH/Launcher.desktop"
    chmod +x "$SCHREIBTISCH/Launcher.desktop"
fi
echo
s "Fertig. Bitte den Computer jetzt neu starten, dann kommt der Launcher von allein.
Raus kommst du mit Strg+Umschalt+F12, wieder rein mit dem Symbol auf dem Schreibtisch." \
  "Done. Please restart the computer now, the launcher then starts by itself.
Leave it with Ctrl+Shift+F12, open it again with the icon on the desktop." \
  "Готово. Перезагрузите компьютер, лаунчер запустится сам.
Выйти: Ctrl+Shift+F12, вернуться: значок на рабочем столе."
