"""Wetter von open-meteo.com (kostenlos, ohne Anmeldung). Gesendet werden nur Ortsname oder Koordinaten."""
import json
import urllib.parse
import urllib.request

import texte
from texte import t


def _hole(adresse, **werte):
    frage = urllib.request.Request(adresse + "?" + urllib.parse.urlencode(werte), headers={"User-Agent": "launcher-linux"})
    with urllib.request.urlopen(frage, timeout=15) as antwort:
        return json.load(antwort)


def suche(name):
    """Orte mit diesem Namen: [{name, land, breite, laenge}]"""
    treffer = _hole("https://geocoding-api.open-meteo.com/v1/search", name=name, count=4, language=texte.aktiv).get("results", [])
    return [{"name": o["name"], "land": ", ".join(x for x in (o.get("admin1"), o.get("country")) if x),
             "breite": o["latitude"], "laenge": o["longitude"]} for o in treffer]


def bild(code, tag=True):
    if code <= 1:
        return "sonne" if tag else "mond"
    if code == 2:
        return "heiter" if tag else "wolke"
    if code in (45, 48):
        return "nebel"
    if code in (71, 73, 75, 77, 85, 86):
        return "schnee"
    if code >= 95:
        return "gewitter"
    return "wolke" if code == 3 else "regen"


def worte(code):
    return {0: t("Ясно", "Klar", "Clear"),
            1: t("Почти ясно", "Fast klar", "Mostly clear"),
            2: t("Облачно с прояснениями", "Wolkig mit Aufheiterungen", "Partly cloudy"),
            3: t("Пасмурно", "Bedeckt", "Overcast"),
            45: t("Туман", "Nebel", "Fog"),
            48: t("Туман", "Nebel", "Fog"),
            51: t("Морось", "Nieselregen", "Drizzle"),
            53: t("Морось", "Nieselregen", "Drizzle"),
            55: t("Морось", "Nieselregen", "Drizzle"),
            56: t("Ледяная морось", "Gefrierender Niesel", "Freezing drizzle"),
            57: t("Ледяная морось", "Gefrierender Niesel", "Freezing drizzle"),
            61: t("Небольшой дождь", "Leichter Regen", "Light rain"),
            63: t("Дождь", "Regen", "Rain"),
            65: t("Сильный дождь", "Starker Regen", "Heavy rain"),
            66: t("Ледяной дождь", "Gefrierender Regen", "Freezing rain"),
            67: t("Ледяной дождь", "Gefrierender Regen", "Freezing rain"),
            71: t("Небольшой снег", "Leichter Schnee", "Light snow"),
            73: t("Снег", "Schnee", "Snow"),
            75: t("Сильный снег", "Starker Schnee", "Heavy snow"),
            77: t("Снег", "Schnee", "Snow"),
            80: t("Небольшой ливень", "Leichter Schauer", "Light shower"),
            81: t("Ливень", "Schauer", "Shower"),
            82: t("Сильный ливень", "Starker Schauer", "Heavy shower"),
            85: t("Снегопад", "Schneeschauer", "Snow shower"),
            86: t("Сильный снегопад", "Starker Schneeschauer", "Heavy snow shower"),
            }.get(code, t("Гроза", "Gewitter", "Thunderstorm") if code >= 95 else "")


def grad(t):
    t = round(t)
    return f"{'+' if t > 0 else '−' if t < 0 else ''}{abs(t)}°"


def lade(ort):
    """Alles für Knopf und Wetterseite, schon fertig aufbereitet."""
    d = _hole("https://api.open-meteo.com/v1/forecast", latitude=ort["breite"], longitude=ort["laenge"], timezone="auto",
              forecast_days=6, wind_speed_unit="ms",
              current="temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m,is_day",
              hourly="temperature_2m,weather_code,precipitation_probability,is_day",
              daily="weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max")
    j, h, tage = d["current"], d["hourly"], d["daily"]
    ab = next(i for i, z in enumerate(h["time"]) if z > j["time"])
    return {
        "grad": grad(j["temperature_2m"]), "gefuehlt": grad(j["apparent_temperature"]), "wind": round(j["wind_speed_10m"]),
        "feucht": j["relative_humidity_2m"], "bild": bild(j["weather_code"], j["is_day"]), "code": j["weather_code"],
        "regen": tage["precipitation_probability_max"][0] or 0,
        "stunden": [{"uhr": f"{int(h['time'][i][11:13])}:00", "grad": grad(h["temperature_2m"][i]),
                     "bild": bild(h["weather_code"][i], h["is_day"][i]), "regen": h["precipitation_probability"][i] or 0}
                    for i in range(ab, min(ab + 24, len(h["time"])), 3)],
        "tage": [{"tag": tage["time"][i], "max": grad(tage["temperature_2m_max"][i]), "min": grad(tage["temperature_2m_min"][i]),
                  "bild": bild(tage["weather_code"][i]), "regen": tage["precipitation_probability_max"][i] or 0}
                 for i in range(len(tage["time"]))],
    }
