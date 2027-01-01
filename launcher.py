#!/usr/bin/python3
"""Einfacher Startbildschirm für Linux Mint. Beenden: Strg+Umschalt+F12, vom Stick aktualisieren: Strg+Umschalt+F11."""
import os
import signal
import subprocess
import sys
import threading
import time
from datetime import date
from pathlib import Path

os.environ["GDK_BACKEND"] = "x11"
import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GdkX11", "3.0")
from gi.repository import Gdk, GdkPixbuf, GdkX11, Gio, GLib, Gtk

import aktualisieren
import kurse
import system
import texte
import wetter
import youtube
from texte import t
from x11 import Schirm, tastenkombi

PROBE = bool(os.environ.get("LAUNCHER_PROBE"))      # Probelauf: Ausschalten wird nur gemeldet


def name(art, werte):
    """Aufschrift der Knöpfe. Bei einer eigenen Mail-Adresse steht nicht der falsche Anbieter darauf."""
    if art == "post":
        eigen = werte["seiten"]["post"] != system.JE_SPRACHE[texte.aktiv]["seiten"]["post"]
        return t("Mail.ru", "E-Mail" if eigen else "GMX", "Email" if eigen else "Gmail")
    return {"wa": "WhatsApp", "ki": "Gemini", "video": "YouTube", "kurse": t("Курсы", "Kurse", "Courses"), "netz": t("Интернет", "Internet", "Internet"),
            "foto": t("Фото", "Fotos", "Photos"), "einst": t("Настройки", "Optionen", "Settings"),
            "wetter": t("Погода", "Wetter", "Weather")}[art]


BILDER = {
    "post": '<rect x="-64" y="-46" width="128" height="92" rx="10"/><path d="M-60-40L0 10L60-40"/>',
    "wa": '<path d="M-60 60L-48 24A56 56 0 1 1-24 48Z"/>'
          '<path d="M-22-28C-26 2-2 26 28 22L30 8L14 0L6 8C-2 4-6 0-10-8L-2-16L-10-32Z" fill="F" stroke="none"/>',
    "ki": '<rect x="-64" y="-54" width="128" height="90" rx="20"/><path d="M-30 36V62L-2 36"/>'
          '<g fill="F" stroke="none"><circle cx="-30" cy="-9" r="8"/><circle cy="-9" r="8"/><circle cx="30" cy="-9" r="8"/></g>',
    "netz": '<circle r="58"/><ellipse rx="25" ry="58"/><path d="M-58 0H58"/>',
    "video": '<rect x="-66" y="-46" width="132" height="92" rx="20"/><path fill="F" d="M-13-19V19L21 0Z"/>',
    "kurse": '<path d="M0-30L-66-2L0 26L66-2Z"/><path d="M-38 14V40C-20 56 20 56 38 40V14M66-2V34"/>',
    "foto": '<rect x="-64" y="-50" width="128" height="100" rx="10"/><path d="M-60 34L-20-8L10 24L30 6L60 34"/><circle cx="30" cy="-22" r="9"/>',
    "einst": '<path d="M-60-36H60M-60 0H60M-60 36H60"/><g fill="F"><circle cx="-24" cy="-36" r="11"/><circle cx="28" r="11"/><circle cx="-6" cy="36" r="11"/></g>',
    "aus": '<path d="M-25-36A44 44 0 1 0 25-36M0-52V-4"/>',
    "haus": '<path d="M-52 0L0-48L52 0M-36-8V46H36V-8"/>',
    "maus": '<rect x="-36" y="-58" width="72" height="116" rx="36"/><path d="M0-58V-14M-36-10H36"/>',
    "maus_weg": '<rect x="-36" y="-58" width="72" height="116" rx="36"/><path d="M0-58V-14M-36-10H36M-58 58L58-58"/>',
    "sonne": '<g stroke="#E09600"><circle r="32" fill="#F7B500" stroke="none"/><path d="M0-62V-50M0 50V62M-62 0H-50M50 0H62M-44-44L-35-35M35 35L44 44M44-44L35-35M-35 35L-44 44"/></g>',
    "mond": '<path d="M18-50A52 52 0 1 0 50 22A44 44 0 0 1 18-50Z" fill="#5B6FB5" stroke="none"/>',
    "heiter": '<g transform="translate(20 -20) scale(.75)" stroke="#E09600"><circle r="32" fill="#F7B500" stroke="none"/><path d="M0-62V-50M0 50V62M-62 0H-50M50 0H62M-44-44L-35-35M35 35L44 44M44-44L35-35M-35 35L-44 44"/></g><path d="M-34 48a24 24 0 0 1-2-48a34 34 0 0 1 65-6a27 27 0 0 1 5 54Z" fill="#7B8D98" stroke="none"/>',
    "wolke": '<path d="M-34 30a24 24 0 0 1-2-48a34 34 0 0 1 65-6a27 27 0 0 1 5 54Z" fill="#7B8D98" stroke="none"/>',
    "nebel": '<path d="M-52-30H40M-36-6H54M-54 18H36M-30 42H50" stroke="#7B8D98"/>',
    "regen": '<path d="M-34 12a24 24 0 0 1-2-48a34 34 0 0 1 65-6a27 27 0 0 1 5 54Z" fill="#7B8D98" stroke="none"/><path d="M-26 28L-34 52M2 28L-6 52M30 28L22 52" stroke="#1A5FB4"/>',
    "schnee": '<path d="M-34 12a24 24 0 0 1-2-48a34 34 0 0 1 65-6a27 27 0 0 1 5 54Z" fill="#7B8D98" stroke="none"/><g fill="#3E8FD0" stroke="none"><circle cx="-28" cy="32" r="8"/><circle cx="2" cy="32" r="8"/><circle cx="32" cy="32" r="8"/><circle cx="-13" cy="54" r="8"/><circle cx="17" cy="54" r="8"/></g>',
    "gewitter": '<path d="M-34 12a24 24 0 0 1-2-48a34 34 0 0 1 65-6a27 27 0 0 1 5 54Z" fill="#7B8D98" stroke="none"/><path d="M8 16L-12 40H8L-8 64" stroke="#E09600"/>',
    "links": '<path d="M18-44L-26 0L18 44"/>', "rechts": '<path d="M-18-44L26 0L-18 44"/>',
}
CSS = """
* { font-family: Ubuntu, "Noto Sans", sans-serif; }
window { background: #EDF1F3; } window.dunkel { background: #17272F; }
label { color: #17272F; font-weight: 500; }
button { padding: 0; margin: 0; min-height: 0; min-width: 0; border: Rpx solid transparent; border-radius: 24px;
         background: #17272F; box-shadow: none; text-shadow: none; transition: none; opacity: 1; outline: none; }
button label { color: white; }
button:hover { border-color: rgba(255,255,255,.55); } button:focus { border-color: #F5B700; }
button.post { background: #1A5FB4; } button.wa { background: #12663A; } button.ki { background: #5A3E9E; } button.netz { background: #0B6B62; }
button.video, button.rot { background: #B3261E; } button.foto { background: #855000; } button.einst { background: #46555E; } button.kurse { background: #1A5FB4; }
button.hell { background: white; border-color: #8A9AA3; } button.hell label { color: #17272F; }
button.hell:hover { border-color: #17272F; } button.hell:focus { border-color: #F5B700; }
button.gewaehlt { background: #0B6B62; border-color: #0B6B62; } button.gewaehlt label { color: white; }
.leise { color: #4A5C66; font-weight: 400; } .duenn { font-weight: 400; }
.karte { background: white; border-radius: 32px; } .schleier { background: rgba(23,39,47,.7); }
.gut { background: #12663A; border-radius: 24px; } .schlecht { background: #B3261E; border-radius: 24px; }
.blau { color: #1A5FB4; font-weight: 500; }
entry { background: white; color: #17272F; border: 4px solid #8A9AA3; border-radius: 20px; padding: 0 24px; }
.dauer { background: rgba(0,0,0,.8); border-radius: 10px; } button .dauer label { color: white; }
.kopf { background: #EDF1F3; } .weiss { color: white; }
.eckig { border-radius: 0; }
.gut label, .schlecht label { color: white; }
progressbar trough { min-height: Hpx; border: none; border-radius: 16px; background: #C3CDD2; }
progressbar progress { min-height: Hpx; border: none; border-radius: 16px; background: #0B6B62; }
"""


