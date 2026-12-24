<p align="center"><img src="media/icon.png" alt="" width="96"></p>

<h1 align="center">Nowbar</h1>

<h3 align="center">A now-playing card for OBS that looks like you made it.</h3>

<p align="center">
  Play music in Spotify, YouTube or any player Windows can see. Nowbar shows the song, the cover and the time<br>
  on your stream, with the look you pick. One Windows .exe, free, no account needed, and anyone can read the source code.
</p>

<p align="center">
  <a href="../../releases/latest"><img src="media/download.png" alt="Download Nowbar" width="320"></a>
</p>

<p align="center"><b>✦ New in 1.12:</b> 20 more layouts, now 40 in all: turntable, radio, jukebox, a photo that develops, anime, graffiti and more. Plus 11 photo papers and smoother song changes.</p>

<p align="center"><sub>Windows may show a blue "protected your PC" screen, because the installer has no paid signature yet.<br>Click <b>More info → Run anyway</b>, or <a href="#-is-it-safe">check the file first</a>.</sub></p>

<p align="center"><a href="../../releases/latest">All downloads</a> · <a href="#-get-it-into-obs">Get it into OBS</a> · <a href="#-is-it-safe">Is it safe?</a> · <a href="#-for-developers">For developers</a> · <a href="LICENSE">License</a></p>

<br>

<p align="center"><img src="media/skins-1120.gif" alt="40 looks, one click: turntable, radio, jukebox, anime, car stereo, graffiti and more" width="100%"></p>
<p align="center"><img src="media/papers-1120.gif" alt="A photo that develops: a new song prints a new photo, on one of 11 papers" width="100%"></p>
<p align="center"><img src="media/lyrics-193.gif" alt="8 new looks, and the lyrics in time: Lyrics, Record, Cassette, Neon, Island, Photo, Ticket and Pixel" width="100%"></p>
<p align="center"><img src="media/brand-1100.gif" alt="Your logo or @ on the card, and a marked song that shows as Hidden song, without its name or cover" width="100%"></p>
<p align="center"><img src="media/editor-1110.gif" alt="Move the pieces: drag the cover, the text or the bar, and pull the end of the bar to make it shorter" width="100%"></p>
<p align="center"><img src="media/vertical-1120.gif" alt="Vertical: a tall layout for the side of the screen or a phone live" width="100%"></p>
<p align="center"><img src="media/beat-1110.gif" alt="Pulse with the beat: the cover and the light behind the card move with the bass" width="100%"></p>
<p align="center"><img src="media/colors-193.gif" alt="Colors from the cover" width="100%"></p>

<p align="center"><img src="media/anim-193.gif" alt="Slides in, slides out" width="100%"></p>

<p align="center"><sub>Recorded from the real widget and panel. Songs are made up for the demo. On your stream the background is see-through, so only the card shows up.</sub></p>

## ✦ Get it into OBS

1. Download the `Nowbar-….exe` file from [Releases](../../releases/latest) and open it. Pick your language, then **Install** or **Use without installing**. Installing doesn't need an administrator. (The "Source code" files there are for developers, skip them.)
2. Pick a layout and a cover style in the panel. The preview updates as you click. Not sure what an option does? Rest the mouse on it.
3. Click **Copy link for OBS**. The panel shows the next steps.
4. In OBS: **Sources → + → Browser**, paste the link in **URL** and set it to **800 × 600**. If you raise **Size** in the panel, make the source bigger too.

That's it. Keep Nowbar open while you stream, it can sit in the tray. Play a song and the card shows up. Pause it and it hides, if you want it to (**In OBS**, in the sidebar).

**Need:** Windows 10 or 11 (64-bit) and OBS. The fonts load from Google Fonts, so the PC needs internet for those.

## ✦ Good to know

