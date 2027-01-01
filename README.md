# Launcher for Linux Mint

A simple start screen with large buttons in German, English or Russian. Deutsch: [LIESMICH.md](LIESMICH.md)

**The only way out is Ctrl+Shift+F12.**

## Install or update
1. Drag this folder onto the desktop (for example from a USB stick).
2. Right-click inside the folder → "Open in Terminal", then run `bash installieren.sh`
3. Restart the computer.

It needs a normal X11 session and does not work with Wayland.

The installer asks whether the computer should start and unlock **without a password**. Unless you clearly say yes, nothing changes. If you say yes, anyone who gets hold of the device can open everything on it. To turn it on later: `bash passwort-weg.sh` (writes `~/passwort-bericht.txt`). To undo it: `bash passwort-weg.sh --zurueck`.

## Update from a USB stick
Copy the new folder onto the stick, plug it in and press **Ctrl+Shift+F11**. The launcher fetches the new version and restarts. Settings are kept. If something on the stick is broken, the old version stays.

This works once this version has been installed with `bash installieren.sh`. Anyone with access to the keyboard and a USB port can also use it to install their own code.

## Good to know
- The first start uses the language of the computer, or English if it is not supported. To change it: Settings → "Language". Mail provider, topics and keyboards change too, unless you have edited them yourself.
- The YouTube button opens the normal YouTube site. The courses run in a separate player (mpv and yt-dlp). yt-dlp updates itself.
- Courses remember the lesson and position. In the built-in player, other videos of 10 minutes or more also continue where they stopped.
- WhatsApp has to be linked to the phone once: open the button, then on the phone WhatsApp → "Linked devices" → "Link a device" and scan the QR code.
- Mail, WhatsApp, Gemini, YouTube and Internet open without tabs or address bar. Firefox gets a separate profile called "launcher-linux" for this; existing logins are copied the first time.
- The screen stays on while something is open.

## Customise
`~/.config/launcher-linux/einstellungen.json` (restart the launcher afterwards):
- `oberflaeche`: language of the buttons, `de`, `en` or `ru`. If an older file has no such entry, it stays Russian.
- `browser`: empty = default browser, otherwise e.g. `firefox` or `chromium`
- `sprachen`: keyboards, e.g. `["us", "gb"]`; `sprache`: the one in use
- `ort`: town for the weather. Set it to `null` and the launcher asks again.
- `seiten`: addresses of the internet buttons (`post` = mail, `wa` = WhatsApp, `ki` = Gemini, `netz` = internet)
- `kurse`: the "Courses" button, up to three YouTube playlists, e.g. `[{"name": "English", "liste": "PL…", "bis": 20}]`. `bis` is optional and keeps only the first videos. `[]` = no button. Preset in Russian only.
- `youtube`: `browser` = normal YouTube site, `player` = built-in player with large buttons, no account
- `themen`: buttons above the YouTube videos in the built-in player, six at most

| Default | German | English | Russian |
|---|---|---|---|
| Mail | GMX | Gmail | Mail.ru |
| Keyboards | `de`, `us` | `us`, `gb` | `ru`, `de`, `us` |

## Remove
`bash entfernen.sh`
