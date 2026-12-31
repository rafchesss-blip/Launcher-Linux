"""YouTube ohne Browser: Suche über yt-dlp, Abspielen mit mpv in einem eigenen Fenster."""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import texte

YTDLP = Path(__file__).resolve().parent / "yt-dlp"


def bereit():
    if YTDLP.exists() and not os.access(YTDLP, os.X_OK):
        YTDLP.chmod(0o755)
    return bool(shutil.which("mpv")) and YTDLP.exists()


def dauer(s):
    s = int(s or 0)
    return f"{s // 3600}:{s // 60 % 60:02}:{s % 60:02}" if s >= 3600 else f"{s // 60}:{s % 60:02}"


def suche(worte, seite=0, je=6):
    """Eine Seite Treffer: [{id, titel, kanal, dauer}]"""
    ab = seite * je
    aus = subprocess.run([sys.executable, str(YTDLP), "--flat-playlist", "-j", "--no-warnings", "--extractor-args", f"youtube:lang={texte.aktiv}",
                          "-I", f"{ab + 1}:{ab + je}", f"ytsearch{ab + je}:{worte}"], capture_output=True, text=True, timeout=45)
    liste = []
    for zeile in aus.stdout.splitlines():
        v = json.loads(zeile)
        if v.get("ie_key") == "Youtube" and v.get("id"):
            live = v.get("live_status") == "is_live"
            liste.append({"id": v["id"], "titel": v.get("title") or "", "kanal": v.get("channel") or v.get("uploader") or "",
                          "dauer": "live" if live else dauer(v["duration"]) if v.get("duration") else ""})
    if not liste and aus.returncode:
        raise RuntimeError(aus.stderr.strip()[-300:])
    return liste


def kurs(liste, bis=None):
    """Alle Lektionen einer Playlist: [{id, titel, dauer}]"""
    aus = subprocess.run([sys.executable, str(YTDLP), "--flat-playlist", "-J", "--no-warnings", "--extractor-args", f"youtube:lang={texte.aktiv}",
                          "-I", f"1:{bis or 300}", f"https://www.youtube.com/playlist?list={liste}"], capture_output=True, text=True, timeout=60)
    if aus.returncode:
        raise RuntimeError(aus.stderr.strip()[-300:])
    # Gelöschte und private Videos haben keine Dauer
    da = [{"id": v["id"], "titel": v.get("title") or "", "dauer": dauer(v["duration"])}
          for v in json.loads(aus.stdout).get("entries") or [] if v and v.get("id") and v.get("duration")]
    if not da:
        raise RuntimeError("Kurs ist leer")
    return da


def vorschau(kennung):
    with urllib.request.urlopen(f"https://i.ytimg.com/vi/{kennung}/hqdefault.jpg", timeout=15) as a:
        return a.read()


def erneuere():
    """YouTube ändert sich oft. yt-dlp holt sich seine neue Fassung selbst und prüft sie."""
    subprocess.run([sys.executable, str(YTDLP), "-U"], capture_output=True, timeout=180)


class Spieler:
    """mpv im Fenster xid, gesteuert über einen lokalen Anschluss."""

    def __init__(self, xid, kennung, ab=0, tempo=1):
        self.zeit, self.lang, self.lief = ab, 0, False
        self.ordner = tempfile.mkdtemp(prefix="launcher-mpv-")
        self.weg = os.path.join(self.ordner, "mpv")
        self.log = open(os.path.join(self.ordner, "log"), "w+")
        self.s, self.rest, self.nr, self.start = None, b"", 0, time.monotonic()
        self.p = subprocess.Popen(
            ["mpv", "--no-config", f"--wid={xid}", f"--input-ipc-server={self.weg}", "--no-input-default-bindings", "--input-vo-keyboard=no",
             "--no-input-cursor", "--no-osc", "--osd-level=0", "--cursor-autohide=no", "--hwdec=auto-safe", "--force-window=immediate",
             "--volume=100", f"--start={int(ab)}", f"--speed={tempo}", "--ytdl=yes", f"--script-opts=ytdl_hook-ytdl_path={YTDLP}",
             "--ytdl-format=bv*[height<=720][vcodec^=avc1]+ba/b[height<=720]/bv*[height<=720]+ba/b",
             f"https://www.youtube.com/watch?v={kennung}"], stdin=subprocess.DEVNULL, stdout=self.log, stderr=self.log)

    def ruf(self, *befehl):
        """Befehl an mpv. Antwortet es nicht sofort, kommt None."""
        try:
            if not self.s:
                self.s = socket.socket(socket.AF_UNIX)
                self.s.settimeout(.3)
                self.s.connect(self.weg)
            self.nr += 1
            self.s.sendall(json.dumps({"command": befehl, "request_id": self.nr}).encode() + b"\n")
            while True:
                while b"\n" not in self.rest:
                    stueck = self.s.recv(65536)
                    if not stueck:
                        raise OSError("mpv ist zu")
                    self.rest += stueck
                zeile, self.rest = self.rest.split(b"\n", 1)
                a = json.loads(zeile)
                if a.get("request_id") == self.nr and "error" in a:
                    return a.get("data")
        except (OSError, ValueError):
            if self.s:
                self.s.close()
            self.s, self.rest = None, b""
            return None

    def stand(self):
        """(Sekunde, Länge, Pause) oder None, solange noch geladen wird."""
        zeit = self.ruf("get_property", "time-pos")
        return None if zeit is None else (zeit, self.ruf("get_property", "duration") or 0, bool(self.ruf("get_property", "pause")))

    def ende(self):
        """None = läuft, True = normal zu Ende, False = ging nicht."""
        code = self.p.poll()
        return None if code is None else code == 0

    def schluss(self):
        if self.p.poll() is None:
            self.p.terminate()
            try:
                self.p.wait(2)
            except subprocess.TimeoutExpired:
                self.p.kill()
        if self.s:
            self.s.close()
        self.log.seek(0)
        self.letztes = self.log.read()[-1500:]
        self.log.close()
        shutil.rmtree(self.ordner, ignore_errors=True)
