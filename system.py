"""Lautstärke, Tastatur, Maus, Helligkeit und Schreibtisch-Einstellungen."""
import configparser
import json
import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path

from gi.repository import Gio, GLib

import texte

ORDNER = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "launcher-linux"
EINSTELLUNGEN, GEMERKT = ORDNER / "einstellungen.json", ORDNER / "schreibtisch-vorher.json"
JE_SPRACHE = {                           # Standardwerte je Sprache der Oberfläche
    "ru": {"sprachen": ["ru", "de", "us"], "sprache": "ru", "seiten": {
        "post": "https://mail.ru/",
        "wa": "https://web.whatsapp.com/",
        "ki": "https://gemini.google.com/app?hl=ru",
        "netz": "https://www.google.com/?hl=ru",
        "video": "https://www.youtube.com/?hl=ru",
    }, "themen": ["Фильмы", "Концерт", "Рецепты", "Юмор", "Сад и огород", "Природа"], "kurse": [         # Playlists von YouTube, „bis“ = nur die ersten Videos
        {"name": "Английский", "liste": "PLAYuIoUhv3MlEQE6xEDwcQmB6T8O7yLlb"},
        {"name": "Немецкий", "liste": "PLzv7bdvjhg7kceCzFo8_3hbFGbwpo1CVa", "bis": 32},
        {"name": "Немецкий подробно", "liste": "PLCPtbv1YppMjOjCeHc_XzH9qZ0QbVFCX3", "bis": 28},
    ]},
    "de": {"sprachen": ["de", "us"], "sprache": "de", "seiten": {
        "post": "https://www.gmx.net/",
        "wa": "https://web.whatsapp.com/",
        "ki": "https://gemini.google.com/app?hl=de",
        "netz": "https://www.google.com/?hl=de",
        "video": "https://www.youtube.com/?hl=de",
    }, "themen": ["Filme", "Konzert", "Rezepte", "Humor", "Garten", "Natur"], "kurse": []},
    "en": {"sprachen": ["us", "gb"], "sprache": "us", "seiten": {
        "post": "https://mail.google.com/",
        "wa": "https://web.whatsapp.com/",
        "ki": "https://gemini.google.com/app?hl=en",
        "netz": "https://www.google.com/?hl=en",
        "video": "https://www.youtube.com/?hl=en",
    }, "themen": ["Movies", "Concert", "Recipes", "Comedy", "Gardening", "Nature"], "kurse": []},
}


def standard(oberflaeche):
    return {
        "oberflaeche": oberflaeche,          # Sprache der Knöpfe: de, en oder ru
        "browser": "",                       # leer = der eingestellte Standard-Browser
        "ort": None,                         # für das Wetter: name, breite, laenge
        "youtube": "browser",                # YouTube-Knopf: browser = normale Seite, player = eigener Player
        "zuletzt": [],                       # zuletzt gesehene Videos
        "stellen": {},                       # wo lange Videos aufgehört haben: Video -> Sekunde
        "lernstand": {},                     # je Kurs: letzte Lektion und fertige Lektionen
        **json.loads(json.dumps(JE_SPRACHE[oberflaeche])),
    }


def lade():
    # Einstellungen ohne „oberflaeche“ stammen aus der Zeit, als es nur Russisch gab.
    werte = standard("ru" if EINSTELLUNGEN.exists() else texte.system())
    try:
        eigene = json.loads(EINSTELLUNGEN.read_text())
        oberflaeche = eigene.pop("oberflaeche", None)
        if oberflaeche in JE_SPRACHE:
            werte = standard(oberflaeche)
        werte["seiten"].update(eigene.pop("seiten", {}))
        eigene.pop("maus_programm", None)
        if werte["seiten"]["post"] == "https://e.mail.ru/inbox/":
            werte["seiten"]["post"] = "https://mail.ru/"              # alte Fassung zeigte nur das Postfach
        werte.update(eigene)
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    return werte


def wechsle(werte, oberflaeche):
    """Andere Sprache: Was noch Standard war, wechselt mit. Selbst Eingestelltes bleibt."""
    alt, neu = JE_SPRACHE[werte["oberflaeche"]], standard(oberflaeche)
    for k, adresse in neu["seiten"].items():
        if werte["seiten"].get(k) == alt["seiten"][k]:
            werte["seiten"][k] = adresse
    if werte["themen"] == alt["themen"]:
        werte["themen"] = neu["themen"]
    if werte["kurse"] == alt["kurse"]:
        werte["kurse"] = neu["kurse"]
    if neu["sprache"] not in werte["sprachen"]:
        werte["sprachen"] = neu["sprachen"]
    werte["sprache"], werte["oberflaeche"] = neu["sprache"], oberflaeche


