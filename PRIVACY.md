# Privacy

**[English](#english) · [Português](#português)**

## English

*Updated December 22, 2026. One page for all our apps. Rittomi, Flare, Nowbar, Whisk and Tikko have no 7ZONE account and send us nothing. The After Effects plug-ins, Nexus and Flow do use our servers, and each one is explained below.*

### True for every app here

- **We don't sell your data** and there are no ads in our apps.
- **Updates:** the Windows apps ask GitHub if there's a new version, and download it from there. GitHub sees your IP address, like any site you open. Turning automatic updates off stops the install, not that check.
- **Your data in the apps stays when you uninstall,** unless you tick the box to delete it (Rittomi doesn't have that box yet). To remove everything by hand, delete the folders listed below.
- **Other sites have their own rules.** When an app opens or talks to GitHub, Google, Discord, Twitch and so on, their policies apply there.

### Rittomi and Rittomi Studio

- **On your PC:** your characters, settings and voice and expression calibration (saved as numbers, never as audio or photos). Folders: `%APPDATA%\7live` and `%APPDATA%\7live-cliente`.
- **Webcam and mic:** processed on your PC. We don't upload or record them.
- **Google:** with the webcam on, the face tracking library (Google's MediaPipe) downloads its model from Google and sends Google usage numbers, such as frame counts and your system. We found no image or face data in what it sends. The only way to stop those numbers is to keep the webcam off in the app.
- **Chat:** Twitch and YouTube chat connect to those sites. Logging in there is optional and happens on their own page.

### Flare

- **On your PC:** your alerts, Discord webhooks, alert history (with parts of messages) and the logins of the networks you connect. Folder: `%APPDATA%\VGen Notifier`. In version 2.15, webhooks and login cookies are **not encrypted**: someone using your Windows account could copy them.
- **What goes out:** Flare opens the networks you added, with your own login, to read what's new. If you use Discord, each alert goes to the webhook you chose, including parts of private messages if you turned those alerts on.
- **Delete it all:** log out of the networks in the app, uninstall, then delete the folder by hand. The uninstaller leaves a `backup` folder with old logins inside it.

### Nowbar

- **On your PC:** your profiles, settings and an error log. Folder: `%APPDATA%\NowPlayingWidget`. It reads the song that's playing and how loud the sound is. It doesn't record sound.
- **What goes out:** it loads letters from Google Fonts and, for some songs in the Liner app, the cover from the site that hosts it.

### Whisk

- **On your PC:** your settings, the programs you chose to close together, and your last cleanup. Folder: `%APPDATA%\Whisk`.
- **What goes out:** only the update check.

### Tikko

- **On your PC:** for the programs on your list only, the name, where the program is and the time you used it. It doesn't save window titles or what you type. Folder: `%APPDATA%\Tikko`.
- **What goes out:** only the update check.

### After Effects plug-ins

- **When you activate:** your license key, your PC's name, "Windows", the plug-in version and a code made from your PC go to our server. We also save the date and your IP address, and ask Gumroad if the key is valid.
- **While you use them:** about every 6 hours, a scrambled version of the key and the PC code confirm the license. You can work offline for up to 3 days.
- **What we don't take:** your projects, footage and renders.
- **How long:** while the license exists, and for a reasonable time after that. Asking us to delete it turns the license off.
- **On your PC:** the license, in `C:\ProgramData\7ZONE`, and settings and a short error record, in `%APPDATA%\7ZONE`.

### Nexus

- **On your PC:** settings, notes, browser history, time per project (with the project's folder) and your logins. Folder: `%APPDATA%\7ZONE\toolkit`. The browser's cookies are encrypted.
- **Error reports:** when something breaks, Nexus sends us the error, the last buttons and plug-in actions, app and After Effects versions, language, whether a license is active, your PC's specs and a random code. It removes file paths and emails first. We keep reports for up to 180 days. **There's no off switch.** You can see exactly what is sent in **Settings › Bugs and crashes**.
- **Discord account (optional):** if you log in, we save your Discord ID, name and avatar, and a copy of your Nexus settings with your PC's name. Passwords, cookies, webhooks, notes and history are left out. Game scores also need this login. Logging out doesn't delete the copy: ask us.
- **Discord status:** if Discord is open, your profile shows your project and comp. It starts on, and you can hide the names or turn it off in the Discord tab.
- **Only if you use them:** the browser, downloads, render alerts to your own webhook, and the phone panel.

### Flow, the Discord bot

It has its own page, with every kind of data and how long it stays: [Flow's privacy policy](https://bot.7zone.com.br/#privacidade).

### See, fix or delete your data

Write to **contato@7zone.com.br**. We answer within 15 days and delete within 30. For Nexus error reports, send the code shown in **Settings › Bugs and crashes**, because reports don't have your name. What an app keeps on your PC is only on your PC: we can't see it or delete it for you.

The [7ZONE policy](https://7zone.com.br/privacidade) also covers our sites. If this page changes, the date at the top changes too.

---

## Português

*Atualizado em 22 de dezembro de 2026. Uma página só para todos os nossos apps. Rittomi, Flare, Nowbar, Whisk e Tikko não têm conta da 7ZONE e não enviam nada para nós. Os plug-ins de After Effects, o Nexus e o Flow usam nossos servidores, e cada um está explicado abaixo.*

### Vale para todos os apps daqui

- **Não vendemos seus dados** e nossos apps não têm anúncios.
- **Atualizações:** os apps de Windows perguntam ao GitHub se existe versão nova e baixam de lá. O GitHub vê seu endereço IP, como qualquer site que você abre. Desligar a atualização automática para a instalação, não essa consulta.
- **Seus dados ficam no PC quando você desinstala,** a não ser que marque a caixa para apagar (o Rittomi ainda não tem essa caixa). Para tirar tudo à mão, apague as pastas indicadas abaixo.
- **Outros sites têm as próprias regras.** Quando um app abre ou fala com GitHub, Google, Discord, Twitch e outros, vale a política deles.

### Rittomi e Rittomi Studio

- **No seu PC:** personagens, ajustes e a calibração de voz e de expressões (salva como números, nunca como áudio ou foto). Pastas: `%APPDATA%\7live` e `%APPDATA%\7live-cliente`.
- **Webcam e microfone:** processados no seu PC. Não enviamos nem gravamos.
- **Google:** com a webcam ligada, a biblioteca que acompanha o rosto (MediaPipe, do Google) baixa o modelo do Google e envia a ele números de uso, como contagem de quadros e o seu sistema. Não achamos imagem nem dados do rosto no que ela envia. O único jeito de parar esses números é deixar a webcam desligada no app.
- **Chat:** o chat da Twitch e do YouTube conecta nesses sites. O login lá é opcional e acontece na página deles.

### Flare

- **No seu PC:** seus avisos, webhooks do Discord, histórico de avisos (com trechos de mensagens) e os logins das redes que você conecta. Pasta: `%APPDATA%\VGen Notifier`. Na versão 2.15, webhooks e cookies de login **não são criptografados**: quem usar a sua conta do Windows pode copiá-los.
- **O que sai:** o Flare abre as redes que você adicionou, com o seu próprio login, para ler as novidades. Se você usa o Discord, cada aviso vai para o webhook que você escolheu, com trechos de mensagens privadas se você ligou esses avisos.
- **Apagar tudo:** saia das redes no app, desinstale e depois apague a pasta à mão. O desinstalador deixa dentro dela uma pasta `backup` com logins antigos.

### Nowbar

- **No seu PC:** perfis, ajustes e um registro de erros. Pasta: `%APPDATA%\NowPlayingWidget`. Ele lê a música que está tocando e o volume do som. Não grava som.
- **O que sai:** ele carrega as letras do Google Fonts e, em algumas músicas do app Liner, a capa do site onde ela está.

### Whisk

- **No seu PC:** ajustes, os programas que você escolheu fechar junto e a última limpeza. Pasta: `%APPDATA%\Whisk`.
- **O que sai:** só a consulta de atualização.

### Tikko

- **No seu PC:** só dos programas da sua lista, o nome, onde o programa está e o tempo de uso. Não salva título de janela nem o que você digita. Pasta: `%APPDATA%\Tikko`.
- **O que sai:** só a consulta de atualização.

### Plug-ins de After Effects

- **Quando você ativa:** sua chave de licença, o nome do PC, "Windows", a versão do plug-in e um código feito a partir do seu PC vão para o nosso servidor. Também guardamos a data e o seu endereço IP, e perguntamos ao Gumroad se a chave é válida.
- **Durante o uso:** mais ou menos a cada 6 horas, uma versão embaralhada da chave e o código do PC confirmam a licença. Dá para trabalhar até 3 dias sem internet.
- **O que não pegamos:** seus projetos, vídeos e renders.
- **Por quanto tempo:** enquanto a licença existir e por um tempo razoável depois. Pedir para apagar desativa a licença.
- **No seu PC:** a licença, em `C:\ProgramData\7ZONE`, e ajustes e um registro curto de erros, em `%APPDATA%\7ZONE`.

### Nexus

- **No seu PC:** ajustes, notas, histórico do navegador, tempo por projeto (com a pasta do projeto) e seus logins. Pasta: `%APPDATA%\7ZONE\toolkit`. Os cookies do navegador são criptografados.
- **Relatos de erro:** quando algo quebra, o Nexus nos envia o erro, os últimos botões e ações nos plug-ins, as versões do app e do After Effects, o idioma, se há licença ativa, a configuração do PC e um código aleatório. Antes, ele tira caminhos de arquivos e e-mails. Guardamos os relatos por até 180 dias. **Não há opção de desligar.** Dá para ver exatamente o que é enviado em **Configurações › Bugs e travamentos**.
- **Conta do Discord (opcional):** se você entrar, guardamos seu ID, nome e foto do Discord e uma cópia dos ajustes do Nexus, com o nome do PC. Senhas, cookies, webhooks, notas e histórico ficam de fora. A pontuação dos jogos também depende desse login. Sair da conta não apaga a cópia: peça para nós.
- **Status do Discord:** com o Discord aberto, seu perfil mostra o projeto e a composição. Vem ligado, e dá para esconder os nomes ou desligar na aba Discord.
- **Só se você usar:** o navegador, os downloads, os avisos de render no seu próprio webhook e o painel no celular.

### Flow, o bot do Discord

Tem página própria, com cada tipo de dado e por quanto tempo fica: [política de privacidade do Flow](https://bot.7zone.com.br/#privacidade).

### Ver, corrigir ou apagar seus dados

Escreva para **contato@7zone.com.br**. Respondemos em até 15 dias e apagamos em até 30. Para relatos de erro do Nexus, envie o código que aparece em **Configurações › Bugs e travamentos**, porque os relatos não têm o seu nome. O que um app guarda no seu PC está só no seu PC: não conseguimos ver nem apagar por você.

A [política da 7ZONE](https://7zone.com.br/privacidade) também cobre nossos sites. Se esta página mudar, a data no topo muda junto.
