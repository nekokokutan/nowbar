# Privacy

**[English](#english) · [Português](#português)**

## English

*Updated December 24, 2026. One page for all our apps. Rittomi, Flare, Nowbar, Whisk and Tikko send us nothing, unless you sign in to the optional 7ZONE account or click Send feedback. The After Effects plug-ins, Nexus and Flow do use our servers, and each one is explained below.*

### True for every app here

- **We don't sell your data** and there are no ads in our apps.
- **Send feedback button, in the apps that have it:** it only sends when you click **Send**. Your text, the kind (idea, problem or praise), the app, its version and the language pass through our server and show up for everyone in the suggestions channel on our Discord. Your name and email don't go. To limit spam, our server keeps a scrambled mark of your IP address, or of your account if you're signed in, and of the text for 1 day. When too many messages arrive, yours can wait on our server for up to 7 days until our team checks it, without your name or email. To have a message removed, write to us.
- **Updates:** the Windows apps ask GitHub if there's a new version, and download it from there. GitHub sees your IP address, like any site you open. Turning automatic updates off stops the install, not that check.
- **Your data in the apps stays when you uninstall,** unless you tick the box to delete it. To remove everything by hand, delete the folders listed below.
- **Other sites have their own rules.** When an app opens or talks to GitHub, Google, Discord, Twitch and so on, their policies apply there.

### 7ZONE account (optional)

Every app here works without it. If you never sign in, nothing in this part is sent. It's in Flare since version 2.17, in Nowbar since version 1.7, in Whisk and Tikko since version 1.1, in Nexus since version 2.7 and in Rittomi and Rittomi Studio since version 0.1.1. It is separate from Flow, from the Discord sign-in inside Nexus and from your plug-in license.

- **What it's for:** a copy of your settings, so they come back on a new PC. You sign in with a code sent to your email, with no password. One sign-in works for every app on that PC.
- **What we can't read:** your settings, your programs, icons and times from Tikko, your Whisk history, your name and the picture you picked. They're encrypted on your PC before they're sent, and the key never reaches us.
- **What we can read:** your email, language, when you created and last used the account, each signed-in PC (its name, Windows version, app and dates), and the IP address of each sign-in. We also see the size and date of each copy, and which app it's from. Tikko's times go as one copy per month.
- **What goes in the copy:**
  - **Flare:** the networks, pages and alerts you chose, your options and your Discord webhooks. Never the logins of the networks, cookies or the alert history.
  - **Nowbar:** your profiles and options, the songs you marked, and your own cover image and logo if they're up to 120 KB together.
  - **Whisk:** the language, automatic cleaning and its limit, closing programs together and that list (name and folder of each program), game mode (on or off), the warning when a program stops responding (on or off), the "Never touch" list (name and folder of each program), and automatic updates. Since version 1.4, also the notices for each temperature, and the usage history with the summary: use and temperatures by hour, how much each program freed, with its name and icon, and the PC's name. Program folders in the history stay on your PC. The PC is recognized by a scrambled code made from the motherboard number; the number itself is not sent. Turn the history off in **PC health** and it stops going.
  - **Tikko:** your options, your daily goals, and the programs it counts: name, folder, color, category, a small icon and the time in each one per day, in use and idle. It includes the programs Tikko finds by itself since version 1.3, unless you turn off "Keep all of them in the 7ZONE account" in Settings, which also deletes what already went. The names of programs you stopped counting go too. The timeline (at what time you used each program) and the times your PC was on never leave your PC. The times of all your PCs are added up. Times from before you signed in go too.
  - **Rittomi and Rittomi Studio:** one copy for both, with the language, preferences, shortcuts, effect presets, recent colors, export format, your choices for the scene, effects, reactions and items that fall on screen, and the names of your Twitch and YouTube channels. Never characters, sounds, accessories, voice and expression calibration, which webcam and mic you use, or the Twitch and YouTube logins.
  - **Nexus:** the panel's layout, your favorites, presets, palettes and options. Never logins, webhooks, notes, game saves or the browser history.
- **Recovery code:** it opens your copy on a new PC. We show it once and never have it. If you lose it, a PC that is still signed in can make a new one. With no code and no signed-in PC, nobody can open the copy, not even us, and you start over. What's on your PC stays there.
- **Emails we send:** the sign-in code, a warning about each new sign-in (with the PC, the IP address and the approximate place) and two warnings before an unused account is deleted. They go out through Zoho Mail. The place comes from Cloudflare, which sits in front of our server.
- **How long:** each PC asks for a new code every 90 days. An account with no use for 90 days is deleted. If it has times from Tikko or Whisk history, it's deleted after 12 months with no use. The IP address of each sign-in stays for 180 days, even if you delete the account. A scrambled mark of each ended sign-in, with no email or name, stays for 1 year.
- **Where:** our server is in Brazil, at Oracle Cloud. Once a day, an encrypted safety copy also goes to Backblaze, a storage service that can't open it. On your PC, the sign-in is in `%LOCALAPPDATA%\7ZONE\conta`, encrypted by Windows for your user. It stays when you uninstall an app, because the others use it. Sign out to remove it.
- **Delete it:** click your email at the bottom left of the app (in Nexus, **Settings › Account › My account**), then **Delete account**. Your email, PCs, name and all copies go away from the server right then. Our safety copies keep them for up to 14 more days.

### Rittomi and Rittomi Studio

- **With the 7ZONE account:** a locked copy of your settings goes to our server, as explained above.
- **On your PC:** your characters, settings and voice and expression calibration (saved as numbers, never as audio or photos). Folders: `%APPDATA%\7live` and `%APPDATA%\7live-cliente`. One of the files is a copy of the last character you opened, with its name and folder.
- **Clean install or uninstall:** you can erase settings, the Twitch and YouTube login, the OBS link and temporary files. Your work always stays: characters, Auto-Save, recovery files, sounds, accessories and that last-character copy. Delete the folders by hand if you want them gone. With both apps installed, the settings they share stay too.
- **Webcam and mic:** processed on your PC. We don't upload or record them. Since version 0.0.9, Rittomi only turns the webcam on when you click to use it. If you already used it before, that stays as it was.
- **Google:** since version 0.1.0, face tracking doesn't contact Google at all: the face model comes with the app. Version 0.0.9 still downloads that model from Google each time you open the app, so Google sees your IP address. Versions 0.0.8 and older can also send usage numbers while the webcam is on, such as frame counts and your system. Update to stop both.
- **Chat:** Twitch and YouTube chat connect to those sites. Logging in there is optional and happens on their own page.

### Flare

- **On your PC:** your alerts, Discord webhooks, alert history (with parts of messages) and the logins of the networks you connect. Folder: `%APPDATA%\VGen Notifier`. Since version 2.16, webhooks are encrypted. Since version 2.19, login cookies are encrypted too, by Windows for your user. Telegram is the exception: it keeps its login in the page's own storage, which is **not** encrypted. Someone using your Windows account could still reach your logins. In versions before 2.19, login cookies are not encrypted. Updated from 2.15? The safety copy from that update still has your old webhooks readable, until two newer copies replace it.
- **What goes out:** Flare opens the networks you added, with your own login, to read what's new. If you use Discord, each alert goes to the webhook you chose, including parts of private messages if you turned those alerts on. Since version 2.20, it can also watch a page you paste: it opens that page to compare the price or the text, and keeps the last reading on your PC.
- **Alerts in your stream (since 2.20):** off until you turn it on. OBS gets them from Flare on your own PC, with a private link, and nothing goes online that way. Your viewers see the alerts you picked. Private messages are never included.
- **What goes to us:** with the 7ZONE account, a locked copy of your settings goes to our server, and with Send feedback, your message goes too, both as explained above.
- **Delete it all:** uninstall and tick **Also delete my settings and login**. Since version 2.16 that includes the safety copies. The 7ZONE account is deleted separately, inside the app.

### Nowbar

- **On your PC:** your profiles, settings, the songs you marked and an error log. If you use OBS, also a summary of your last 10 lives and recordings: when each one was, the songs that played and for how long. That summary never leaves your PC. Folder: `%APPDATA%\NowPlayingWidget`. It reads the song that's playing and how loud the sound is. If you turn on Pulse with the beat, it also listens to the sound to find the beat. It doesn't record sound. With Liner open, it also reads Liner's files on your PC, lyrics included. The lyrics aren't sent anywhere.
- **What goes out:** it loads letters from Google Fonts and, for some songs in the Liner app, the cover from the site that hosts it. With the 7ZONE account, a locked copy of your settings goes to our server, and with Send feedback, your message goes too, both as explained above.

### Whisk

- **On your PC:** your settings, your lists of programs to close together and to never touch, your last cleanup and a summary of what was freed: the name and folder of each program, how much and when, plus a graph of memory use in the last 24 hours. After about 13 months, the days are joined into totals per month. Since version 1.4, it also keeps a usage history by hour, for up to 1 year: average and peak use of the processor, video card and memory, and the highest temperatures. You can turn the history off or delete it in **PC health**. With game mode on, it also keeps the file name of the last game it freed memory for. Folder: `%APPDATA%\Whisk`.
- **File search:** it only runs when you click. It reads names, sizes and dates in your folders, compares files of the same size to find copies, and looks at the Windows list of programs to find leftovers. None of it leaves your PC or is kept.
- **Disk health and temperatures:** read from your PC's own parts. Whisk keeps which disk it already warned you about, under a scrambled code. The optional temperature reader, since version 1.5, is a small Windows service that only reads the processor and memory temperature. It sends nothing. You turn it on and remove it in **PC health**.
- **What goes out:** the update check and, if you turn on the temperature reader, the download of the PawnIO driver from its official page on GitHub. With the 7ZONE account, a locked copy of your settings and, since version 1.4, of your usage history goes to our server, and with Send feedback, your message goes too, both as explained above.

### Tikko

- **On your PC:** the name, where the program is, the time you used it and at what hours. Since version 1.3 it counts every program you use for a minute or more; for games, also how long each one was open. You can choose to count only the ones you pick, stop any of them, turn off the timeline or delete it. It also reads from Windows when the PC was turned on and off. Two extras are off until you turn them on, and stay only on this PC: time per project reads the window title of After Effects, Premiere and Photoshop to save only the project's name, and time per site reads the address bar of Chrome and Edge to save only the site name (never the full address, and nothing from incognito or InPrivate windows). Clients, rates, daily limits and focus sessions also stay on this PC. Other window titles are never saved, nor what you type. Folder: `%APPDATA%\Tikko`.
- **What goes out:** only the update check. With the 7ZONE account, a locked copy of your settings, list and times goes to our server, and with Send feedback, your message goes too, both as explained above.

### After Effects plug-ins

- **When you activate:** your license key, your PC's name, "Windows", the plug-in version and a code made from your PC go to our server. We also save the date and your IP address, updated at each check, and ask Gumroad if the key is valid. From Gumroad, we don't read or save your name or email.
- **While you use them:** about every 6 hours, a scrambled version of the key and the PC code confirm the license. You can work offline for up to 3 days.
- **What we don't take:** your projects, footage and renders.
- **How long:** there's no automatic end date. We keep the license record, with your PC's name and last IP address, until you ask us to delete it. Deleting it turns the license off.
- **On your PC:** the license, in `C:\ProgramData\7ZONE`, and settings and a short error record, in `%APPDATA%\7ZONE`.

### Nexus

- **On your PC:** settings, notes, browser history, time per project (with the project's folder) and your logins. Folder: `%APPDATA%\7ZONE\toolkit`. The browser's cookies are encrypted.
- **Error reports:** when something breaks, Nexus sends us the error, the last buttons and plug-in actions, app and After Effects versions, language, whether a license is active, your PC's specs and a random code. It removes file paths and emails first. Since version 2.6.1 it also filters out the names of comps, layers and projects, though one may still slip through. Our server adds the country and a scrambled version of your IP address. A report is deleted 180 days after that error last happened. In **Settings › Bugs and crashes** you can see exactly what is sent and, since version 2.6.1, turn it off.
- **Discord account (optional):** if you log in, we save your Discord ID, name and avatar. We don't ask for your email. It's used by Games, alerts and the phone panel. Up to version 2.6 it also kept a copy of your Nexus settings with your PC's name. Since version 2.7 only people who already had that copy keep it up to date, and it stops when they sign in to the 7ZONE account. Passwords, cookies, webhooks, notes and history are left out. Game scores and saves also need this login. All of this has no automatic end date, and logging out doesn't delete it: ask us.
- **Discord status:** if Discord is open, your profile shows your project and comp. It starts on, and you can hide the names or turn it off in the Discord tab.
- **Only if you use them:** the browser, downloads, render alerts to your own webhook, and these two:
  - **Phone panel (starts off):** with it on and your account connected, our server gets your PC's address on your home network and a random code for that PC. It creates a random web name ending in `n.7zone.com.br` that points there. That name is public but doesn't show who you are. Turning the panel off doesn't delete it: ask us. Phone notifications go straight from your PC to your browser's service (Google, Apple, Mozilla or Microsoft), with the text encrypted.
  - **Alerts by Discord message (starts off):** the title and text of each alert pass through our server on the way to Discord. We don't save them.
- **Access records:** our server notes the IP address, date and page of each visit, for about 200 days.

### Flow, the Discord bot

It has its own page, with every kind of data and how long it stays: [Flow's privacy policy](https://bot.7zone.com.br/#privacidade).

### See, fix or delete your data

Write to **contato@7zone.com.br**. The 7ZONE account has its own delete button, inside the apps. For the rest there's no button yet, so we do it by hand: we answer within 15 days and delete within 30. Our safety copies can keep it for up to 30 more days. For Nexus error reports, send the code shown in **Settings › Bugs and crashes**, because reports don't have your name. What an app keeps on your PC is only on your PC: we can't see it or delete it for you.

The [7ZONE policy](https://7zone.com.br/privacidade) also covers our sites. If this page changes, the date at the top changes too.

---

## Português

*Atualizado em 24 de dezembro de 2026. Uma página só para todos os nossos apps. Rittomi, Flare, Nowbar, Whisk e Tikko não enviam nada para nós, a não ser que você entre na conta 7ZONE, que é opcional, ou envie um feedback. Os plug-ins de After Effects, o Nexus e o Flow usam nossos servidores, e cada um está explicado abaixo.*

### Vale para todos os apps daqui

- **Não vendemos seus dados** e nossos apps não têm anúncios.
- **Botão Enviar feedback, nos apps que têm:** ele só envia quando você clica em **Enviar**. Seu texto, o tipo (ideia, problema ou elogio), o app, a versão e o idioma passam pelo nosso servidor e aparecem para todos no canal de sugestões do nosso Discord. Seu nome e seu e-mail não vão. Para evitar spam, nosso servidor guarda por 1 dia uma marca embaralhada do seu endereço IP, ou da sua conta se você entrou nela, e do texto. Quando chegam mensagens demais, a sua pode esperar no nosso servidor por até 7 dias, até a equipe conferir, sem seu nome nem seu e-mail. Para tirar uma mensagem de lá, escreva para nós.
- **Atualizações:** os apps de Windows perguntam ao GitHub se existe versão nova e baixam de lá. O GitHub vê seu endereço IP, como qualquer site que você abre. Desligar a atualização automática para a instalação, não essa consulta.
- **Seus dados ficam no PC quando você desinstala,** a não ser que marque a caixa para apagar. Para tirar tudo à mão, apague as pastas indicadas abaixo.
- **Outros sites têm as próprias regras.** Quando um app abre ou fala com GitHub, Google, Discord, Twitch e outros, vale a política deles.

### Conta 7ZONE (opcional)

Todos os apps daqui funcionam sem ela. Se você nunca entrar, nada desta parte é enviado. Ela está no Flare desde a versão 2.17, na Nowbar desde a versão 1.7, no Whisk e no Tikko desde a versão 1.1, no Nexus desde a versão 2.7 e no Rittomi e no Rittomi Studio desde a versão 0.1.1. É separada do Flow, do login do Discord que existe dentro do Nexus e da licença dos plug-ins.

- **Para que serve:** guardar uma cópia dos seus ajustes, para eles voltarem num PC novo. Você entra com um código enviado ao seu e-mail, sem senha. Entrou uma vez, vale para todos os apps daquele PC.
- **O que não conseguimos ler:** seus ajustes, seus programas, ícones e tempos do Tikko, seu histórico do Whisk, seu nome e a figura que você escolheu. Eles são criptografados no seu PC antes de sair, e a chave nunca chega até nós.
- **O que conseguimos ler:** seu e-mail, o idioma, quando você criou e usou a conta pela última vez, cada PC conectado (nome, versão do Windows, app e datas) e o endereço IP de cada entrada. Também vemos o tamanho e a data de cada cópia, e de qual app ela é. Os tempos do Tikko vão em uma cópia por mês.
- **O que vai na cópia:**
  - **Flare:** as redes, as páginas e os avisos que você escolheu, suas opções e os webhooks do Discord. Nunca os logins das redes, os cookies nem o histórico de avisos.
  - **Nowbar:** seus perfis e opções, as músicas que você marcou, e a sua própria imagem de capa e a sua logo, se tiverem até 120 KB juntas.
  - **Whisk:** o idioma, a limpeza automática e o limite dela, fechar programas junto e essa lista (nome e pasta de cada programa), o modo jogo (ligado ou não), o aviso de programa travado (ligado ou não), a lista "Nunca tocar" (nome e pasta de cada programa), e a atualização automática. Desde a versão 1.4, também os avisos de cada temperatura e o histórico de uso com o resumo: uso e temperaturas por hora, quanto cada programa liberou, com nome e ícone, e o nome do PC. As pastas dos programas do histórico não saem do PC. O PC é reconhecido por um código embaralhado feito a partir do número da placa-mãe; o número em si não é enviado. Se você desligar o histórico em **Saúde do PC**, ele para de ir.
  - **Tikko:** suas opções, suas metas do dia e os programas que ele conta: nome, pasta, cor, categoria, um ícone pequeno e o tempo em cada um por dia, em uso e ocioso. Entram também os programas que o Tikko acha sozinho desde a versão 1.3, a não ser que você desligue "Guardar todos na conta 7ZONE" em Ajustes, o que também apaga o que já foi. Os nomes dos programas que você parou de contar também vão. A linha do tempo (em que horas você usou cada programa) e as horas em que o PC ficou ligado nunca saem do seu PC. Os tempos de todos os seus PCs são somados. Os tempos de antes de você entrar também vão.
  - **Rittomi e Rittomi Studio:** uma cópia só para os dois, com o idioma, as preferências, os atalhos, as predefinições de efeitos, as cores recentes, o formato de exportação, suas escolhas de cena, efeitos, reações e itens que caem na tela, e os nomes dos seus canais da Twitch e do YouTube. Nunca personagens, sons, acessórios, a calibração de voz e de expressões, qual webcam e microfone você usa, nem os logins da Twitch e do YouTube.
  - **Nexus:** o layout do painel, seus favoritos, presets, paletas e opções. Nunca os logins, os webhooks, as notas, o progresso dos jogos nem o histórico do navegador.
- **Código de recuperação:** ele abre a sua cópia num PC novo. Mostramos uma vez só e nunca ficamos com ele. Se perder, um PC que ainda esteja conectado cria outro. Sem o código e sem nenhum PC conectado, ninguém consegue abrir a cópia, nem nós, e você começa do zero. O que está no seu PC continua lá.
- **E-mails que enviamos:** o código de entrada, um aviso de cada acesso novo (com o PC, o endereço IP e o local aproximado) e dois avisos antes de apagar uma conta parada. Eles saem pelo Zoho Mail. O local vem da Cloudflare, que fica na frente do nosso servidor.
- **Por quanto tempo:** cada PC pede um código novo a cada 90 dias. Conta sem uso por 90 dias é apagada. Se ela tiver tempos do Tikko ou histórico do Whisk, é apagada depois de 12 meses sem uso. O endereço IP de cada entrada fica por 180 dias, mesmo se você apagar a conta. Uma marca embaralhada de cada acesso encerrado, sem e-mail nem nome, fica por 1 ano.
- **Onde fica:** nosso servidor está no Brasil, na Oracle Cloud. Uma vez por dia, uma cópia de segurança criptografada também vai para o Backblaze, um serviço de armazenamento que não consegue abri-la. No seu PC, o login fica em `%LOCALAPPDATA%\7ZONE\conta`, criptografado pelo Windows para o seu usuário. Ele continua lá quando você desinstala um app, porque os outros usam. Para tirar, saia da conta.
- **Apagar:** clique no seu e-mail, embaixo à esquerda no app (no Nexus, **Configurações › Conta › Minha conta**), e depois em **Apagar conta**. Seu e-mail, PCs, nome e todas as cópias saem do servidor na hora. Nossas cópias de segurança guardam por até mais 14 dias.

### Rittomi e Rittomi Studio

- **Com a conta 7ZONE:** uma cópia trancada dos seus ajustes vai para o nosso servidor, como explicado acima.
- **No seu PC:** personagens, ajustes e a calibração de voz e de expressões (salva como números, nunca como áudio ou foto). Pastas: `%APPDATA%\7live` e `%APPDATA%\7live-cliente`. Um dos arquivos é uma cópia do último personagem aberto, com o nome e a pasta dele.
- **Instalação limpa ou desinstalar:** dá para apagar ajustes, o login da Twitch e do YouTube, o link do OBS e arquivos temporários. Seu trabalho sempre fica: personagens, Auto-Save, arquivos de recuperação, sons, acessórios e essa cópia do último personagem. Se quiser tirar tudo, apague as pastas à mão. Com os dois apps instalados, os ajustes que eles dividem também ficam.
- **Webcam e microfone:** processados no seu PC. Não enviamos nem gravamos. Desde a versão 0.0.9, o Rittomi só liga a webcam quando você clica para usar. Para quem já usava antes, continua como estava.
- **Google:** desde a versão 0.1.0, o rastreio do rosto não fala com o Google: o modelo do rosto já vem no app. A versão 0.0.9 ainda baixa esse modelo do Google cada vez que você abre o app, então o Google vê o seu endereço IP. As versões 0.0.8 e anteriores também podem enviar números de uso com a webcam ligada, como contagem de quadros e o seu sistema. Atualize para parar as duas coisas.
- **Chat:** o chat da Twitch e do YouTube conecta nesses sites. O login lá é opcional e acontece na página deles.

### Flare

- **No seu PC:** seus avisos, webhooks do Discord, histórico de avisos (com trechos de mensagens) e os logins das redes que você conecta. Pasta: `%APPDATA%\VGen Notifier`. Desde a versão 2.16, os webhooks são criptografados. Desde a versão 2.19, os cookies de login também são, pelo Windows, para o seu usuário. A exceção é o Telegram: ele guarda o login no armazenamento da própria página, que **não** é criptografado. Quem usar a sua conta do Windows ainda pode chegar aos seus logins. Nas versões anteriores à 2.19, os cookies de login não são criptografados. Atualizou da 2.15? A cópia de segurança feita nessa atualização ainda tem os webhooks antigos legíveis, até duas cópias mais novas a substituírem.
- **O que sai:** o Flare abre as redes que você adicionou, com o seu próprio login, para ler as novidades. Se você usa o Discord, cada aviso vai para o webhook que você escolheu, com trechos de mensagens privadas se você ligou esses avisos. Desde a versão 2.20, ele também pode vigiar uma página que você colar: abre essa página para comparar o preço ou o texto e guarda a última leitura no seu PC.
- **Avisos na live (desde a 2.20):** desligado até você ligar. O OBS recebe os avisos do Flare no seu próprio PC, por um link particular, e nada vai para a internet por esse caminho. Quem assiste vê os avisos que você escolheu. Mensagens privadas nunca entram.
- **O que vem para nós:** com a conta 7ZONE, uma cópia trancada dos seus ajustes vai para o nosso servidor e, com o Enviar feedback, a sua mensagem também, como explicado acima.
- **Apagar tudo:** desinstale e marque **Apagar também meus ajustes e login**. Desde a versão 2.16, isso inclui as cópias de segurança. A conta 7ZONE é apagada à parte, dentro do app.

### Nowbar

- **No seu PC:** perfis, ajustes, as músicas que você marcou e um registro de erros. Se você usa o OBS, também um resumo das suas últimas 10 lives e gravações: quando foi cada uma, as músicas que tocaram e por quanto tempo. Esse resumo nunca sai do seu PC. Pasta: `%APPDATA%\NowPlayingWidget`. Ele lê a música que está tocando e o volume do som. Se você ligar Pulsar com a batida, também ouve o som para achar a batida. Não grava som. Com o Liner aberto, também lê os arquivos dele no seu PC, incluindo a letra. A letra não é enviada a lugar nenhum.
- **O que sai:** ele carrega as letras do Google Fonts e, em algumas músicas do app Liner, a capa do site onde ela está. Com a conta 7ZONE, uma cópia trancada dos seus ajustes vai para o nosso servidor e, com o Enviar feedback, a sua mensagem também, como explicado acima.

### Whisk

- **No seu PC:** seus ajustes, suas listas de programas para fechar junto e para nunca tocar, a última limpeza e um resumo do que foi liberado: o nome e a pasta de cada programa, quanto e quando, e um gráfico do uso de memória nas últimas 24 horas. Depois de uns 13 meses, os dias viram totais por mês. Desde a versão 1.4, ele também guarda um histórico de uso por hora, por até 1 ano: a média e o pico de uso do processador, da placa de vídeo e da memória, e as temperaturas mais altas. Dá para desligar ou apagar o histórico em **Saúde do PC**. Com o modo jogo ligado, ele guarda também o nome do arquivo do último jogo em que liberou memória. Pasta: `%APPDATA%\Whisk`.
- **Busca de arquivos:** só roda quando você clica. Ela lê nomes, tamanhos e datas das suas pastas, compara arquivos do mesmo tamanho para achar cópias e consulta a lista de programas do Windows para achar sobras. Nada disso sai do PC nem fica guardado.
- **Saúde dos discos e temperaturas:** lidas das próprias peças do seu PC. O Whisk guarda de qual disco já avisou você, com um código embaralhado. O leitor de temperatura, opcional desde a versão 1.5, é um pequeno serviço do Windows que só lê a temperatura do processador e da memória. Ele não envia nada. Você liga e remove em **Saúde do PC**.
- **O que sai:** a consulta de atualização e, se você ligar o leitor de temperatura, o download do driver PawnIO na página oficial dele no GitHub. Com a conta 7ZONE, uma cópia trancada dos seus ajustes e, desde a versão 1.4, do histórico de uso vai para o nosso servidor e, com o Enviar feedback, a sua mensagem também, como explicado acima.

### Tikko

- **No seu PC:** o nome, onde o programa está, o tempo de uso e em que horas. Desde a versão 1.3 ele conta todo programa usado por um minuto ou mais; dos jogos, também quanto tempo cada um ficou aberto. Você pode contar só os que escolher, parar qualquer um, desligar a linha do tempo ou apagá-la. Ele também lê do Windows quando o PC foi ligado e desligado. Dois extras vêm desligados e, se você ligar, ficam só neste PC: o tempo por projeto lê o título da janela do After Effects, Premiere e Photoshop para guardar só o nome do projeto, e o tempo por site lê a barra de endereço do Chrome e do Edge para guardar só o nome do site (nunca o endereço completo, e nada de janelas anônimas). Clientes, valores, limites por dia e sessões de foco também ficam só neste PC. Nenhum outro título de janela é salvo, nem o que você digita. Pasta: `%APPDATA%\Tikko`.
- **O que sai:** só a consulta de atualização. Com a conta 7ZONE, uma cópia trancada dos seus ajustes, da sua lista e dos seus tempos vai para o nosso servidor e, com o Enviar feedback, a sua mensagem também, como explicado acima.

### Plug-ins de After Effects

- **Quando você ativa:** sua chave de licença, o nome do PC, "Windows", a versão do plug-in e um código feito a partir do seu PC vão para o nosso servidor. Também guardamos a data e o seu endereço IP, atualizados a cada conferência, e perguntamos ao Gumroad se a chave é válida. Do Gumroad, não lemos nem guardamos seu nome ou e-mail.
- **Durante o uso:** mais ou menos a cada 6 horas, uma versão embaralhada da chave e o código do PC confirmam a licença. Dá para trabalhar até 3 dias sem internet.
- **O que não pegamos:** seus projetos, vídeos e renders.
- **Por quanto tempo:** não tem prazo automático. Guardamos o registro da licença, com o nome do PC e o último endereço IP, até você pedir para apagar. Apagar desativa a licença.
- **No seu PC:** a licença, em `C:\ProgramData\7ZONE`, e ajustes e um registro curto de erros, em `%APPDATA%\7ZONE`.

### Nexus

- **No seu PC:** ajustes, notas, histórico do navegador, tempo por projeto (com a pasta do projeto) e seus logins. Pasta: `%APPDATA%\7ZONE\toolkit`. Os cookies do navegador são criptografados.
- **Relatos de erro:** quando algo quebra, o Nexus nos envia o erro, os últimos botões e ações nos plug-ins, as versões do app e do After Effects, o idioma, se há licença ativa, a configuração do PC e um código aleatório. Antes, ele tira caminhos de arquivos e e-mails. Desde a versão 2.6.1, também filtra os nomes de composições, camadas e projetos, mas algum ainda pode escapar. Nosso servidor acrescenta o país e uma versão embaralhada do seu endereço IP. O relato é apagado 180 dias depois da última vez que aquele erro aconteceu. Em **Configurações › Bugs e travamentos** dá para ver exatamente o que é enviado e, desde a versão 2.6.1, desligar.
- **Conta do Discord (opcional):** se você entrar, guardamos seu ID, nome e foto do Discord. Não pedimos seu e-mail. Ele serve para os Jogos, os avisos e o painel no celular. Até a versão 2.6, guardava também uma cópia dos ajustes do Nexus, com o nome do PC. Desde a versão 2.7, só quem já tinha essa cópia continua atualizando, e ela para quando a pessoa entra na conta 7ZONE. Senhas, cookies, webhooks, notas e histórico ficam de fora. A pontuação e o progresso dos jogos também dependem desse login. Nada disso tem prazo automático, e sair da conta não apaga: peça para nós.
- **Status do Discord:** com o Discord aberto, seu perfil mostra o projeto e a composição. Vem ligado, e dá para esconder os nomes ou desligar na aba Discord.
- **Só se você usar:** o navegador, os downloads, os avisos de render no seu próprio webhook e estes dois:
  - **Painel no celular (vem desligado):** com ele ligado e a conta conectada, nosso servidor recebe o endereço do PC na rede da sua casa e um código aleatório desse PC. Ele cria um nome aleatório na internet, terminado em `n.7zone.com.br`, que aponta para lá. Esse nome é público, mas não mostra quem você é. Desligar o painel não apaga o nome: peça para nós. As notificações vão direto do PC para o serviço do seu navegador (Google, Apple, Mozilla ou Microsoft), com o texto criptografado.
  - **Avisos por mensagem no Discord (vêm desligados):** o título e o texto de cada aviso passam pelo nosso servidor a caminho do Discord. Não guardamos.
- **Registros de acesso:** nosso servidor anota o endereço IP, a data e a página de cada visita, por cerca de 200 dias.

### Flow, o bot do Discord

Tem página própria, com cada tipo de dado e por quanto tempo fica: [política de privacidade do Flow](https://bot.7zone.com.br/#privacidade).

### Ver, corrigir ou apagar seus dados

Escreva para **contato@7zone.com.br**. A conta 7ZONE tem o próprio botão de apagar, dentro dos apps. Para o resto ainda não existe um botão, então fazemos à mão: respondemos em até 15 dias e apagamos em até 30. Nossas cópias de segurança podem guardar por até mais 30 dias. Para relatos de erro do Nexus, envie o código que aparece em **Configurações › Bugs e travamentos**, porque os relatos não têm o seu nome. O que um app guarda no seu PC está só no seu PC: não conseguimos ver nem apagar por você.

A [política da 7ZONE](https://7zone.com.br/privacidade) também cobre nossos sites. Se esta página mudar, a data no topo muda junto.