def sichere(werte):
    ORDNER.mkdir(parents=True, exist_ok=True)
    neu = EINSTELLUNGEN.with_suffix(".neu")
    if werte["kurse"] == JE_SPRACHE[werte["oberflaeche"]]["kurse"]:
        werte = {k: w for k, w in werte.items() if k != "kurse"}      # Standard nicht festschreiben, ein Update kann ihn ändern
    neu.write_text(json.dumps(werte, ensure_ascii=False, indent=2) + "\n")
    neu.replace(EINSTELLUNGEN)


def ruf(*befehl):
    try:
        return subprocess.run(befehl, capture_output=True, text=True, timeout=4, env={**os.environ, "LC_ALL": "C"}).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


# ---------- Ton ----------
def ton():
    """(Prozent, stumm) oder None, wenn es keinen Ton gibt."""
    if shutil.which("pactl"):
        m = re.search(r"(\d+)%", ruf("pactl", "get-sink-volume", "@DEFAULT_SINK@"))
        return (int(m[1]), "yes" in ruf("pactl", "get-sink-mute", "@DEFAULT_SINK@")) if m else None
    if shutil.which("wpctl"):
        aus = ruf("wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@")
        m = re.search(r"([\d.]+)", aus)
        return (round(float(m[1]) * 100), "MUTED" in aus) if m else None
    m = re.search(r"\[(\d+)%\].*\[(on|off)\]", ruf("amixer", "get", "Master"))
    return (int(m[1]), m[2] == "off") if m else None