class Flaeche(Gtk.Fixed):
    """Zeichenfläche in den Maßen der Skizze (1920 x 1080), passend umgerechnet."""

    def __init__(self, m):
        super().__init__()
        self.m = m

    def leg(self, was, x, y, b, h):
        was.set_size_request(round(b * self.m.sx), round(h * self.m.sy))
        self.put(was, round(x * self.m.sx), round(y * self.m.sy))
        return was

    def text(self, was, px, x, y, b, h, lage=0.0, art=""):
        return self.leg(self.m.schrift(was, px, lage, art), x, y, b, h)

    def kasten(self, art, x, y, b, h):
        k = Gtk.EventBox()
        k.get_style_context().add_class(art)
        return self.leg(k, x, y, b, h)

    def knopf(self, art, tun, x, y, b, h, was="", px=48, bild=None):
        k = Gtk.Button()
        for a in art.split():
            k.get_style_context().add_class(a)
        k.connect("clicked", lambda _: tun())
        if bild:
            reihe = Gtk.Box(spacing=round(22 * self.m.s), halign=Gtk.Align.CENTER)
            reihe.add(self.m.bild(bild, .56, "#17272F" if "hell" in art else "white"))
            if was:
                reihe.add(self.m.schrift(was, px))
            k.add(reihe)
        else:
            k.add(self.m.schrift(was, px, 0.5))
        return self.leg(k, x, y, b, h)


