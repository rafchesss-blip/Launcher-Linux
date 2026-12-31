"""Lernstand der Kurse und gemerkte Stellen in langen Videos. Alles liegt in den Einstellungen."""
RAND = 30                  # so nah am Anfang oder Ende wird keine Stelle gemerkt


def stand(werte, kurs):
    return werte["lernstand"].setdefault(kurs, {"video": "", "fertig": [], "nr": 0, "anzahl": 0})


def naechste(liste, st):
    """Nummer der Lektion, mit der es weitergeht: die angefangene, sonst die nächste offene."""
    fertig = set(st["fertig"])
    da = next((i for i, v in enumerate(liste) if v["id"] == st["video"]), -1)
    if da >= 0 and st["video"] not in fertig:
        return da
    reihe = [*range(da + 1, len(liste)), *range(da + 1)]
    return next((i for i in reihe if liste[i]["id"] not in fertig), 0)


def merke(werte, video, zeit, lang, kurs=None):
    """Stelle merken. Bis zum Schluss gesehen: Stelle vergessen, Lektion abhaken."""
    if not lang:
        return                                          # lief nie richtig an, oder Live-Sendung
    werte["stellen"].pop(video, None)
    if zeit > lang - min(RAND, lang / 10):
        if kurs and video not in stand(werte, kurs)["fertig"]:
            stand(werte, kurs)["fertig"].append(video)
    elif zeit > RAND and (kurs or lang >= 600):
        werte["stellen"][video] = int(zeit)
        for k in list(werte["stellen"])[:-60]:
            del werte["stellen"][k]


def stelle(werte, video):
    return max(0, werte["stellen"].get(video, 0) - 5)   # ein paar Sekunden zum Reinkommen