- **Where the music comes from:** whatever Windows lists as "now playing", the same thing you see on the volume popup. Pick one app or let it follow any of them.
- **Lyrics:** turn them on in **Text**, or pick the **Lyrics** layout. They come from Liner (a music app), which keeps them on your PC, so they show up only when Liner is playing and has timed lyrics for the song. Other players don't share theirs. If they come early or late, adjust the timing right there.
- **Songs you'd rather not show:** mark a song and pick what happens. Nowbar can warn you on your PC when it starts, hide its name and cover on the card, or both. You can also hide everything that comes from one app. The card then says "Hidden song". The music itself keeps playing, so your live still hears it.
- **Your logo or @:** add it once and it shows on the card, in all 40 layouts.
- **After the live:** a summary of the songs that played and for how long. It works with OBS and never leaves your PC.
- **7ZONE account (optional):** sign in with a code sent to your email, no password, and your profiles come back on any PC. One sign-in is enough for all our apps that have the account. Your settings are locked on your PC before they're uploaded, and not even we can read them. Save your recovery code: without it, or another signed-in PC, the copy can't be recovered, not even by us. What's on your PC stays there.
- **Light on your PC:** when nothing is showing the card and the panel is closed, Nowbar rests, then wakes up right away with the right song. In our test, sitting in the tray with music playing, memory went from 550 MB to 148 MB and the processor stayed almost idle. If OBS was open before Nowbar, click **Refresh** on the source once.
- **Send feedback:** idea, problem or praise? There's a button in **Settings**. You see what goes along before sending: the app, the version and the language. Your name and email don't go. Messages are public, in the suggestions channel on our Discord.
- **More from us:** our other apps are in **Settings**. Rest the mouse on an icon to see what it does.

<details>
<summary><b>More: Liner, profiles, tray and updates</b></summary>
<br>

- **Liner** (a music app): if it doesn't show up in Windows' list, Nowbar reads Liner's own files to keep up. It only reads them, it never changes them.
- **Profiles:** each profile has its own look and its own link, so a "Just chatting" scene and a "Gaming" scene can have different cards.
- **Tray:** the X closes just the window. Nowbar stays in the tray and OBS keeps showing the music. To quit for good, use the tray icon or **Settings**. It asks once, then closes. It can also start with Windows.
- **Updates:** it checks GitHub every few hours. New versions install on their own and never interrupt a live or a recording. Prefer to choose? Turn off **Update without asking** in **Settings**, and a window shows what changed, with **Update now**, **Later** or **Skip this version**. The button fills up while it downloads, you keep using Nowbar, and it reopens on its own. You can also check from the tray icon. What changed in each version is in the [changelog](CHANGELOG.md).
- **Repair, clean install or uninstall:** in **Settings**, or in Windows' **Installed apps**. Uninstalling keeps your profiles, unless you choose to delete them too. Before deleting anything, it shows what goes and what stays. Opened an old installer? It offers the newest one.
- **Coming from 7-Widget?** That was the old name. Version 1.0.0 doesn't update itself, so download Nowbar once by hand.

</details>

## ✦ Is it safe?