class Launcher:
    def __init__(self):
        self.werte = system.lade()
        texte.nimm(self.werte["oberflaeche"])
        self.x = Schirm()
        anzeige = Gdk.Display.get_default()
        g = (anzeige.get_primary_monitor() or anzeige.get_monitor(0)).get_geometry()
        self.g, self.sx, self.sy = g, g.width / 1920, g.height / 1080
        self.s = min(self.sx, self.sy)
        css = Gtk.CssProvider()
        css.load_from_data(CSS.replace("Rpx", f"{max(3, round(6 * self.s))}px").replace("Hpx", f"{round(56 * self.s)}px").encode())
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, 800)

        self.seite, self.app, self.karte, self.karte_zeit = "", None, None, 0
        self.uhren, self.maus_da, self.maus_weg_seit = [], None, None
        self.wetter, self.wetter_zeit, self.wetter_naechste, self.wetter_laedt, self.wetter_knopf = None, 0, 0, False, None
        self.chip = self.maus_text = self.netz_text = None
        self.tastaturen = None
        self.wach, self.spieler = system.Wachhalter(), None
        self.yt = {"worte": "", "seite": 0, "liste": None, "lauf": 0}
        self.yt_neu = time.monotonic() + 60
        self.film_kurs, self.film_tempo, self.film_gemerkt = None, 1, 0
        self.kurs, self.kurs_listen, self.kurs_seite, self.kurs_lauf = None, {}, 0, 0
        self.fotos, self.foto_nr = [], 0
        self.netz = Gio.NetworkMonitor.get_default()

        self.w = Gtk.Window(title="Launcher")
        self.w.set_decorated(False)
        self.w.set_default_size(g.width, g.height)
        self.w.move(g.x, g.y)
        self.w.connect("delete-event", lambda *_: True)            # Alt+F4 schließt den Startbildschirm nicht
        self.w.connect("key-press-event", self.taste)
        self.lagen = Gtk.Overlay()
        self.w.add(self.lagen)
        self.lagen.show()
        self.boden = None
        self.schleier = None
        self.baue_leiste()
        self.zeige("start")
        self.w.show()
        self.w.fullscreen()

        system.setze_sprache(self.werte["sprache"], self.x)
        self.takt()
        GLib.timeout_add(1000, self.takt)
        GLib.timeout_add(400, self.fenster_takt)
        self.holt_neues = False
        tastenkombi({0xFFC9: lambda: GLib.idle_add(self.beenden), 0xFFC8: lambda: GLib.idle_add(self.aktualisiere)})
        if "--aktualisiert" in sys.argv:
            self.hinweis(t("Обновлено", "Aktualisiert", "Updated"), t("Флешку можно вынуть", "Der Stick kann jetzt raus", "You can remove the stick now"), True, 8)

    # ---------- Bausteine ----------
    def schrift(self, was, px, lage=0.0, art=""):
        l = Gtk.Label(label=was, xalign=lage)
        if art:
            l.get_style_context().add_class(art)
        l.get_style_context().add_provider(self.groesse(px), 801)
        return l

    def groesse(self, px):
        p = Gtk.CssProvider()
        p.load_from_data(f"label {{ font-size: {max(9, round(px * self.s))}px; }}".encode())
        return p

    def bild(self, art, gross=1.0, farbe="white"):
        px = max(16, round(140 * gross * self.s))
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{px}" viewBox="-70 -70 140 140">'
               f'<g fill="none" stroke="{farbe}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round">'
               f'{BILDER[art].replace(chr(34) + "F" + chr(34), chr(34) + farbe + chr(34))}</g></svg>')
        lader = GdkPixbuf.PixbufLoader()
        lader.write(svg.encode())
        lader.close()
        return Gtk.Image.new_from_pixbuf(lader.get_pixbuf())

    def zeige(self, seite):
        self.kurs_lauf += 1                                  # laufendes Laden verwerfen
        if self.spieler:
            self.merke_stelle()
            self.spieler.schluss()
            self.spieler = None
        self.wach.setze(seite != "start")
        self.seite, self.uhren = seite, [self.leisten_uhr]
        self.chip = self.maus_text = self.netz_text = self.wetter_knopf = None
        self.weg_schleier()
        if self.boden:
            self.boden.destroy()
        f = Flaeche(self)
        stil = self.w.get_style_context()
        (stil.add_class if seite in ("foto", "film") else stil.remove_class)("dunkel")
        {"start": self.baue_start, "einst": self.baue_einst, "foto": self.baue_foto, "wetter": self.baue_wetter,
         "video": self.baue_video, "film": self.baue_film,
         "kurse": self.baue_kurse, "kurs": self.baue_kurs, "kurs_ende": self.baue_kurs_ende}[seite](f)
        self.boden = f
        self.lagen.add(f)
        f.show_all()
        self.zeig_uhr()
        self.zeig_zustand()

    # ---------- Startbild ----------
    def baue_start(self, f):
        self.uhr = f.text("", 140, 66, 40, 440, 150)
        self.tag = f.text("", 48, 510, 48, 400, 66)
        self.datum = f.text("", 48, 510, 112, 400, 66, art="leise")
        self.chip = f.leg(Gtk.EventBox(), 886, 62, 120, 106)
        self.chip_da = None
        f.knopf("hell", self.frage_aus, 1030, 62, 372, 106, t("Выключить", "Ausschalten", "Shut down"), 42, "aus")
        self.wetter_knopf = f.knopf("hell", lambda: self.zeige("wetter"), 1426, 62, 422, 106)
        self.male_wetter_knopf()
        for i, (art, dazu) in enumerate((("post", t("Новости, видео, почта", "E-Mails lesen", "Read your email")),
                                         ("wa", t("Сообщения", "Nachrichten", "Messages")),
                                         ("ki", t("Задать вопрос", "Fragen stellen", "Ask a question")))):
            k = self.kachel(f, art, 72 + i * 601, 226, 574, 420, 92, dazu)
            if i == 0:
                GLib.idle_add(lambda erste=k: self.seite == "start" and not self.schleier and erste.grab_focus() and False)
        if self.werte["kurse"] and youtube.bereit():
            for i, art in enumerate(("netz", "video", "kurse", "foto", "einst")):
                self.kachel(f, art, 72 + i * 361, 674, 332, 334, 50)
        else:
            for i, art in enumerate(("netz", "video", "foto", "einst")):
                self.kachel(f, art, 72 + i * 451, 674, 423, 334, 66)

    def kachel(self, f, art, x, y, b, h, px, dazu=""):
        k, innen = Gtk.Button(), Flaeche(self)
        k.get_style_context().add_class(art)
        k.connect("clicked", lambda _: self.oeffne(art))
        gross = 1.25 if dazu else 1.0
        innen.put(self.bild(art, gross), round(40 * self.sx), round(36 * self.sy))
        innen.text(name(art, self.werte), px, 42, h - (206 if dazu else 146), b - 70, 110)
        if dazu:
            innen.text(dazu, 40, 44, h - 104, b - 70, 60, art="duenn")
        k.add(innen)
        return f.leg(k, x, y, b, h)

    def oeffne(self, art):
        if art in ("foto", "einst"):
            return self.zeige(art)
        if self.app:
            return
        if not self.netz.get_network_available():
            return self.hinweis(t("Нет интернета", "Kein Internet", "No internet"),
                                t("Проверьте кабель или Wi-Fi", "Kabel oder WLAN prüfen", "Check the cable or Wi-Fi"), False, 8, "netz")
        if art == "kurse" or art == "video" and self.werte["youtube"] == "player" and youtube.bereit():
            return self.zeige(art)
        befehl = system.browser_befehl(self.werte["browser"], self.werte["seiten"][art])
        try:
            subprocess.Popen(befehl, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        except (OSError, TypeError):
            return self.hinweis(t("Не получилось открыть", "Öffnen ging nicht", "Could not open it"), t("Браузер не найден", "Kein Browser gefunden", "No browser found"), False, 8)
        self.app = {"vorher": set(self.x.fenster()), "gesehen": set(), "seit": time.monotonic(), "zu": False}
        self.titel.set_text(name(art, self.werte))
        self.wach.setze(True)
        self.zeig_schleier(t("Открывается…", "Wird geöffnet…", "Opening…"))

    # ---------- Schleier: Nachfrage und Warten ----------
    def zeig_schleier(self, was, knoepfe=()):
        self.weg_schleier()
        f = Flaeche(self)
        s = Gtk.EventBox()
        s.set_visible_window(True)
        s.get_style_context().add_class("schleier")
        s.add(f)
        f.kasten("karte", 410, 310, 1100, 460)
        f.text(was, 72, 430, 360 if knoepfe else 475, 1060, 130, 0.5)
        ks = [f.knopf(art, tun, 470 + i * 505, 560, 475, 150, name, 52) for i, (name, art, tun) in enumerate(knoepfe)]
        self.schleier = s
        self.boden.set_sensitive(False)
        self.lagen.add_overlay(s)
        s.show_all()
        if ks:
            ks[0].grab_focus()

    def weg_schleier(self):
        if self.schleier:
            self.schleier.destroy()
            self.schleier = None
            self.boden.set_sensitive(True)

    def frage_aus(self):
        self.zeig_schleier(t("Выключить компьютер?", "Computer ausschalten?", "Shut down the computer?"),
                          ((t("Нет", "Nein", "No"), "", self.weg_schleier),
                           (t("Да, выключить", "Ja, ausschalten", "Yes, shut down"), "rot", self.aus)))

    def aus(self):
        self.zeig_schleier(t("Компьютер выключается…", "Computer geht aus…", "Shutting down…"))
        if PROBE:
            print("PROBE: ausschalten", flush=True)
        else:
            subprocess.Popen(["systemctl", "poweroff"])

    # ---------- Einstellungen ----------
    def kopf(self, f, name):
        f.knopf("", lambda: self.zeige("start"), 20, 14, 320, 96, t("Домой", "Start", "Home"), 50, "haus").grab_focus()
        f.text(name, 54, 400, 0, 1120, 124, 0.5)
        self.uhren.append(f.text("", 60, 1560, 0, 324, 124, 1.0))

    def baue_einst(self, f):
        self.kopf(f, name("einst", self.werte))
        self.reihe_y = 146

        def reihe(name):
            y, self.reihe_y = self.reihe_y, self.reihe_y + 130
            f.text(name, 48, 72, y, 560, 104)
            return y

        def regler(name, lies, setze, extra=None):
            if lies() is None:
                return
            y = reihe(name)
            balken = Gtk.ProgressBar()
            zahl = self.schrift("", 44, 0.5)

            def neu():
                w = min(100, lies() or 0)
                balken.set_fraction(w / 100)
                zahl.set_text(f"{w}%")

            def schritt(d):
                setze((lies() or 0) + d)
                neu()

            f.knopf("", lambda: schritt(-10), 640, y, 150, 104, "−", 80)
            f.leg(balken, 820, y + 24, 430, 56)
            f.leg(zahl, 1255, y, 125, 104)
            f.knopf("", lambda: schritt(10), 1390, y, 150, 104, "+", 80)
            if extra:
                f.knopf("hell", extra[1], 1568, y, 280, 104, extra[0], 40)
            neu()

        def wahl(name, liste, jetzt, setze):
            y, ks = reihe(name), []

            def nimm(wert):
                setze(wert)
                for k, w in ks:
                    c = k.get_style_context()
                    (c.add_class if w == wert else c.remove_class)("gewaehlt")

            b = (1208 - 24 * (len(liste) - 1)) / len(liste)
            for i, (text, wert) in enumerate(liste):
                k = f.knopf("hell" + (" gewaehlt" if wert == jetzt else ""), lambda w=wert: nimm(w),
                            640 + i * (b + 24), y, b, 104, text, 44)
                ks.append((k, wert))

        regler(t("Громкость", "Lautstärke", "Volume"),
               lambda: (lambda x: None if x is None else 0 if x[1] else x[0])(system.ton()), system.setze_ton,
               (t("Проверить", "Testen", "Test"), system.spiele_probe))
        wahl(t("Язык клавиатуры", "Tastatur", "Keyboard"), [(texte.tastatur(l)[0], l) for l in self.werte["sprachen"]], self.werte["sprache"], self.nimm_sprache)
        tempo = system.maus_tempo()
        if tempo:
            wahl(t("Скорость мыши", "Mausgeschwindigkeit", "Mouse speed"),
                 ((t("Медленно", "Langsam", "Slow"), -.6), (t("Обычно", "Normal", "Normal"), 0.0), (t("Быстро", "Schnell", "Fast"), .5)),
                 min((-.6, 0.0, .5), key=lambda w: abs(w - tempo.get_double("speed"))), lambda w: tempo.set_double("speed", w))
        zeiger = system.zeiger()
        if zeiger:
            wahl(t("Стрелка мыши", "Mauszeiger", "Mouse pointer"),
                 ((t("Обычная", "Normal", "Normal"), 24), (t("Большая", "Groß", "Large"), 48), (t("Огромная", "Riesig", "Huge"), 72)),
                 min((24, 48, 72), key=lambda w: abs(w - zeiger.get_int("cursor-size"))), lambda w: zeiger.set_int("cursor-size", w))
        regler(t("Яркость экрана", "Helligkeit", "Brightness"), system.helligkeit, system.setze_helligkeit)
        wahl(t("Язык / Language", "Sprache / Language", "Language"), [(n, k) for k, n in texte.OBERFLAECHEN.items()], texte.aktiv,
             lambda s: GLib.idle_add(self.nimm_oberflaeche, s))
        y = reihe(t("Подключено", "Verbunden", "Connected"))
        self.maus_text = f.leg(Gtk.EventBox(), 640, y, 592, 104)
        self.netz_text = f.leg(Gtk.EventBox(), 1256, y, 592, 104)
        for k in (self.maus_text, self.netz_text):
            k.add(self.schrift("", 40, 0.5))

    def nimm_sprache(self, sprache):
        self.werte["sprache"] = sprache
        system.sichere(self.werte)
        system.setze_sprache(sprache, self.x)
        self.sprach_knopf.set_text(texte.tastatur(sprache)[1])

    def nimm_oberflaeche(self, sprache):
        if sprache != texte.aktiv:
            system.wechsle(self.werte, sprache)
            system.sichere(self.werte)
            texte.nimm(sprache)
            self.yt.update(worte="", seite=0, liste=None)
            self.leiste.destroy()
            self.notknopf.destroy()
            self.baue_leiste()
            system.setze_sprache(self.werte["sprache"], self.x)
            self.zeige("einst")
        return False

    # ---------- Fotos ----------
    def baue_foto(self, f):
        f.kasten("kopf", 0, 0, 1920, 124)
        self.kopf(f, name("foto", self.werte))
        ordner = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES)
        self.fotos, self.foto_nr = [], 0
        if ordner and Path(ordner) != Path.home():
            gefunden = []
            for wo, unter, dateien in os.walk(ordner):
                unter[:] = [u for u in unter if not u.startswith(".")]
                for d in dateien:
                    if d.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp")) and not d.startswith("."):
                        try:
                            gefunden.append(((Path(wo) / d).stat().st_mtime, str(Path(wo) / d)))
                        except OSError:
                            pass
            self.fotos = [p for _, p in sorted(gefunden, reverse=True)]
        self.foto_bild = f.leg(Gtk.Image(), 200, 134, 1520, 936)
        self.foto_text = f.text("", 60, 200, 520, 1520, 130, 0.5, "weiss")
        if len(self.fotos) > 1:
            f.knopf("hell", lambda: self.blaettere(-1), 24, 480, 150, 220, bild="links")
            f.knopf("hell", lambda: self.blaettere(1), 1746, 480, 150, 220, bild="rechts")
        self.blaettere(0)

    def blaettere(self, d):
        if not self.fotos:
            return self.foto_text.set_text(t("Фотографий пока нет", "Noch keine Fotos", "No photos yet"))
        self.foto_nr = (self.foto_nr + d) % len(self.fotos)
        try:
            p = GdkPixbuf.Pixbuf.new_from_file(self.fotos[self.foto_nr]).apply_embedded_orientation()
            m = min(1520 * self.sx / p.get_width(), 936 * self.sy / p.get_height())
            self.foto_bild.set_from_pixbuf(p.scale_simple(max(1, int(p.get_width() * m)), max(1, int(p.get_height() * m)), GdkPixbuf.InterpType.BILINEAR))
            self.foto_text.set_text("")
        except GLib.Error:
            self.foto_bild.clear()
            self.foto_text.set_text(t("Это фото не открывается", "Dieses Foto geht nicht auf", "This photo cannot be opened"))

    # ---------- YouTube ----------
    def baue_video(self, f):
        self.kopf(f, name("video", self.werte))
        y = self.yt
        feld = f.leg(Gtk.Entry(text=y["worte"], placeholder_text=t("Что посмотреть?", "Was möchtest du sehen?", "What would you like to watch?")), 72, 140, 1180, 100)
        gross = Gtk.CssProvider()
        gross.load_from_data(f"entry {{ font-size: {round(48 * self.s)}px; }}".encode())
        feld.get_style_context().add_provider(gross, 801)
        los = lambda *_: feld.get_text().strip() and self.yt_suche(feld.get_text().strip())
        feld.connect("activate", los)
        f.knopf("video", los, 1276, 140, 330, 100, t("Найти", "Suchen", "Search"), 50)
        f.knopf("hell", self.naechste_sprache_feld, 1630, 140, 218, 100, texte.tastatur(self.werte["sprache"])[1], 44)
        zuletzt = t("Недавние", "Zuletzt", "Recent")
        themen = ([zuletzt] if self.werte["zuletzt"] else []) + self.werte["themen"][:6]
        b = (1776 - 16 * (len(themen) - 1)) / max(1, len(themen))
        for i, thema in enumerate(themen):
            f.knopf("hell" + (" gewaehlt" if thema == y["worte"] or thema == zuletzt and not y["worte"] and y["liste"] else ""),
                    (lambda: self.yt_zuletzt()) if thema == zuletzt else lambda w=thema: self.yt_suche(w), 72 + i * (b + 16), 256, b, 84, thema, 34)
        if y["liste"] is None and self.werte["zuletzt"] and not y["worte"]:
            y["liste"] = list(self.werte["zuletzt"])
        if not y["liste"]:
            f.text(t("Введите название или выберите тему", "Titel eingeben oder Thema wählen", "Type a title or choose a topic") if y["liste"] is None else t("Ничего не найдено", "Nichts gefunden", "Nothing found"), 56, 72, 600, 1776, 100, 0.5, "leise")
        for i, v in enumerate((y["liste"] or [])[:6]):
            self.yt_kachel(f, v, 72 + i % 3 * 562, 356 + i // 3 * 356)
        if y["worte"] and y["liste"]:
            f.knopf("hell", lambda: self.yt_suche(y["worte"], y["seite"] + 1), 1766, 356, 134, 692, bild="rechts")
        GLib.idle_add(lambda: self.boden is f and feld.grab_focus_without_selecting() and False)

    def naechste_sprache_feld(self):
        """Sprache wechseln, ohne die eingetippten Wörter zu verlieren."""
        self.naechste_sprache()
        self.yt["worte"] = next((k.get_text() for k in self.boden.get_children() if isinstance(k, Gtk.Entry)), "")
        self.zeige("video")

    def yt_kachel(self, f, v, x, y):
        k, innen = Gtk.Button(), Flaeche(self)
        k.get_style_context().add_class("hell")
        k.connect("clicked", lambda _: self.yt_spiele(v))
        bild = innen.leg(Gtk.Image(), 8, 6, 526, 226)
        titel = self.schrift(v["titel"], 30)
        titel.set_line_wrap(True)
        titel.set_lines(2)
        titel.set_ellipsize(3)
        titel.set_max_width_chars(1)
        innen.leg(titel, 14, 236, 510, 84)
        if v["dauer"]:
            dauer = t("эфир", "live", "live") if v["dauer"] in ("live", "эфир") else v["dauer"]
            d = Gtk.EventBox()
            d.get_style_context().add_class("dauer")
            d.add(self.schrift(dauer, 28, 0.5))
            innen.leg(d, 396, 184, 130, 42)
        k.add(innen)
        f.leg(k, x, y, 546, 336)

        def da(daten):
            if not daten or self.boden is not f:
                return
            try:
                l = GdkPixbuf.PixbufLoader()
                l.write(daten)
                l.close()
                p, b, h = l.get_pixbuf(), round(526 * self.sx), round(226 * self.sy)
                m = max(b / p.get_width(), h / p.get_height())
                p = p.scale_simple(max(b, round(p.get_width() * m)), max(h, round(p.get_height() * m)), GdkPixbuf.InterpType.BILINEAR)
                bild.set_from_pixbuf(p.new_subpixbuf((p.get_width() - b) // 2, (p.get_height() - h) // 2, b, h))
            except GLib.Error:
                pass
        self.nebenbei(lambda: youtube.vorschau(v["id"]), da)

    def yt_suche(self, worte, seite=0):
        self.yt["lauf"] += 1
        lauf = self.yt["lauf"]
        self.zeig_schleier(t("Поиск…", "Suche…", "Searching…"))

        def fertig(liste):
            if lauf != self.yt["lauf"] or self.seite != "video":
                return
            if liste is None:
                self.weg_schleier()
                self.yt_neu = 0                               # vielleicht ist yt-dlp zu alt
                return self.hinweis(t("Не получилось найти", "Suche ging nicht", "Search failed"), t("Попробуйте ещё раз", "Bitte noch einmal versuchen", "Please try again"), False, 8)
            self.yt.update(worte=worte, seite=seite if liste else 0, liste=liste)
            self.zeige("video")
        self.nebenbei(lambda: youtube.suche(worte, seite), fertig)

    def yt_zuletzt(self):
        self.yt.update(worte="", seite=0, liste=list(self.werte["zuletzt"]))
        self.zeige("video")

    def yt_spiele(self, v, kurs=None):
        self.film, self.film_versuch = v, 1
        self.film_tempo = self.film_tempo if kurs and kurs == self.film_kurs else 1
        self.film_kurs = kurs
        self.zeige("film")

    def film_weg(self):
        """Vom Film zurück dorthin, wo er gestartet wurde."""
        self.zeige("kurs" if self.film_kurs else "video")

    def merke_stelle(self):
        s = self.spieler
        if s and s.lief:
            kurse.merke(self.werte, self.film["id"], s.zeit, s.lang, self.film_kurs)
            system.sichere(self.werte)

    # ---------- Kurse ----------
    def baue_kurse(self, f):
        self.kopf(f, name("kurse", self.werte))
        for i, k in enumerate(self.werte["kurse"][:3]):
            y, st = 160 + i * 300, kurse.stand(self.werte, k["liste"])
            f.kasten("karte", 72, y, 1776, 272)
            f.text(k["name"], 72, 120, y + 36, 760, 110)
            f.text(t(f"Урок {st['nr']} из {st['anzahl']}", f"Lektion {st['nr']} von {st['anzahl']}", f"Lesson {st['nr']} of {st['anzahl']}") if st["nr"] else
                   t("Ещё не начат", "Noch nicht angefangen", "Not started yet"), 46, 122, y + 150, 760, 80, art="leise")
            f.knopf("video", lambda k=k: self.kurs_lade(k, True), 900, y + 56, 480, 160,
                    t("Продолжить", "Weiter", "Continue") if st["nr"] else t("Начать", "Anfangen", "Start"), 62)
            f.knopf("hell", lambda k=k: self.kurs_lade(k), 1404, y + 56, 400, 160, t("Все уроки", "Alle Lektionen", "All lessons"), 46)

    def kurs_lade(self, k, los=False):
        """Lektionen holen, dann weiterlernen (los) oder die Liste zeigen."""
        def da(liste):
            if lauf != self.kurs_lauf:
                return
            if not liste:
                self.weg_schleier()
                self.yt_neu = 0
                return self.hinweis(t("Курс не открылся", "Kurs geht nicht auf", "Course won't open"), t("Попробуйте ещё раз", "Bitte noch einmal versuchen", "Please try again"), False, 8)
            self.kurs, self.kurs_listen[k["liste"]] = k, liste
            nr = kurse.naechste(liste, kurse.stand(self.werte, k["liste"]))
            self.kurs_seite = nr // 7
            self.kurs_spiele(nr) if los else self.zeige("kurs")
        lauf = self.kurs_lauf
        if k["liste"] in self.kurs_listen:
            return da(self.kurs_listen[k["liste"]])
        self.zeig_schleier(t("Загрузка…", "Lädt…", "Loading…"))
        self.nebenbei(lambda: youtube.kurs(k["liste"], k.get("bis")), da)

    def kurs_spiele(self, nr):
        liste = self.kurs_listen[self.kurs["liste"]]
        kurse.stand(self.werte, self.kurs["liste"]).update(video=liste[nr]["id"], nr=nr + 1, anzahl=len(liste))
        system.sichere(self.werte)
        self.kurs_seite = nr // 7
        self.yt_spiele(liste[nr], self.kurs["liste"])

    def baue_kurs(self, f):
        self.kopf(f, self.kurs["name"])
        liste, st = self.kurs_listen[self.kurs["liste"]], kurse.stand(self.werte, self.kurs["liste"])
        weiter = kurse.naechste(liste, st)
        for i, v in enumerate(liste[self.kurs_seite * 7:][:7]):
            nr, y = self.kurs_seite * 7 + i, 150 + i * 130
            k, innen = Gtk.Button(), Flaeche(self)
            k.get_style_context().add_class("hell")
            k.connect("clicked", lambda _, nr=nr: self.kurs_spiele(nr))
            innen.text("✓" if v["id"] in st["fertig"] else "▶" if nr == weiter else "", 54, 24, 0, 70, 106, 0.5, "blau")
            innen.text(str(nr + 1), 50, 100, 0, 90, 106, 0.5)
            titel = innen.text(v["titel"], 38, 206, 0, 1130, 106)
            titel.set_ellipsize(3)
            titel.set_max_width_chars(1)
            innen.text(v["dauer"], 38, 1350, 0, 170, 106, 1.0, "leise")
            k.add(innen)
            f.leg(k, 72, y, 1560, 114)
            if nr == weiter:
                GLib.idle_add(lambda k=k: self.boden is f and k.grab_focus() and False)
        if self.kurs_seite:
            f.knopf("hell", lambda: self.kurs_blaettere(-1), 1656, 150, 192, 436, "▲", 80)
        if (self.kurs_seite + 1) * 7 < len(liste):
            f.knopf("hell", lambda: self.kurs_blaettere(1), 1656, 608, 192, 436, "▼", 80)

    def kurs_blaettere(self, d):
        self.kurs_seite += d
        self.zeige("kurs")

    def baue_kurs_ende(self, f):
        self.kopf(f, self.kurs["name"])
        liste, st = self.kurs_listen[self.kurs["liste"]], kurse.stand(self.werte, self.kurs["liste"])
        alles = all(v["id"] in st["fertig"] for v in liste)
        f.text(t("Курс пройден!", "Kurs geschafft!", "Course finished!") if alles else t("Урок пройден", "Lektion geschafft", "Lesson finished"), 110, 72, 230, 1776, 180, 0.5)
        if not alles:
            nr = kurse.naechste(liste, st)
            titel = f.text(f"{nr + 1}. {liste[nr]['titel']}", 44, 172, 420, 1576, 90, 0.5, "leise")
            titel.set_ellipsize(3)
            titel.set_max_width_chars(1)
            weiter = f.knopf("video", lambda: self.kurs_spiele(nr), 460, 550, 1000, 200, t("Следующий урок", "Nächste Lektion", "Next lesson"), 80)
            GLib.idle_add(lambda: self.boden is f and weiter.grab_focus() and False)
        f.knopf("hell", lambda: self.zeige("kurs"), 660, 800, 600, 140, t("Все уроки", "Alle Lektionen", "All lessons"), 56)

    def film_langsam(self):
        self.film_tempo = 1 if self.film_tempo != 1 else .75
        if self.spieler:
            self.spieler.ruf("set_property", "speed", self.film_tempo)
        stil = self.tempo_knopf.get_style_context()
        (stil.add_class if self.film_tempo != 1 else stil.remove_class)("gewaehlt")

    def baue_film(self, f):
        self.film_teile = []
        f.kasten("kopf", 0, 0, 1920, 124)
        self.uhren.append(f.text("", 60, 1560, 0, 324, 124, 1.0))
        f.knopf("", lambda: self.zeige("start"), 20, 14, 320, 96, t("Домой", "Start", "Home"), 50, "haus")
        f.knopf("hell", self.film_weg, 360, 14, 230, 96, t("Назад", "Zurück", "Back"), 46)
        titel = f.text(self.film["titel"], 38, 620, 0, 640 if self.film_kurs else 960, 124)
        if self.film_kurs:
            self.tempo_knopf = f.knopf("hell" + (" gewaehlt" if self.film_tempo != 1 else ""), self.film_langsam, 1284, 14, 290, 96,
                                       t("Медленнее", "Langsamer", "Slower"), 44)
        titel.set_ellipsize(3)
        titel.set_max_width_chars(1)
        f.kasten("kopf", 0, 912, 1920, 168)
        f.knopf("", lambda: self.springe(-10), 24, 936, 170, 120, t("−10 с", "−10 s", "−10 s"), 42)
        self.pause = f.knopf("video", self.halte_an, 210, 936, 270, 120, t("Пауза", "Pause", "Pause"), 50)
        self.pause.grab_focus()
        f.knopf("", lambda: self.springe(10), 496, 936, 170, 120, t("+10 с", "+10 s", "+10 s"), 42)
        klick = f.leg(Gtk.EventBox(), 690, 936, 480, 60)
        klick.set_visible_window(False)
        self.balken = Gtk.ProgressBar()
        klick.add(self.balken)
        klick.connect("button-press-event", lambda w, e: self.springe(e.x / w.get_allocated_width() * 100, "absolute-percent"))
        self.film_zeit = f.text(t("Загрузка…", "Lädt…", "Loading…"), 36, 690, 1000, 480, 60, 0.5)
        f.knopf("hell", lambda: self.film_ton(-10), 1190, 936, 110, 120, "−", 68)
        self.film_laut = f.text("", 38, 1300, 936, 120, 120, 0.5)
        f.knopf("hell", lambda: self.film_ton(10), 1420, 936, 110, 120, "+", 68)
        f.knopf("", self.film_gross, 1550, 936, 346, 120, t("Большой экран", "Großes Bild", "Full screen"), 40)
        self.film_teile = [k for k in f.get_children()]
        self.leinwand = Gtk.DrawingArea()
        self.leinwand.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self.leinwand.connect("button-press-event", lambda *_: self.film_gross() if self.film_ist_gross else self.halte_an())
        self.film_ist_gross = False
        f.leg(self.leinwand, 0, 124, 1920, 788)
        self.film_ton(0)

        def los():
            if self.boden is not f:
                return False
            self.leinwand.realize()
            self.leinwand.get_window().ensure_native()
            self.film_los(kurse.stelle(self.werte, self.film["id"]))
            return False
        GLib.timeout_add(150, los)

    def film_los(self, ab=0):
        self.spieler = youtube.Spieler(self.leinwand.get_window().get_xid(), self.film["id"], ab, self.film_tempo)
        GLib.timeout_add(400, self.film_takt, self.spieler)

    def film_takt(self, spieler):
        if self.spieler is not spieler:
            return False
        ende, stand = spieler.ende(), spieler.stand()
        if ende is not None or (stand is None and time.monotonic() - spieler.start > 60 and not self.film_lief()):
            # YouTube lehnt vor allem lange Videos ab und zu grundlos ab (403). Mit einer frischen Adresse geht es dann.
            fehlt = not ende or (spieler.lang and spieler.zeit < spieler.lang - 15)
            if fehlt and self.film_versuch < 4:
                self.film_versuch += 1
                spieler.schluss()
                print("mpv, neuer Versuch:", spieler.letztes, file=sys.stderr, flush=True)
                self.film_zeit.set_text(t("Загрузка…", "Lädt…", "Loading…"))
                self.film_los(spieler.zeit)
                return False
            self.zeige("kurs_ende") if self.film_kurs and not fehlt else self.film_weg()
            if fehlt:
                self.yt_neu = 0
                print("mpv:", spieler.letztes, file=sys.stderr, flush=True)
                self.hinweis(t("Видео не открывается", "Video geht nicht", "Video won't open"), t("Выберите другое", "Bitte ein anderes wählen", "Please choose another one"), False, 8)
            return False
        if stand:
            if not self.film_lief():
                spieler.lief, spieler.ab = True, stand[0]
                if not self.film_kurs:
                    alt = [v for v in self.werte["zuletzt"] if v["id"] != self.film["id"]]
                    self.werte["zuletzt"] = ([self.film] + alt)[:6]
                    system.sichere(self.werte)
            zeit, lang, pause = stand
            spieler.zeit, spieler.lang = zeit, lang
            if zeit > spieler.ab + 30:
                self.film_versuch = 1                         # läuft wieder richtig
            if time.monotonic() > self.film_gemerkt + 20:
                self.film_gemerkt = time.monotonic()
                self.merke_stelle()                           # falls der Computer einfach ausgeht
            self.balken.set_fraction(min(1, zeit / lang) if lang else 0)
            self.film_zeit.set_text(f"{youtube.dauer(zeit)} / {youtube.dauer(lang)}" if lang else youtube.dauer(zeit))
            self.pause.get_child().set_text(t("Играть", "Weiter", "Play") if pause else t("Пауза", "Pause", "Pause"))
        return True

    def film_lief(self):
        return bool(self.spieler and self.spieler.lief)

    def halte_an(self):
        if self.spieler:
            self.spieler.ruf("cycle", "pause")

    def springe(self, wert, art="relative"):
        s = self.spieler
        if s:
            s.ruf("seek", wert, art)
            s.zeit = max(0, s.zeit + wert if art == "relative" else s.lang * wert / 100)

    def film_ton(self, d):
        t = system.ton()
        if t and d:
            system.setze_ton((0 if t[1] else t[0]) + d)
            t = system.ton()
        self.film_laut.set_text("—" if not t else "0%" if t[1] else f"{t[0]}%")

    def film_gross(self):
        """Video über den ganzen Bildschirm. Ein Klick irgendwo oder Esc macht es wieder klein."""
        self.film_ist_gross = g = not self.film_ist_gross
        for k in self.film_teile:
            k.set_visible(not g)
        self.leinwand.set_size_request(self.g.width, self.g.height if g else round(788 * self.sy))
        self.boden.move(self.leinwand, 0, 0 if g else round(124 * self.sy))
        if not g:
            self.pause.grab_focus()

    # ---------- Wetter ----------
    def nebenbei(self, arbeit, fertig):
        """Aus dem Internet laden, ohne dass der Bildschirm hängt. Bei Fehlern kommt None an."""
        def tu():
            try:
                ergebnis = arbeit()
            except Exception as fehler:                       # kein Internet, Dienst weg, unerwartete Antwort
                print("Laden:", fehler, file=sys.stderr, flush=True)
                ergebnis = None
            GLib.idle_add(lambda: fertig(ergebnis) and False)
        threading.Thread(target=tu, daemon=True).start()

    def wetter_wache(self, jetzt):
        if self.wetter and jetzt - self.wetter_zeit > 3 * 3600:
            self.wetter = None                                # lieber nichts zeigen als altes Wetter
            self.male_wetter_knopf()
        ort = self.werte["ort"]
        if not ort or self.wetter_laedt or jetzt < self.wetter_naechste:
            return
        self.wetter_laedt = True

        def fertig(w):
            self.wetter_laedt = False
            self.wetter_naechste = time.monotonic() + (1200 if w else 60)
            if w and ort == self.werte["ort"]:
                self.wetter, self.wetter_zeit = w, time.monotonic()
                self.male_wetter_knopf()
                if self.seite == "wetter" and not self.schleier:
                    self.zeige("wetter")
        self.nebenbei(lambda: wetter.lade(ort), fertig)

    def male_wetter_knopf(self):
        k = self.wetter_knopf
        if not k:
            return
        if k.get_child():
            k.get_child().destroy()
        reihe = Gtk.Box(spacing=round(20 * self.s), halign=Gtk.Align.CENTER)
        reihe.add(self.bild(self.wetter["bild"] if self.wetter else "heiter", .68))
        reihe.add(self.schrift(self.wetter["grad"], 64) if self.wetter else self.schrift(t("Погода", "Wetter", "Weather"), 48))
        k.add(reihe)
        k.show_all()

    def baue_wetter(self, f):
        self.kopf(f, name("wetter", self.werte))
        if not self.werte["ort"]:
            return self.baue_ort(f)
        w = self.wetter
        if not w:
            return f.text(t("Погода загружается…", "Wetter wird geladen…", "Loading the weather…") if self.netz.get_network_available() else t("Нет интернета", "Kein Internet", "No internet"), 64, 72, 460, 1776, 130, 0.5)
        f.kasten("karte", 72, 146, 1776, 330)
        f.leg(self.bild(w["bild"], 1.9), 110, 176, 270, 270)
        f.text(w["grad"], 150, 420, 176, 460, 170)
        f.text(wetter.worte(w["code"]), 50, 424, 356, 720, 80)
        f.text(self.werte["ort"]["name"], 50, 1160, 166, 650, 70)
        for i, zeile in enumerate((t("Ощущается как", "Gefühlt", "Feels like") + f" {w['gefuehlt']}",
                                   t("Ветер", "Wind", "Wind") + f" {w['wind']} " + t("м/с", "m/s", "m/s"),
                                   t("Влажность", "Luftfeuchte", "Humidity") + f" {w['feucht']}%",
                                   t("Вероятность осадков", "Regenrisiko", "Chance of rain") + f" {w['regen']}%")):
            f.text(zeile, 40, 1160, 240 + i * 54, 650, 54, art="leise")
        for i, s in enumerate(w["stunden"][:8]):
            x = 72 + i * 224
            f.kasten("karte", x, 500, 208, 250)
            f.text(s["uhr"], 38, x, 510, 208, 50, 0.5, "leise")
            f.leg(self.bild(s["bild"], .6), x, 562, 208, 84)
            f.text(s["grad"], 50, x, 648, 208, 56, 0.5)
            f.text(f"{s['regen']}%", 30, x, 702, 208, 40, 0.5, "blau")
        for i, d in enumerate(w["tage"][:6]):
            x, tag = 72 + i * 299, date.fromisoformat(d["tag"])
            f.kasten("karte", x, 774, 281, 280)
            f.text(t("сегодня", "heute", "today") if i == 0 else t("завтра", "morgen", "tomorrow") if i == 1 else texte.tag(tag.weekday()), 38, x, 784, 281, 50, 0.5)
            f.leg(self.bild(d["bild"], .7), x, 838, 281, 98)
            f.text(f"{d['max']}  {d['min']}", 46, x, 940, 281, 56, 0.5)
            f.text(f"{d['regen']}%", 32, x, 1000, 281, 42, 0.5, "blau")

    def baue_ort(self, f):
        """Erscheint nur, solange noch kein Ort eingestellt ist."""
        f.text(t("В каком городе вы живёте?", "In welcher Stadt wohnst du?", "Which town do you live in?"), 64, 72, 170, 1776, 110, 0.5)
        feld = f.leg(Gtk.Entry(), 360, 310, 820, 110)
        gross = Gtk.CssProvider()
        gross.load_from_data(f"entry {{ font-size: {round(52 * self.s)}px; }}".encode())
        feld.get_style_context().add_provider(gross, 801)
        meldung = f.text("", 48, 72, 440, 1776, 80, 0.5, "leise")
        knoepfe = []

        def nimm(ort):
            self.werte["ort"] = ort
            system.sichere(self.werte)
            self.wetter, self.wetter_naechste = None, 0
            self.zeige("wetter")

        def fertig(orte):
            if self.boden is not f:                           # Seite wurde inzwischen verlassen
                return
            meldung.set_text(t("Нет связи, попробуйте ещё раз", "Keine Verbindung, bitte noch einmal versuchen", "No connection, please try again") if orte is None else t("Выберите город", "Stadt auswählen", "Choose your town") if orte else t("Город не найден", "Stadt nicht gefunden", "Town not found"))
            for i, o in enumerate(orte or ()):
                k = f.knopf("hell", lambda o=o: nimm(o), 260, 540 + i * 126, 1400, 110, f"{o['name']}  ({o['land']})", 40)
                k.get_child().set_ellipsize(3)
                k.show_all()
                knoepfe.append(k)

        def los(*_):
            name = feld.get_text().strip()
            while knoepfe:
                knoepfe.pop().destroy()
            if name:
                meldung.set_text(t("Поиск…", "Suche…", "Searching…"))
                self.nebenbei(lambda: wetter.suche(name), fertig)

        feld.connect("activate", los)
        f.knopf("", los, 1210, 310, 350, 110, t("Найти", "Suchen", "Search"), 50)
        GLib.idle_add(lambda: self.boden is f and feld.grab_focus() and False)

    # ---------- Leiste über den Programmen ----------
    def baue_leiste(self):
        self.leiste = Gtk.Window(title="Launcher-Leiste")
        self.leiste.set_type_hint(Gdk.WindowTypeHint.DOCK)
        self.leiste.set_accept_focus(False)
        self.leiste.set_keep_above(True)
        self.leiste.set_default_size(self.g.width, round(124 * self.sy))
        self.leiste.move(self.g.x, self.g.y)
        f = Flaeche(self)
        f.knopf("", self.heim, 20, 14, 320, 96, t("Домой", "Start", "Home"), 50, "haus")
        f.knopf("hell", self.geh_zurueck, 360, 14, 230, 96, t("Назад", "Zurück", "Back"), 46)
        self.titel = f.text("", 44, 600, 0, 240, 124, 0.5)
        k = f.knopf("hell", self.naechste_sprache, 850, 14, 170, 96, texte.tastatur(self.werte["sprache"])[1], 44)
        self.sprach_knopf = k.get_child()
        f.text(t("Громкость", "Lautstärke", "Volume"), 34, 1050, 0, 190, 124, 1.0, "leise")
        f.knopf("hell", lambda: self.lauter(-10), 1260, 14, 120, 96, "−", 68)
        self.ton_zahl = f.text("", 38, 1380, 0, 130, 124, 0.5)
        f.knopf("hell", lambda: self.lauter(10), 1510, 14, 120, 96, "+", 68)
        self.leisten_uhr = f.text("", 60, 1650, 0, 234, 124, 1.0)
        f.set_size_request(self.g.width, round(124 * self.sy))
        self.leiste.add(f)
        f.show_all()
        # Bei Vollbild-Videos verdeckt das Video die Leiste. Dann bleibt dieser Knopf darüber.
        self.notknopf = Gtk.Window(type=Gtk.WindowType.POPUP)
        n = Flaeche(self)
        n.knopf("", self.heim, 0, 0, 320, 96, t("Домой", "Start", "Home"), 50, "haus")
        self.notknopf.add(n)
        self.notknopf.move(self.g.x + round(20 * self.sx), self.g.y + round(14 * self.sy))
        n.show_all()

    def naechste_sprache(self):
        l = self.werte["sprachen"]
        self.nimm_sprache(l[(l.index(self.werte["sprache"]) + 1) % len(l)] if self.werte["sprache"] in l else l[0])

    def lauter(self, d):
        jetzt = system.ton()
        if jetzt:
            system.setze_ton((0 if jetzt[1] else jetzt[0]) + d)
        self.zeig_ton()

    def zeig_ton(self):
        t = system.ton()
        self.ton_zahl.set_text("—" if not t else "0%" if t[1] else f"{t[0]}%")

    def zeig_leiste(self):
        self.leiste.show()
        faktor = self.leiste.get_scale_factor()
        self.x.reserviere_oben(self.leiste.get_window().get_xid(), round((self.g.y + 124 * self.sy) * faktor),
                               self.g.x * faktor, (self.g.x + self.g.width) * faktor - 1)
        self.zeig_ton()

    # ---------- Programme beobachten ----------
    def app_fenster(self):
        eigene = {w.get_window().get_xid() for w in (self.w, self.leiste) if w.get_window()}
        return [f for f in self.x.fenster() if f not in self.app["vorher"] and f not in eigene]

    def geh_zurueck(self):
        """Eine Seite zurück. Tut sich nichts und liegt ein älteres Fenster darunter, das oberste schließen."""
        da = self.app_fenster() if self.app else []
        oben = self.x.aktiv()
        titel = self.x.titel(oben)
        self.x.zurueck()

        def pruefe():
            jetzt = self.app_fenster() if self.app else []
            if len(jetzt) > 1 and oben in jetzt[1:] and self.x.aktiv() == oben and self.x.titel(oben) == titel:
                self.x.schliesse(oben)
                self.x.aktiviere([f for f in jetzt if f != oben][-1])
            return False
        if oben in da[1:]:
            GLib.timeout_add(1200, pruefe)

    def fenster_takt(self):
        a = self.app
        if not a:
            return True
        # Ein Link kann in einem Browserfenster landen, das schon vorher offen war: dann gehört es ab jetzt dazu.
        if a["gesehen"]:
            a["vorher"] -= {f for f in a["vorher"] if f == self.x.aktiv() or self.x.hat_zustand(f, "DEMANDS_ATTENTION")}
        da = self.app_fenster()
        for f in da:
            if f not in a["gesehen"]:
                if not a["gesehen"]:
                    self.zeig_leiste()
                a["gesehen"].add(f)
                if not self.x.lies(f, "WM_TRANSIENT_FOR"):
                    self.x.ohne_rahmen(f)
                    self.x.maximiere(f)
                self.x.aktiviere(f)
        if a["gesehen"] and not da:
            self.app = None
            self.leiste.hide()
            self.notknopf.hide()
            self.zeige("start")
            self.w.fullscreen()
            self.w.present_with_time(GdkX11.x11_get_server_time(self.w.get_window()))
        elif not a["gesehen"] and time.monotonic() - a["seit"] > 60:
            self.app = None
            self.wach.setze(False)
            self.weg_schleier()
            self.hinweis(t("Не получилось открыть", "Öffnen ging nicht", "Could not open it"), t("Попробуйте ещё раз", "Bitte noch einmal versuchen", "Please try again"), False, 8)
        else:
            voll = bool(da) and self.x.hat_zustand(self.x.aktiv(), "FULLSCREEN") and self.x.aktiv() in da
            (self.notknopf.show if voll else self.notknopf.hide)()
            if da and all(self.x.hat_zustand(f, "HIDDEN") for f in da):
                self.x.aktiviere(da[-1])                     # aus Versehen verkleinert: gleich wieder holen
        return True

    def heim(self):
        """Programm schließen. Fragt es noch etwas nach, bleibt es sichtbar."""
        if self.app:
            for f in self.app_fenster():
                self.x.schliesse(f)

    # ---------- Uhr, Maus, Tastatur ----------
    def takt(self):
        self.zeig_uhr()
        maeuse, tasten = system.geraete()
        if self.tastaturen is not None and set(tasten) - set(self.tastaturen):
            system.setze_sprache(self.werte["sprache"], self.x)     # neue Tastatur bekommt wieder ihre Sprache
        self.tastaturen = tasten
        jetzt = time.monotonic()
        if maeuse:
            self.maus_weg_seit = None
            if self.maus_da is False:
                self.hinweis(t("Мышь подключена", "Maus verbunden", "Mouse connected"), t("Всё работает", "Alles funktioniert", "Everything works"), True, 4, "maus")
            self.maus_da = True
        else:
            self.maus_weg_seit = self.maus_weg_seit or jetzt
            if self.maus_da is not False and jetzt - self.maus_weg_seit >= 2:       # kurze Aussetzer nicht melden
                self.maus_da = False
                self.hinweis(t("Мышь отключилась", "Maus getrennt", "Mouse disconnected"),
                             t("Выньте её и вставьте снова", "Herausziehen und neu einstecken", "Unplug it and plug it in again"), False, 0, "maus")
        if self.karte and self.karte_zeit and jetzt > self.karte_zeit:
            self.weg_hinweis()
        if self.app or self.seite != "start":
            self.x.halte_wach()
        if jetzt > self.yt_neu and youtube.bereit() and not self.spieler and self.netz.get_network_available():
            self.yt_neu = jetzt + 3 * 86400
            self.nebenbei(youtube.erneuere, lambda _: None)
        self.wetter_wache(jetzt)
        self.zeig_zustand()
        return True

    def zeig_uhr(self):
        z = time.localtime()
        for u in self.uhren:
            u.set_text(f"{z.tm_hour}:{z.tm_min:02}")
        if self.seite == "start":
            self.uhr.set_text(f"{z.tm_hour}:{z.tm_min:02}")
            self.tag.set_text(texte.tag(z.tm_wday))
            self.datum.set_text(texte.datum(z.tm_mday, z.tm_mon))

    def zeig_zustand(self):
        def male(k, gut, ja, nein):
            if k:
                c = k.get_style_context()
                c.remove_class("schlecht" if gut else "gut")
                c.add_class("gut" if gut else "schlecht")
                k.get_child().set_text(ja if gut else nein)
        da = self.maus_da is not False
        if self.chip and self.chip_da != da:                 # kleines Mausbild: grün oder rot und durchgestrichen
            self.chip_da = da
            c = self.chip.get_style_context()
            c.remove_class("schlecht" if da else "gut")
            c.add_class("gut" if da else "schlecht")
            if self.chip.get_child():
                self.chip.get_child().destroy()
            self.chip.add(self.bild("maus" if da else "maus_weg", .58))
            self.chip.show_all()
        male(self.maus_text, da, t("Мышь подключена", "Maus verbunden", "Mouse connected"), t("Мышь отключена", "Maus fehlt", "Mouse missing"))
        male(self.netz_text, self.netz.get_network_available(), t("Интернет есть", "Internet verbunden", "Internet connected"), t("Интернета нет", "Kein Internet", "No internet"))

    def hinweis(self, gross, klein, gut, sekunden, bild="einst"):
        """Große Karte über allem. Mit 0 Sekunden bleibt sie, bis sie weggeklickt wird oder die Maus wieder da ist."""
        self.weg_hinweis()
        k = Gtk.Window(type=Gtk.WindowType.POPUP)
        k.get_style_context().add_class("gut" if gut else "schlecht")
        k.get_style_context().add_class("eckig")
        f = Flaeche(self)
        f.set_size_request(round(1300 * self.sx), round(420 * self.sy))
        f.put(self.bild(bild, 1.7), round(60 * self.sx), round(90 * self.sy))
        f.text(gross, 88, 330, 60, 930, 130)
        f.text(klein, 50, 334, 180, 930, 80, art="duenn")
        if not gut:
            f.knopf("hell", self.weg_hinweis, 334, 290, 360, 100, t("Понятно", "Verstanden", "OK"), 46)
        k.add(f)
        k.move(self.g.x + round(310 * self.sx), self.g.y + round(330 * self.sy))
        k.show_all()
        self.karte, self.karte_zeit = k, time.monotonic() + sekunden if sekunden else 0

    def weg_hinweis(self):
        if self.karte:
            self.karte.destroy()
            self.karte = None

    # ---------- Tasten und Ende ----------
    def taste(self, _, e):
        if e.keyval in (Gdk.KEY_Escape, Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_space) and self.karte:
            self.weg_hinweis()                               # geht auch ganz ohne Maus
            return True
        if self.seite == "film":
            if e.keyval == Gdk.KEY_Escape:
                self.film_gross() if self.film_ist_gross else self.film_weg()
                return True
            if e.keyval in (Gdk.KEY_Left, Gdk.KEY_Right):
                self.springe(-10 if e.keyval == Gdk.KEY_Left else 10)
                return True
            if e.keyval == Gdk.KEY_space:
                self.halte_an()
                return True
        if e.keyval == Gdk.KEY_Escape and not self.app:
            if self.schleier:
                self.yt["lauf"] += 1                          # laufende Suche verwerfen
                self.kurs_lauf += 1
                self.weg_schleier()
            elif self.seite != "start":
                self.zeige("kurse" if self.seite in ("kurs", "kurs_ende") else "start")
            return True
        if self.seite == "foto" and e.keyval in (Gdk.KEY_Left, Gdk.KEY_Right):
            self.blaettere(-1 if e.keyval == Gdk.KEY_Left else 1)
            return True
        return False

    def aktualisiere(self):
        """Strg+Umschalt+F11: neue Fassung vom USB-Stick holen und neu starten."""
        if self.holt_neues:
            return
        if self.app:
            return self.hinweis(t("Сначала закройте программу", "Erst das Programm schließen", "Close the program first"), t("Потом ещё раз Ctrl+Shift+F11", "Dann noch einmal Strg+Umschalt+F11", "Then press Ctrl+Shift+F11 again"), False, 8)
        self.holt_neues = True
        self.hinweis(t("Обновление…", "Aktualisiere…", "Updating…"), t("Не вынимайте флешку", "Den Stick bitte stecken lassen", "Please leave the stick in"), True, 0)

        def tu():
            try:
                aktualisieren.hole(aktualisieren.finde())
                return "gut"
            except aktualisieren.KeinStick:
                return "kein"

        def fertig(ergebnis):
            self.holt_neues = False
            if ergebnis == "gut":
                return self.neustart()
            if ergebnis == "kein":
                return self.hinweis(t("Флешка не найдена", "Kein Stick gefunden", "No stick found"), t("На ней должна быть папка лаунчера", "Der Launcher-Ordner muss darauf sein", "It must contain the launcher folder"), False, 0)
            self.hinweis(t("Не обновилось", "Update ging nicht", "Update failed"), t("Осталась прежняя версия", "Die alte Fassung bleibt", "The old version is kept"), False, 0)
        self.nebenbei(tu, fertig)

    def neustart(self):
        if self.spieler:
            self.merke_stelle()
            self.spieler.schluss()
        self.wach.setze(False)
        system.entsperre_schreibtisch()
        datei = str(aktualisieren.HIER / "launcher.py")
        os.execv(sys.executable, [sys.executable, datei, "--aktualisiert"])

    def beenden(self):
        if self.spieler:
            self.merke_stelle()
            self.spieler.schluss()
        self.wach.setze(False)
        system.entsperre_schreibtisch()
        Gtk.main_quit()


if __name__ == "__main__":
    if "--zurueckstellen" in sys.argv:
        system.entsperre_schreibtisch()
        sys.exit()
    signal.signal(signal.SIGCHLD, signal.SIG_DFL)
    system.sperre_schreibtisch()
    launcher = Launcher()
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, launcher.beenden)
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, launcher.beenden)
    Gtk.main()
