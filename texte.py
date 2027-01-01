"""Sprache der Oberfläche: Russisch, Deutsch, Englisch."""
from gi.repository import GLib

OBERFLAECHEN = {"de": "Deutsch", "en": "English", "ru": "Русский"}
aktiv = "ru"


def system():
    """Sprache dieses Computers, sonst Englisch."""
    s = GLib.get_language_names()[0][:2]
    return s if s in OBERFLAECHEN else "en" if "en" in OBERFLAECHEN else next(iter(OBERFLAECHEN))


def nimm(sprache):
    global aktiv
    aktiv = sprache


def t(ru, de, en):
    return {"ru": ru, "de": de, "en": en}[aktiv]


def tag(nr):
    return t("понедельник вторник среда четверг пятница суббота воскресенье",
             "Montag Dienstag Mittwoch Donnerstag Freitag Samstag Sonntag",
             "Monday Tuesday Wednesday Thursday Friday Saturday Sunday").split()[nr]


def datum(tag_im_monat, monat):
    m = t("января февраля марта апреля мая июня июля августа сентября октября ноября декабря",
          "Januar Februar März April Mai Juni Juli August September Oktober November Dezember",
          "January February March April May June July August September October November December").split()[monat - 1]
    return f"{tag_im_monat}{t('', '.', '')} {m}"


def tastatur(kuerzel):
    """(Name, Kurzname) einer Tastatur."""
    return {"ru": t(("Русский", "РУС"), ("Russisch", "RUS"), ("Russian", "RUS")),
            "de": t(("Немецкий", "НЕМ"), ("Deutsch", "DEU"), ("German", "GER")),
            "us": t(("Английский", "АНГ"), ("Englisch", "ENG"), ("English (US)", "US")),
            "gb": t(("Английский (GB)", "GB"), ("Englisch (GB)", "GB"), ("English (UK)", "UK")),
            "ua": t(("Украинский", "УКР"), ("Ukrainisch", "UKR"), ("Ukrainian", "UKR")),
            }.get(kuerzel, (kuerzel, kuerzel.upper()))
