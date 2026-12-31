"""Kleine Hilfe für Fenster unter X11, ohne Zusatzpakete (ctypes + libX11)."""
import ctypes as C
import threading

X = C.CDLL("libX11.so.6")
Fenster, Atom, Anzeige = C.c_ulong, C.c_ulong, C.c_void_p


class ClientMessage(C.Structure):
    _fields_ = [("type", C.c_int), ("serial", C.c_ulong), ("send_event", C.c_int), ("display", Anzeige),
                ("window", Fenster), ("message_type", Atom), ("format", C.c_int), ("data", C.c_long * 5)]


class Tastendruck(C.Structure):
    _fields_ = [("type", C.c_int), ("serial", C.c_ulong), ("send_event", C.c_int), ("display", Anzeige),
                ("window", Fenster), ("root", Fenster), ("subwindow", Fenster), ("time", C.c_ulong),
                ("x", C.c_int), ("y", C.c_int), ("x_root", C.c_int), ("y_root", C.c_int), ("state", C.c_uint), ("keycode", C.c_uint)]


class Ereignis(C.Union):
    _fields_ = [("type", C.c_int), ("client", ClientMessage), ("taste", Tastendruck), ("platz", C.c_long * 24)]


X.XOpenDisplay.restype, X.XOpenDisplay.argtypes = Anzeige, [C.c_char_p]
X.XDefaultRootWindow.restype, X.XDefaultRootWindow.argtypes = Fenster, [Anzeige]
X.XInternAtom.restype, X.XInternAtom.argtypes = Atom, [Anzeige, C.c_char_p, C.c_int]
X.XGetWindowProperty.argtypes = [Anzeige, Fenster, Atom, C.c_long, C.c_long, C.c_int, Atom, C.POINTER(Atom),
                                 C.POINTER(C.c_int), C.POINTER(C.c_ulong), C.POINTER(C.c_ulong), C.POINTER(C.c_void_p)]
X.XChangeProperty.argtypes = [Anzeige, Fenster, Atom, Atom, C.c_int, C.c_int, C.c_void_p, C.c_int]
X.XSendEvent.argtypes = [Anzeige, Fenster, C.c_int, C.c_long, C.c_void_p]
X.XFree.argtypes = X.XFlush.argtypes = [C.c_void_p]
X.XKeysymToKeycode.argtypes, X.XKeysymToKeycode.restype = [Anzeige, C.c_ulong], C.c_ubyte
X.XGrabKey.argtypes = [Anzeige, C.c_int, C.c_uint, Fenster, C.c_int, C.c_int, C.c_int]
X.XResetScreenSaver.argtypes = [Anzeige]
X.XNextEvent.argtypes = [Anzeige, C.c_void_p]
X.XkbLockGroup.argtypes = [Anzeige, C.c_uint, C.c_uint]
X.XInitThreads()

# Fenster können jederzeit verschwinden. Der übliche Fehlerbehandler würde dann das Programm beenden.
_Fehler = C.CFUNCTYPE(C.c_int, Anzeige, C.c_void_p)
_ruhig = _Fehler(lambda d, e: 0)
X.XSetErrorHandler.argtypes = [_Fehler]


