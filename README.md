<p align="center"><img src="media/icon.png" alt="" width="96"></p>

<h1 align="center">Nowbar</h1>

<h3 align="center">A now-playing card for OBS that looks like you made it.</h3>

<p align="center">
  Play music in Spotify, YouTube, Liner or any player. Nowbar shows the song, the cover and the time<br>
  on your stream, with the look you pick. One small .exe, no account, free and open source.
</p>

<p align="center">
  <a href="../../releases/latest"><img src="media/download.png" alt="Download Nowbar" width="320"></a>
</p>

<p align="center"><a href="../../releases/latest">All downloads</a> · <a href="#-get-it-into-obs">Get it into OBS</a> · <a href="#-for-developers">For developers</a> · <a href="LICENSE">MIT license</a></p>

<br>

<p align="center"><img src="media/highlights.png" alt="Works with any player, 11 layouts and 21 fonts, magic colors from the cover, bars that move with the song, smooth in and out, one link per OBS scene, three languages, portable, free and open source." width="100%"></p>

<p align="center"><img src="media/skins.gif" alt="11 looks, one click" width="100%"></p>
<p align="center"><img src="media/colors.gif" alt="Colors from the cover" width="100%"></p>
<p align="center"><img src="media/anim.gif" alt="Slides in, slides out" width="100%"></p>
<p align="center"><img src="media/panel.gif" alt="Set up in seconds" width="100%"></p>

<p align="center"><sub>Recorded from the real widget and panel. Songs and covers are made up for the demo.</sub></p>

## ✦ Get it into OBS

1. Download `Nowbar-1.2.0.exe` from [Releases](../../releases/latest) and open it. No install, it just runs.
2. Pick a layout and a cover style in the panel. The preview updates as you click.
3. Click **Copy link**.
4. In OBS: **Sources → + → Browser**, paste the link in **URL** and set it to **800 × 600**. If you raise **Size** in the panel, make the source bigger too.

Play a song and it shows up. Pause it and it hides, if you want it to (the **Visibility** tab).

**Need:** Windows 10 or 11 (64-bit) and OBS. The fonts load from Google Fonts, so the PC needs internet for those.

**Windows warning?** The .exe isn't signed yet, so SmartScreen may say "Windows protected your PC". Click **More info → Run anyway**.

## ✦ Good to know

- **Where the music comes from:** whatever Windows lists as "now playing", the same thing you see on the volume popup. Pick one app or let it follow any of them.
- **Liner:** if Liner doesn't show up in Windows' list, Nowbar reads Liner's own files to keep up. It only reads them, it never changes them.
- **Profiles:** each profile has its own look and its own link, so a "Just chatting" scene and a "Gaming" scene can have different cards.
- **Tray:** the ↓ button sends it to the tray, where it keeps OBS showing the music. The X asks before quitting. It can also start with Windows.
- **Updates:** it checks GitHub every few hours, installs the new version by itself and comes back in a few seconds. Prefer to be asked first? Turn off **Update by itself** in the **Advanced** tab. You can also check from the tray icon. (It was called 7-Widget up to 1.1.0. 1.0.0 doesn't update itself, so grab this one once.)
- **Stays on your PC:** the widget is served from `127.0.0.1`, which only your own PC can open. No account, no sign-in.

## ✦ For developers

Python 3.11+ on Windows.

```bash
cd src
pip install -r requirements.txt
python app.py
```

- `app.py` is the window and tray. `server.py` reads the media session and serves the panel, the widget and a small JSON API on `127.0.0.1`.
- `widget.html` is the OBS page. `settings.html` is the panel.
- `liner_idb.py` and `liner_state.py` read Liner's state, read-only.
- `updater.py` checks `version.json` (key `widget`) in [nekokokutan/ae-plugins](https://github.com/nekokokutan/ae-plugins) and swaps the .exe after a SHA-256 check.
- `build.bat` builds the .exe with PyInstaller (one file, windowed) into `dist\`.

Issues and pull requests are welcome.

## ✦ Our other apps

<p align="center">
<a href="https://github.com/nekokokutan/rittomi"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/rittomi-dark.png"><img src="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/rittomi-light.png" width="96" alt="Rittomi"></picture></a>
<a href="https://github.com/nekokokutan/rittomi"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/rittomi-studio-dark.png"><img src="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/rittomi-studio-light.png" width="96" alt="Rittomi Studio"></picture></a>
<a href="https://github.com/nekokokutan/ae-plugins"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/ae-plugins-dark.png"><img src="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/ae-plugins-light.png" width="96" alt="AE plug-ins"></picture></a>
<a href="https://github.com/nekokokutan/nexus"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/nexus-dark.png"><img src="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/nexus-light.png" width="96" alt="Nexus"></picture></a>
<a href="https://github.com/nekokokutan/flare"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/vigia-dark.png"><img src="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/vigia-light.png" width="96" alt="Flare"></picture></a>
<a href="https://github.com/nekokokutan/7zone-bot"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/7zone-bot-dark.png"><img src="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/7zone-bot-light.png" width="96" alt="Flow"></picture></a>
</p>

<br>

<p align="center"><sub>Made by <a href="https://github.com/nekokokutan">Neko_Kokutan</a> · part of <a href="https://7zone.com.br">7ZONE</a> · MIT license</sub></p>
