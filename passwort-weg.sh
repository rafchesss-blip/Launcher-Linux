#!/bin/bash
# Schaltet die Passwort-Abfrage beim Einschalten und beim Entsperren ab und schreibt auf, was gefunden wurde.
# Rückgängig:  bash passwort-weg.sh --zurueck
# Meldungen in der Sprache des Computers: s "Deutsch" "English" "Русский"
s() { case "${LANGUAGE:-${LC_ALL:-${LC_MESSAGES:-$LANG}}}" in de*) echo "$1" ;; ru*) echo "$3" ;; *) echo "$2" ;; esac; }
KONF="${XDG_CONFIG_HOME:-$HOME/.config}/launcher-linux"
MERK="$KONF/sperre-vorher"
ETC="${ETC:-/etc}"
ICH="$(id -un)"
BERICHT="$HOME/passwort-bericht.txt"
[ "$(id -u)" = 0 ] && { s "Bitte ohne sudo starten." "Please run this without sudo." "Запустите без sudo."; exit 1; }
s "Falls gefragt wird: einmal das Passwort dieses Computers eingeben (beim Tippen sieht man nichts)." \
  "If asked, enter the password of this computer once (nothing is shown while you type)." \
  "Если спросят, один раз введите пароль этого компьютера (при вводе ничего не видно)."
sudo -v || { s "Ohne Passwort geht es nicht weiter." "This cannot continue without the password." "Без пароля продолжить нельзя."; exit 1; }
mkdir -p "$KONF"; touch "$MERK"

if [ "$1" = --zurueck ]; then
    while read -r schema name wert; do [ -n "$name" ] && gsettings set "$schema" "$name" "$wert"; done < "$MERK"
    if command -v xfconf-query >/dev/null; then
        xfconf-query -c xfce4-screensaver -p /lock/enabled -s true 2>/dev/null
        xfconf-query -c xfce4-power-manager -p /xfce4-power-manager/lock-screen-suspend-hibernate -s true 2>/dev/null
    fi
    sudo rm -f "$ETC/lightdm/lightdm.conf.d/90-launcher-linux.conf" "$ETC/sddm.conf.d/90-launcher-linux.conf"
    for d in "$ETC/lightdm/lightdm.conf" "$ETC/gdm3/custom.conf"; do [ -f "$d.vor-launcher" ] && sudo mv "$d.vor-launcher" "$d"; done
    [ -f "$KONF/gruppe-neu" ] && sudo gpasswd -d "$ICH" nopasswdlogin
    rm -f "$MERK" "$KONF/gruppe-neu"
    s "Die Passwort-Abfrage ist wieder an." "The password prompt is on again." "Запрос пароля снова включён."; exit
fi

# ---------- Entsperren (Cinnamon, MATE, GNOME, Xfce) ----------
sperre() {
    local alt; alt="$(gsettings get "$1" "$2" 2>/dev/null)" || return 0
    grep -q "^$1 $2 " "$MERK" || echo "$1 $2 $alt" >> "$MERK"
    gsettings set "$1" "$2" "$3"
}
sperre org.cinnamon.desktop.screensaver lock-enabled false
sperre org.cinnamon.desktop.lockdown disable-lock-screen true
sperre org.cinnamon.settings-daemon.plugins.power lock-on-suspend false
sperre org.mate.screensaver lock-enabled false
sperre org.mate.lockdown disable-lock-screen true
sperre org.mate.power-manager lock-blank-screen false
sperre org.mate.power-manager lock-suspend false
sperre org.mate.power-manager lock-hibernate false
sperre org.gnome.desktop.screensaver lock-enabled false
sperre org.gnome.desktop.screensaver ubuntu-lock-on-suspend false
sperre org.gnome.desktop.lockdown disable-lock-screen true
sperre apps.light-locker lock-on-suspend false
sperre apps.light-locker lock-on-lid false
sperre apps.light-locker lock-after-screensaver 'uint32 0'
if command -v xfconf-query >/dev/null && [[ "$XDG_CURRENT_DESKTOP" == *XFCE* ]]; then
    xfconf-query -c xfce4-screensaver -p /lock/enabled -n -t bool -s false
    xfconf-query -c xfce4-power-manager -p /xfce4-power-manager/lock-screen-suspend-hibernate -n -t bool -s false
fi