class Schirm:
    def __init__(self):
        X.XSetErrorHandler(_ruhig)
        self.d = X.XOpenDisplay(None)
        if not self.d:
            raise RuntimeError("Kein X11-Bildschirm gefunden")
        self.wurzel = X.XDefaultRootWindow(self.d)

    def atom(self, name):
        return X.XInternAtom(self.d, name.encode(), 0)

    def lies(self, fenster, name):
        """Eigenschaft als Liste von Zahlen (32-Bit-Werte)."""
        art, form = Atom(), C.c_int()
        n, rest, daten = C.c_ulong(), C.c_ulong(), C.c_void_p()
        X.XGetWindowProperty(self.d, fenster, self.atom(name), 0, 4096, 0, 0, C.byref(art), C.byref(form),
                             C.byref(n), C.byref(rest), C.byref(daten))
        if not daten.value:
            return []
        werte = list(C.cast(daten, C.POINTER(C.c_ulong))[:n.value]) if form.value == 32 else []
        X.XFree(daten)
        return werte

    def fenster(self):
        """Alle normalen Programmfenster (keine Leisten, kein Schreibtisch)."""
        weg = {self.atom("_NET_WM_WINDOW_TYPE_" + a) for a in ("DOCK", "DESKTOP", "SPLASH", "NOTIFICATION", "TOOLTIP")}
        return [f for f in self.lies(self.wurzel, "_NET_CLIENT_LIST")
                if not weg & set(self.lies(f, "_NET_WM_WINDOW_TYPE"))]

    def titel(self, fenster):
        art, form = Atom(), C.c_int()
        n, rest, daten = C.c_ulong(), C.c_ulong(), C.c_void_p()
        X.XGetWindowProperty(self.d, fenster, self.atom("_NET_WM_NAME"), 0, 1024, 0, 0, C.byref(art), C.byref(form),
                             C.byref(n), C.byref(rest), C.byref(daten))
        if not daten.value:
            return b""
        wert = C.string_at(daten, n.value) if form.value == 8 else b""
        X.XFree(daten)
        return wert

    def pid(self, fenster):
        return (self.lies(fenster, "_NET_WM_PID") or [0])[0]

    def aktiv(self):
        return (self.lies(self.wurzel, "_NET_ACTIVE_WINDOW") or [0])[0]

    def hat_zustand(self, fenster, name):
        return self.atom("_NET_WM_STATE_" + name) in self.lies(fenster, "_NET_WM_STATE")

    def melde(self, fenster, name, *werte):
        e = Ereignis()
        e.client.type, e.client.display, e.client.window = 33, self.d, fenster
        e.client.message_type, e.client.format = self.atom(name), 32
        for i, w in enumerate(werte):
            e.client.data[i] = w
        X.XSendEvent(self.d, self.wurzel, 0, (1 << 19) | (1 << 20), C.byref(e))
        X.XFlush(self.d)

    def schliesse(self, fenster):
        self.melde(fenster, "_NET_CLOSE_WINDOW", 0, 2)

    def aktiviere(self, fenster):
        self.melde(fenster, "_NET_ACTIVE_WINDOW", 2, 0, 0)

    def maximiere(self, fenster):
        self.melde(fenster, "_NET_WM_STATE", 0, self.atom("_NET_WM_STATE_FULLSCREEN"), 0, 2)
        self.melde(fenster, "_NET_WM_STATE", 1, self.atom("_NET_WM_STATE_MAXIMIZED_VERT"),
                   self.atom("_NET_WM_STATE_MAXIMIZED_HORZ"), 2)

    def ohne_rahmen(self, fenster):
        """Titelleiste mit den kleinen Knöpfen weglassen."""
        art, feld = self.atom("_MOTIF_WM_HINTS"), (C.c_long * 5)(2, 0, 0, 0, 0)
        X.XChangeProperty(self.d, fenster, art, art, 32, 0, feld, 5)
        X.XFlush(self.d)

    def reserviere_oben(self, fenster, hoehe, x1, x2):
        """Platz am oberen Rand, den maximierte Fenster frei lassen."""
        for name, werte in (("_NET_WM_STRUT_PARTIAL", [0, 0, hoehe, 0, 0, 0, 0, 0, x1, x2, 0, 0]),
                            ("_NET_WM_STRUT", [0, 0, hoehe, 0])):
            feld = (C.c_long * len(werte))(*werte)
            X.XChangeProperty(self.d, fenster, self.atom(name), self.atom("CARDINAL"), 32, 0, feld, len(werte))
        X.XFlush(self.d)

    def halte_wach(self):
        X.XResetScreenSaver(self.d)
        X.XFlush(self.d)

    def zurueck(self):
        """Alt+Links an das aktive Fenster: im Browser eine Seite zurück."""
        try:
            t = C.CDLL("libXtst.so.6")
        except OSError:
            return
        t.XTestFakeKeyEvent.argtypes = [Anzeige, C.c_uint, C.c_int, C.c_ulong]
        alt, links = X.XKeysymToKeycode(self.d, 0xFFE9), X.XKeysymToKeycode(self.d, 0xFF51)
        for taste, runter in ((alt, 1), (links, 1), (links, 0), (alt, 0)):
            t.XTestFakeKeyEvent(self.d, taste, runter, 0)
        X.XFlush(self.d)

    def erste_belegung(self):
        X.XkbLockGroup(self.d, 0x100, 0)
        X.XFlush(self.d)


def tastenkombi(rueckrufe):
    """Strg+Umschalt+Taste überall abfangen (eigene Verbindung, eigener Faden)."""
    d = X.XOpenDisplay(None)
    wurzel = X.XDefaultRootWindow(d)
    codes = {X.XKeysymToKeycode(d, taste): tun for taste, tun in rueckrufe.items()}
    for code in codes:
        for zusatz in (0, 2, 16, 18):                   # auch mit Feststelltaste und Num
            X.XGrabKey(d, code, 4 | 1 | zusatz, wurzel, 0, 1, 1)
    X.XFlush(d)

    def warte():
        e = Ereignis()
        while True:
            X.XNextEvent(d, C.byref(e))
            if e.type == 2 and e.taste.keycode in codes:
                codes[e.taste.keycode]()

    threading.Thread(target=warte, daemon=True).start()