- **Who makes it:** [Neko_Kokutan](https://github.com/nekokokutan), part of [7ZONE](https://7zone.com.br). Anyone can read [the code](src).
- **What it reads:** the song Windows says is playing, and how loud the sound is, to move the bars. With Pulse with the beat on, it also listens to the sound to find the beat. It doesn't record sound. With Liner open, it also reads Liner's own files, lyrics included, and never changes them.
- **What it connects to:** GitHub for updates, Google Fonts for the letters, and, for some Liner songs, the site that hosts the cover picture. If you sign in to the optional 7ZONE account or send feedback, also our server.
- **What stays on your PC:** your profiles and settings, in `%APPDATA%\NowPlayingWidget` (the folder kept an old name). It works without an account. If you choose to sign in, a locked copy of them goes to our server. The card's link is on `127.0.0.1`, which only your own PC can open.
- **Updates:** the version list sits in our [ae-plugins](https://github.com/nekokokutan/ae-plugins) repo, shared by our apps. A new .exe only gets installed if its SHA-256 matches that list and the entry carries our signature.
- **Your data:** what each app keeps, what goes online and how to delete it, in plain words, is in [Privacy](PRIVACY.md#nowbar).

> [!CAUTION]
> **Windows may say this app could be a virus. It isn't.** The .exe just doesn't have a paid Windows signature yet, so SmartScreen shows a blue "Windows protected your PC" screen.
>
> To open it, click **More info → Run anyway**. Want to check your file first? Its SHA-256 is next to the download on the [release page](../../releases/latest). In PowerShell, run `Get-FileHash` on the file and compare. And all the code is right here.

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
- `updater.py` checks `version.json` (key `widget`) in [nekokokutan/ae-plugins](https://github.com/nekokokutan/ae-plugins) and swaps the .exe after checking the signature (`ed25519.py`) and the SHA-256.
- `conta_nowbar.py`, `conta.py`, `ajustes.py` and `janela.py` are the optional account: encryption, settings copy and sign-in window.
- `installer.py` and the `setup` folder are the install, repair and uninstall screens, inside the same .exe.
- `build.bat` builds the .exe with PyInstaller (one file, windowed) into `dist\`.

## ✦ The code

The code is here so you can check that it's safe, since the app has a login, and suggest improvements. **You can't copy it into other projects, share it or sell it.** The rules are in the [license](LICENSE). Got an idea for the code? Tell us on the [7ZONE Discord](https://dc.7zone.com.br).

This is an indie project, made by one person. The app is free and there's nothing to buy inside it. So please don't copy it or resell it. If you like it, support who makes it: share the official page, send an idea, or just say hi on Discord.

The parts made by others keep their own licenses, listed in the [third-party notices](THIRD_PARTY_NOTICES.md).

<details>
<summary><b>🇧🇷 Em português</b></summary>
<br>

A **Nowbar** mostra no OBS a música que está tocando, com capa, tempo e 40 visuais. Dá para pôr sua logo ou seu @ no cartão, esconder o nome e a capa de uma música, e ver depois da live o que tocou. Funciona com Spotify, YouTube ou qualquer player que o Windows enxergue. É grátis, com o código visível para conferir, em português, para Windows 10 e 11.

O código está aqui para você conferir se é seguro, já que o app tem login, e para sugerir melhorias no [Discord da 7ZONE](https://dc.7zone.com.br). **Não é permitido copiar para outros projetos, compartilhar nem vender.**

Este é um projeto independente, feito por uma pessoa só. O app é grátis e não tem nada à venda dentro dele. Então, por favor, não copie nem revenda. Se você gosta, apoie quem faz: mande o link da página oficial, dê uma ideia ou só apareça no Discord para dar um oi.

**[Baixar](../../releases/latest)**

</details>

## ✦ Come say hi

Found a bug? Got an idea for Nowbar? Need a hand? Use **Send feedback** in **Settings**, or tell us on the **[7ZONE Discord](https://dc.7zone.com.br)**. English and Portuguese are both fine.

## ✦ Our other apps

<p align="center">
<a href="https://github.com/nekokokutan/rittomi"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/rittomi-dark.png"><img src="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/rittomi-light.png" width="96" alt="Rittomi"></picture></a>
<a href="https://github.com/nekokokutan/rittomi"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/rittomi-studio-dark.png"><img src="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/rittomi-studio-light.png" width="96" alt="Rittomi Studio"></picture></a>
<a href="https://github.com/nekokokutan/ae-plugins"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/ae-plugins-dark.png"><img src="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/ae-plugins-light.png" width="96" alt="AE plug-ins"></picture></a>
<a href="https://github.com/nekokokutan/nexus"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/nexus-dark.png"><img src="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/nexus-light.png" width="96" alt="Nexus"></picture></a>
<a href="https://github.com/nekokokutan/flare"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/vigia-dark.png"><img src="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/vigia-light.png" width="96" alt="Flare"></picture></a>
<a href="https://github.com/nekokokutan/whisk"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/whisk-dark.png"><img src="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/whisk-light.png" width="96" alt="Whisk"></picture></a>
<a href="https://github.com/nekokokutan/tikko"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/tikko-dark.png"><img src="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/tikko-light.png" width="96" alt="Tikko"></picture></a>
<a href="https://github.com/nekokokutan/flow"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/7zone-bot-dark.png"><img src="https://raw.githubusercontent.com/nekokokutan/nekokokutan/main/media/apps/7zone-bot-light.png" width="96" alt="Flow"></picture></a>
</p>

<br>

<p align="center"><sub>Made by <a href="https://github.com/nekokokutan">Neko_Kokutan</a> · part of <a href="https://7zone.com.br">7ZONE</a> · <a href="LICENSE">License</a></sub></p>