# ---------- Einschalten ----------
# Setzt Zeilen im Abschnitt [$2] der Datei $1. Alte Fassungen derselben Zeilen fallen weg.
setze_datei() {
    local datei="$1" abschnitt="$2" neu; shift 2
    [ -f "$datei" ] && [ ! -f "$datei.vor-launcher" ] && sudo cp -p "$datei" "$datei.vor-launcher"
    neu="$(sudo cat "$datei" 2>/dev/null | awk -v a="[$abschnitt]" -v z="$(printf '%s\n' "$@")" '
        BEGIN { n = split(z, zeile, "\n"); for (i = 1; i <= n; i++) { split(zeile[i], t, "="); weg[t[1]] = 1 } }
        { k = $0; sub(/[ \t]*=.*/, "", k); sub(/^[ \t]+/, "", k); if ($0 ~ /=/ && k in weg) next; print
          if ($0 == a && !da) { da = 1; for (i = 1; i <= n; i++) print zeile[i] } }
        END { if (!da) { print a; for (i = 1; i <= n; i++) print zeile[i] } }')"
    printf '%s\n' "$neu" | sudo tee "$datei" >/dev/null
}
DM="$(basename "$(cat "$ETC/X11/default-display-manager" 2>/dev/null)")"
[ -z "$DM" ] || [ "$DM" = . ] && DM="$(basename "$(readlink -f "$ETC/systemd/system/display-manager.service")" .service)"
VERSCHLUESSELT=""
[ -e "/home/.ecryptfs/$ICH" ] && VERSCHLUESSELT=ordner
PLATTE=""; lsblk -no FSTYPE 2>/dev/null | grep -q crypto_LUKS && PLATTE=ja
if [ -z "$VERSCHLUESSELT" ]; then
    case "$DM" in
    lightdm)
        sudo mkdir -p "$ETC/lightdm/lightdm.conf.d"
        printf '[Seat:*]\nautologin-user=%s\nautologin-user-timeout=0\n' "$ICH" | sudo tee "$ETC/lightdm/lightdm.conf.d/90-launcher-linux.conf" >/dev/null
        # Diese Datei hat Vorrang vor allen anderen, deshalb auch dort eintragen.
        setze_datei "$ETC/lightdm/lightdm.conf" "Seat:*" "autologin-user=$ICH" "autologin-user-timeout=0" ;;
    gdm3|gdm)
        setze_datei "$ETC/gdm3/custom.conf" daemon "AutomaticLoginEnable=true" "AutomaticLogin=$ICH" ;;
    sddm)
        SITZUNG="$(basename "${DESKTOP_SESSION:-plasma}" .desktop)"
        sudo mkdir -p "$ETC/sddm.conf.d"
        printf '[Autologin]\nUser=%s\nSession=%s\n' "$ICH" "$SITZUNG" | sudo tee "$ETC/sddm.conf.d/90-launcher-linux.conf" >/dev/null ;;
    esac
    # Falls doch einmal der Anmeldebildschirm kommt, reicht dort ein Klick.
    if ! id -nG "$ICH" | grep -qw nopasswdlogin; then
        getent group nopasswdlogin >/dev/null || sudo groupadd -r nopasswdlogin
        sudo gpasswd -a "$ICH" nopasswdlogin >/dev/null && touch "$KONF/gruppe-neu"
    fi
fi

{
    grep PRETTY_NAME /etc/os-release
    echo "Oberfläche: $XDG_CURRENT_DESKTOP / $XDG_SESSION_TYPE, Anmeldung: ${DM:-unbekannt}"
    echo "Platte verschlüsselt: ${PLATTE:-nein}, Ordner verschlüsselt: ${VERSCHLUESSELT:-nein}"
    echo "Gruppe: $(getent group nopasswdlogin)"
    echo "Browser: $(xdg-settings get default-web-browser 2>&1)"
    echo "== Sperre"; while read -r s n _; do echo "$s $n = $(gsettings get "$s" "$n" 2>&1)"; done < "$MERK"
    echo "== Anmeldung"; grep -rHsE '^[^#]*([Aa]uto(matic)?[Ll]ogin|^\[)' "$ETC/lightdm" "$ETC/gdm3" "$ETC/sddm.conf.d" /usr/share/lightdm/lightdm.conf.d
    echo "== PAM"; grep -Hs nopasswdlogin /etc/pam.d/*
    echo "== Laufende Sperrprogramme"; ps -eo comm | grep -iE 'screensaver|locker|keyring' | sort -u
} > "$BERICHT" 2>&1

echo
if [ -n "$PLATTE" ]; then
    s "WICHTIG: Die Festplatte ist verschlüsselt. Das Passwort ganz am Anfang (vor dem Mint-Logo) bleibt deshalb." \
      "IMPORTANT: The disk is encrypted, so the password at the very start (before the Mint logo) stays." \
      "ВАЖНО: диск зашифрован, поэтому пароль в самом начале (до логотипа Mint) останется."
fi
if [ -n "$VERSCHLUESSELT" ]; then
    s "WICHTIG: Der persönliche Ordner ist verschlüsselt. Beim Einschalten bleibt das Passwort deshalb nötig, beim Entsperren nicht." \
      "IMPORTANT: The home folder is encrypted, so the password is still needed at start-up, but not for unlocking." \
      "ВАЖНО: личная папка зашифрована, поэтому при включении пароль нужен, а при разблокировке нет."
elif [[ "$DM" =~ ^(lightdm|gdm3?|sddm)$ ]]; then
    s "Eingerichtet ($DM). Bitte den Computer neu starten." "Set up ($DM). Please restart the computer." "Настроено ($DM). Перезагрузите компьютер."
else
    s "Unbekannte Anmeldung: ${DM:-?}. Näheres steht im Bericht." "Unknown login manager: ${DM:-?}. See the report for details." "Неизвестный экран входа: ${DM:-?}. Подробности в отчёте."
fi
s "Bericht: $BERICHT" "Report: $BERICHT" "Отчёт: $BERICHT"
