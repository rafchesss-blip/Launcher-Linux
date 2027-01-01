"""Neue Fassung vom USB-Stick holen. Erst wird alles geprüft, dann erst ersetzt."""
import getpass
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
PFLICHT = ("launcher.py", "system.py", "x11.py", "start.sh")
ALT = ("youtube.py", "kurse.py", "yt-dlp")          # gab es nur in älteren Fassungen


class KeinStick(Exception):
    pass


def haenge_ein():
    """Eingesteckte Sticks, die der Schreibtisch nicht selbst geöffnet hat."""
    try:
        aus = subprocess.run(["lsblk", "-J", "-o", "PATH,RM,HOTPLUG,FSTYPE,MOUNTPOINT"], capture_output=True, text=True, timeout=10).stdout
        offen = json.loads(aus)["blockdevices"]
        while offen:
            g = offen.pop()
            offen += g.get("children", [])
            if (g["rm"] or g["hotplug"]) and g["fstype"] and not g["mountpoint"]:
                subprocess.run(["udisksctl", "mount", "--no-user-interaction", "-b", g["path"]], capture_output=True, timeout=20)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        pass


def finde(wurzeln=None):
    """Ordner mit dem Launcher auf einem Stick, höchstens zwei Ordner tief. Bei mehreren gilt der neueste."""
    if wurzeln is None:
        haenge_ein()
        wurzeln = [Path(w) / getpass.getuser() for w in ("/media", "/run/media")]
    da = []
    for w in wurzeln:
        for muster in ("*", "*/*", "*/*/*"):
            for o in w.glob(muster):
                try:
                    if all((o / d).is_file() for d in PFLICHT):
                        da.append((max(d.stat().st_mtime for d in o.glob("*.py")), o))
                except OSError:
                    pass
    if not da:
        raise KeinStick
    return max(da)[1]


def hole(quelle, ziel=HIER):
    """Kopieren, prüfen, ersetzen. Bei einem Fehler bleibt die alte Fassung unberührt."""
    if (ziel / ".git").exists():
        raise RuntimeError("Das ist der Entwicklungsordner, er wird nicht überschrieben")
    neu = Path(tempfile.mkdtemp(prefix=".neu-", dir=ziel))      # gleiches Laufwerk, damit das Ersetzen in einem Zug geht
    try:
        # Alles mitnehmen, auch Dateien, die diese Fassung noch nicht kennt
        for d in [*quelle.glob("*.py"), *quelle.glob("*.sh")]:
            if not d.name.startswith("."):
                shutil.copyfile(d, neu / d.name)
                (neu / d.name).chmod(0o755 if d.suffix != ".py" or d.name == "launcher.py" else 0o644)
        for d in neu.glob("*.sh"):
            subprocess.run(["bash", "-n", str(d)], check=True, capture_output=True, timeout=10)
        for d in neu.glob("*.py"):
            compile(d.read_bytes(), d.name, "exec")
        p = subprocess.run([sys.executable, "-B", "-c", "import launcher"], cwd=neu, capture_output=True, text=True, timeout=30)
        if p.returncode:
            raise RuntimeError("Neue Fassung startet nicht: " + p.stderr[-500:])
        os.sync()
        for d in sorted(neu.iterdir(), key=lambda d: d.name == "launcher.py"):
            if d.is_file():
                os.replace(d, ziel / d.name)
        for name in ALT:
            if not (quelle / name).exists():
                (ziel / name).unlink(missing_ok=True)
    finally:
        shutil.rmtree(neu, ignore_errors=True)
