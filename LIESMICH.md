# Launcher für Linux Mint

Einfacher Startbildschirm mit großen Knöpfen auf Deutsch, Englisch oder Russisch. English: [README.md](README.md)

**Raus geht es nur mit Strg+Umschalt+F12.**

## Einrichten oder aktualisieren
1. Diesen Ordner auf den Schreibtisch ziehen (zum Beispiel vom USB-Stick).
2. Im Ordner Rechtsklick → „Im Terminal öffnen“, dann `bash installieren.sh`
3. Computer neu starten.

Gebraucht wird eine normale Sitzung mit X11, mit Wayland geht es nicht.

Beim Einrichten kommt die Frage, ob der Computer **ohne Passwort** starten und entsperren soll. Ohne ein ausdrückliches Ja bleibt alles, wie es ist. Mit Ja kann jeder, der an das Gerät kommt, alles darauf öffnen. Später einschalten: `bash passwort-weg.sh` (schreibt `~/passwort-bericht.txt`), wieder zurück: `bash passwort-weg.sh --zurueck`.

## Mit dem USB-Stick aktualisieren
Den neuen Ordner auf den Stick kopieren, Stick einstecken und **Strg+Umschalt+F11** drücken. Der Launcher holt sich die neue Fassung und startet neu. Einstellungen bleiben erhalten. Ist auf dem Stick etwas kaputt, bleibt die alte Fassung.

Das geht erst, wenn diese Fassung einmal mit `bash installieren.sh` eingerichtet ist. Wer an Tastatur und USB-Anschluss kommt, kann so auch eigene Programme einspielen.

## Gut zu wissen
- Beim ersten Mal gilt die Sprache des Computers, sonst Englisch. Ändern: Optionen → „Sprache / Language“. Mail-Anbieter und Tastaturen wechseln mit, solange du sie nicht selbst geändert hast.
- WhatsApp muss einmal mit dem Handy verbunden werden: Knopf öffnen, dann am Handy WhatsApp → „Verknüpfte Geräte“ → „Gerät hinzufügen“ und den QR-Code scannen.
- Mail, WhatsApp, Gemini, YouTube und Internet öffnen sich ohne Tabs und Adresszeile. Bei Firefox gibt es dafür ein eigenes Profil „launcher-linux“, die Anmeldungen werden beim ersten Mal übernommen.
- Solange etwas offen ist, steht jedes Programm im Mixer auf 100 %. Leiser und lauter geht es nur über die Lautstärke des Laptops, mit „+“ bis 150 % (verstärkt). In Firefox fehlt deshalb der Regler im YouTube-Player, und YouTube startet immer mit voller Lautstärke.
- Solange etwas offen ist, geht der Bildschirm nicht aus.

## Anpassen
`~/.config/launcher-linux/einstellungen.json` (danach den Launcher neu starten):
- `oberflaeche`: Sprache der Knöpfe, `de`, `en` oder `ru`. Fehlt der Eintrag in einer älteren Datei, bleibt es bei Russisch.
- `browser`: leer = Standard-Browser, sonst z. B. `firefox` oder `chromium`
- `sprachen`: Tastaturen, z. B. `["de", "us"]`, `sprache`: die gerade gewählte
- `ort`: Stadt fürs Wetter. Auf `null` setzen, dann fragt der Launcher neu.
- `seiten`: Adressen der Internet-Knöpfe (`post` = Mail, `wa` = WhatsApp, `ki` = Gemini, `netz` = Internet)

| Standard | Deutsch | Englisch | Russisch |
|---|---|---|---|
| Mail | GMX | Gmail | Mail.ru |
| Tastaturen | `de`, `us` | `us`, `gb` | `ru`, `de`, `us` |

## Entfernen
`bash entfernen.sh`