def setze_ton(prozent):
    p = max(0, min(100, prozent))
    if shutil.which("pactl"):
        ruf("pactl", "set-sink-mute", "@DEFAULT_SINK@", "0")
        ruf("pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{p}%")
    elif shutil.which("wpctl"):
        ruf("wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "0")
        ruf("wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{p / 100:.2f}")
    else:
        ruf("amixer", "set", "Master", f"{p}%", "unmute")


def spiele_probe():
    for datei in ("/usr/share/sounds/freedesktop/stereo/complete.oga", "/usr/share/sounds/freedesktop/stereo/bell.oga"):
        for programm in ("paplay", "pw-play"):
            if Path(datei).exists() and shutil.which(programm):
                subprocess.Popen([programm, datei], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return


# ---------- Helligkeit ----------
def _lampe():
    return next(iter(sorted(Path("/sys/class/backlight").glob("*"))), None)


def helligkeit():
    lampe = _lampe()
    try:
        return round(int((lampe / "brightness").read_text()) * 100 / int((lampe / "max_brightness").read_text())) if lampe else None
    except (OSError, ValueError, ZeroDivisionError):
        return None


def setze_helligkeit(prozent):
    lampe = _lampe()
    wert = int((lampe / "max_brightness").read_text()) * max(20, min(100, prozent)) // 100    # nie ganz dunkel
    ruf("busctl", "call", "org.freedesktop.login1", "/org/freedesktop/login1/session/auto",
        "org.freedesktop.login1.Session", "SetBrightness", "ssu", "backlight", lampe.name, str(wert))


# ---------- Maus und Tastatur ----------
def geraete():
    """(eingesteckte Mäuse, alle Tastaturen). Touchpad und Knubbel zählen nicht als Maus."""
    maeuse, tasten = [], []
    try:
        text = Path(os.environ.get("LAUNCHER_GERAETE", "/proc/bus/input/devices")).read_text(errors="replace")
    except OSError:
        return maeuse, tasten
    for block in text.split("\n\n"):
        name = re.search(r'N: Name="(.*)"', block)
        griffe = re.search(r"H: Handlers=(.*)", block)
        bus = re.search(r"I: Bus=(\w+)", block)
        ort = re.search(r"S: Sysfs=(.*)", block)
        if not (name and griffe and bus):
            continue
        kennung = f"{name[1]}|{ort[1] if ort else ''}"
        if re.search(r"\bmouse\d+", griffe[1]):
            if bus[1] in ("0003", "0005") and not re.search(r"touch ?pad|trackpoint|keyboard|tablet|touchscreen", name[1], re.I):
                maeuse.append(kennung)
        elif re.search(r"\bkbd\b", griffe[1]) and "leds" in griffe[1]:
            tasten.append(kennung)
    return maeuse, tasten


def setze_sprache(sprache, schirm):
    if shutil.which("setxkbmap"):
        # Mit us als Zweitbelegung funktionieren Strg+C und Strg+V auch auf Russisch.
        ruf("setxkbmap", "-layout", "ru,us" if sprache == "ru" else sprache, "-variant", "", "-option", "")
        schirm.erste_belegung()


def einstellung(schluessel, *schemen):
    """GSettings-Objekt aus dem ersten Schema, das es auf diesem Computer gibt."""
    quelle = Gio.SettingsSchemaSource.get_default()
    for s in schemen:
        schema = quelle.lookup(s, True) if quelle else None
        if schema and schema.has_key(schluessel):
            return Gio.Settings.new(s)
    return None


def maus_tempo():
    return einstellung("speed", "org.cinnamon.desktop.peripherals.mouse", "org.gnome.desktop.peripherals.mouse")


def zeiger():
    return einstellung("cursor-size", "org.cinnamon.desktop.interface", "org.mate.peripherals-mouse", "org.gnome.desktop.interface")


# ---------- Schreibtisch: Leiste und Tastenkürzel ruhigstellen, später genau so zurückstellen ----------
KUERZEL = ("switch-windows", "switch-windows-backward", "switch-group", "switch-group-backward", "switch-panels",
           "panel-run-dialog", "minimize", "show-desktop", "unmaximize", "toggle-maximized", "begin-move", "begin-resize",
           "switch-to-workspace-left", "switch-to-workspace-right", "switch-to-workspace-up", "switch-to-workspace-down")
STARTER = ("terminal", "home", "www", "email", "calculator", "search", "help", "screensaver")


def menue_dateien():
    """Einstellungen vom Mint-Startmenü (öffnet sich sonst mit der Windows-Taste)."""
    for ordner in (ORDNER.parent / "cinnamon/spices/menu@cinnamon.org", Path.home() / ".cinnamon/configs/menu@cinnamon.org"):
        yield from ordner.glob("*.json")


def menue_taste(datei, neu):
    """Setzt die Menü-Taste und liefert die alte, None wenn es sie nicht gibt."""
    try:
        werte = json.loads(datei.read_text())
        alt = werte["overlay-key"]["value"]
        werte["overlay-key"]["value"] = neu
        datei.write_text(json.dumps(werte, indent=4, ensure_ascii=False))
        return alt
    except (OSError, ValueError, KeyError, TypeError):
        return None


def sperre_schreibtisch():
    if GEMERKT.exists():          # letztes Mal nicht sauber beendet: das Original ist schon gemerkt
        return
    vorher, neu = [], []
    leiste = einstellung("panels-autohide", "org.cinnamon")
    if leiste:
        alt = leiste.get_value("panels-autohide")
        vorher.append(("org.cinnamon", "panels-autohide", alt.print_(True)))
        neu.append((leiste, "panels-autohide", GLib.Variant("as", [re.sub(r":.*", ":true", x) for x in alt.unpack()])))
    for schema, namen in (("org.cinnamon.desktop.keybindings.wm", KUERZEL), ("org.cinnamon.desktop.keybindings.media-keys", STARTER)):
        for k in namen:
            s = einstellung(k, schema)
            if s and s.get_value(k).get_type_string() == "as":
                vorher.append((schema, k, s.get_value(k).print_(True)))
                neu.append((s, k, GLib.Variant("as", [])))
    for datei in menue_dateien():
        try:
            vorher.append(("menue", str(datei), json.loads(datei.read_text())["overlay-key"]["value"]))
            neu.append((None, datei, ""))
        except (OSError, ValueError, KeyError, TypeError):
            pass
    if vorher:
        ORDNER.mkdir(parents=True, exist_ok=True)
        GEMERKT.write_text(json.dumps(vorher))         # erst merken, dann ändern
        for s, k, wert in neu:
            s.set_value(k, wert) if s else menue_taste(k, wert)
        Gio.Settings.sync()


def entsperre_schreibtisch():
    try:
        vorher = json.loads(GEMERKT.read_text())
    except (OSError, ValueError):
        return
    for schema, k, wert in vorher:
        if schema == "menue":
            menue_taste(Path(k), wert)
            continue
        s = einstellung(k, schema)
        if s:
            s.set_value(k, GLib.Variant.parse(None, wert, None, None))
    Gio.Settings.sync()
    GEMERKT.unlink()


# ---------- Programme ----------
def firefox_profil(befehl):
    """Eigenes Firefox-Profil ohne Tabs und Adresszeile. Beim ersten Mal werden die Anmeldungen übernommen."""
    if "flatpak" in befehl[0]:
        return None
    orte = [Path.home() / ".config/mozilla/firefox", Path.home() / ".mozilla/firefox"]
    if "/snap/" in (shutil.which(befehl[0]) or befehl[0]):
        orte = [Path.home() / "snap/firefox/common/.mozilla/firefox"]
    basis = next((o for o in orte if (o / "profiles.ini").exists()), orte[-1])
    ziel = basis / "launcher-linux"
    if not ziel.exists():
        ini = configparser.ConfigParser(interpolation=None)
        ini.read(basis / "profiles.ini")
        name = next((ini[a]["Default"] for a in ini.sections() if a.startswith("Install") and "Default" in ini[a]), None) \
            or next((ini[a].get("Path") for a in ini.sections() if ini[a].get("Default") == "1"), None)
        ziel.mkdir(parents=True, mode=0o700)
        for d in ("cookies.sqlite", "cookies.sqlite-wal", "key4.db", "cert9.db", "logins.json", "permissions.sqlite") if name else ():
            if (basis / name / d).exists():
                shutil.copy2(basis / name / d, ziel / d)
    (ziel / "chrome").mkdir(exist_ok=True)
    (ziel / "chrome/userChrome.css").write_text(
        "#TabsToolbar, #nav-bar, #PersonalToolbar, #toolbar-menubar, #sidebar-main, #sidebar-launcher-splitter, #vertical-tabs"
        " { visibility: collapse !important; min-height: 0 !important; max-height: 0 !important; }\n"
        "#tab-notification-deck, .global-notificationbox { display: none !important; }\n"
        "#navigator-toolbox { border: none !important; }\n")
    wahl = {
        "toolkit.legacyUserProfileCustomizations.stylesheets": True, "layout.css.devPixelsPerPx": "1.3",
        "browser.link.open_newwindow": 2, "browser.link.open_newwindow.restriction": 0,          # neue Seiten als eigenes Fenster, Tabs sieht man ja nicht
        "dom.disable_open_during_load": True,
        "browser.startup.page": 0, "browser.startup.couldRestoreSession.count": -1, "browser.sessionstore.resume_from_crash": False, "browser.aboutwelcome.enabled": False,
        "browser.shell.checkDefaultBrowser": False, "browser.tabs.warnOnClose": False, "browser.warnOnQuit": False,
        "dom.disable_beforeunload": True, "permissions.default.desktop-notification": 2, "sidebar.verticalTabs": False,
        "termsofuse.bypassNotification": True, "datareporting.policy.dataSubmissionEnabled": False,
        "browser.translations.automaticallyPopup": False, "intl.accept_languages": texte.t("ru-RU, ru, de, en", "de-DE, de, en", "en-US, en, de"),
    }
    (ziel / "user.js").write_text("".join(f"user_pref({json.dumps(k)}, {json.dumps(w)});\n" for k, w in wahl.items()))
    return ziel


def browser_befehl(eigener, adresse):
    """Seite in einem sauberen Fenster: ohne Tabs und ohne Adresszeile."""
    zeile = eigener
    if not zeile:
        app = Gio.AppInfo.get_default_for_type("x-scheme-handler/https", False)
        zeile = app.get_commandline() if app else next((b for b in ("firefox", "chromium", "google-chrome") if shutil.which(b)), "")
    befehl = [t for t in shlex.split(zeile or "") if not re.fullmatch(r"%\w|@@\w?", t)]
    if not befehl:
        return None
    if re.search(r"chrom|brave|vivaldi|msedge|microsoft-edge", " ".join(befehl), re.I):
        return befehl + [f"--app={adresse}"]
    if "firefox" in " ".join(befehl).lower():
        try:
            profil = firefox_profil(befehl)
            if profil:
                befehl += ["--profile", str(profil)]
        except (OSError, configparser.Error) as fehler:
            print("Firefox-Profil:", fehler, flush=True)
    return befehl + ["--new-window", adresse]


class Wachhalter:
    """Hält den Bildschirm an, solange etwas offen ist (ersetzt das Programm, das die Maus wackeln ließ)."""

    def __init__(self):
        self.bus = self.nummer = None

    def setze(self, an):
        try:
            self.bus = self.bus or Gio.bus_get_sync(Gio.BusType.SESSION, None)
            if an and self.nummer is None:
                self.nummer = self._ruf("Inhibit", GLib.Variant("(susu)", ("launcher-linux", 0, "Video", 8)))
            elif not an and self.nummer is not None:
                nummer, self.nummer = self.nummer, None
                if nummer >= 0:
                    self._ruf("Uninhibit", GLib.Variant("(u)", (nummer,)))
        except GLib.Error as fehler:
            if self.nummer is None and an:
                self.nummer = -1                              # diese Sitzung kann das nicht, nicht ständig neu fragen
                print("Wachhalten:", fehler.message, flush=True)


    def _ruf(self, was, werte):
        a = self.bus.call_sync("org.gnome.SessionManager", "/org/gnome/SessionManager", "org.gnome.SessionManager", was, werte,
                               None, Gio.DBusCallFlags.NONE, 2000, None)
        return a.unpack()[0] if a and a.n_children() else None
