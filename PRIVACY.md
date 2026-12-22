# Privacy

**[English](#english) · [Português](#português)**

## English

*Updated December 22, 2026. One page for all our apps. Rittomi, Flare, Nowbar, Whisk and Tikko have no 7ZONE account and send us nothing. The After Effects plug-ins, Nexus and Flow do use our servers, and each one is explained below.*

### True for every app here

- **We don't sell your data** and there are no ads in our apps.
- **Updates:** the Windows apps ask GitHub if there's a new version, and download it from there. GitHub sees your IP address, like any site you open. Turning automatic updates off stops the install, not that check.
- **Your data in the apps stays when you uninstall,** unless you tick the box to delete it. To remove everything by hand, delete the folders listed below.
- **Other sites have their own rules.** When an app opens or talks to GitHub, Google, Discord, Twitch and so on, their policies apply there.

### Rittomi and Rittomi Studio

- **On your PC:** your characters, settings and voice and expression calibration (saved as numbers, never as audio or photos). Folders: `%APPDATA%\7live` and `%APPDATA%\7live-cliente`. One of the files is a copy of the last character you opened, with its name and folder.
- **Clean install or uninstall:** you can erase settings, the Twitch and YouTube login, the OBS link and temporary files. Your work always stays: characters, Auto-Save, recovery files, sounds, accessories and that last-character copy. Delete the folders by hand if you want them gone. With both apps installed, the settings they share stay too.
- **Webcam and mic:** processed on your PC. We don't upload or record them. Since version 0.0.9, Rittomi only turns the webcam on when you click to use it. If you already used it before, that stays as it was.
- **Google:** each time you open the apps, they download the face tracking model from Google, so Google sees your IP address. Since version 0.0.9 that's all: the face tracking library (Google's MediaPipe) no longer sends usage numbers. Versions 0.0.8 and older can still send them while the webcam is on, such as frame counts and your system, so update to stop that.
- **Chat:** Twitch and YouTube chat connect to those sites. Logging in there is optional and happens on their own page.

### Flare

- **On your PC:** your alerts, Discord webhooks, alert history (with parts of messages) and the logins of the networks you connect. Folder: `%APPDATA%\VGen Notifier`. Since version 2.16, webhooks are encrypted. Login cookies are **not**: someone using your Windows account could copy them. Updated from 2.15? The safety copy from that update still has your old webhooks readable, until two newer copies replace it.
- **What goes out:** Flare opens the networks you added, with your own login, to read what's new. If you use Discord, each alert goes to the webhook you chose, including parts of private messages if you turned those alerts on.
- **Delete it all:** uninstall and tick **Also delete my settings and login**. Since version 2.16 that includes the safety copies.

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

- **When you activate:** your license key, your PC's name, "Windows", the plug-in version and a code made from your PC go to our server. We also save the date and your IP address, updated at each check, and ask Gumroad if the key is valid. From Gumroad, we don't read or save your name or email.
- **While you use them:** about every 6 hours, a scrambled version of the key and the PC code confirm the license. You can work offline for up to 3 days.
- **What we don't take:** your projects, footage and renders.
- **How long:** there's no automatic end date. We keep the license record, with your PC's name and last IP address, until you ask us to delete it. Deleting it turns the license off.
- **On your PC:** the license, in `C:\ProgramData\7ZONE`, and settings and a short error record, in `%APPDATA%\7ZONE`.

### Nexus

- **On your PC:** settings, notes, browser history, time per project (with the project's folder) and your logins. Folder: `%APPDATA%\7ZONE\toolkit`. The browser's cookies are encrypted.
- **Error reports:** when something breaks, Nexus sends us the error, the last buttons and plug-in actions, app and After Effects versions, language, whether a license is active, your PC's specs and a random code. It removes file paths and emails first. Since version 2.6.1 it also filters out the names of comps, layers and projects, though one may still slip through. Our server adds the country and a scrambled version of your IP address. A report is deleted 180 days after that error last happened. In **Settings › Bugs and crashes** you can see exactly what is sent and, since version 2.6.1, turn it off.
- **Discord account (optional):** if you log in, we save your Discord ID, name and avatar, and a copy of your Nexus settings with your PC's name. We don't ask for your email. Passwords, cookies, webhooks, notes and history are left out. Game scores and saves also need this login. All of this has no automatic end date, and logging out doesn't delete it: ask us.
- **Discord status:** if Discord is open, your profile shows your project and comp. It starts on, and you can hide the names or turn it off in the Discord tab.
- **Only if you use them:** the browser, downloads, render alerts to your own webhook, and these two:
  - **Phone panel (starts off):** with it on and your account connected, our server gets your PC's address on your home network and a random code for that PC. It creates a random web name ending in `n.7zone.com.br` that points there. That name is public but doesn't show who you are. Turning the panel off doesn't delete it: ask us. Phone notifications go straight from your PC to your browser's service (Google, Apple, Mozilla or Microsoft), with the text encrypted.
  - **Alerts by Discord message (starts off):** the title and text of each alert pass through our server on the way to Discord. We don't save them.
- **Access records:** our server notes the IP address, date and page of each visit, for about 200 days.

### Flow, the Discord bot

It has its own page, with every kind of data and how long it stays: [Flow's privacy policy](https://bot.7zone.com.br/#privacidade).

### See, fix or delete your data

Write to **contato@7zone.com.br**. There's no delete button yet, so we do it by hand: we answer within 15 days and delete within 30. Our safety copies can keep it for up to 30 more days. For Nexus error reports, send the code shown in **Settings › Bugs and crashes**, because reports don't have your name. What an app keeps on your PC is only on your PC: we can't see it or delete it for you.

The [7ZONE policy](https://7zone.com.br/privacidade) also covers our sites. If this page changes, the date at the top changes too.

---

## Português

*Atualizado em 22 de dezembro de 2026. Uma página só para todos os nossos apps. Rittomi, Flare, Nowbar, Whisk e Tikko não têm conta da 7ZONE e não enviam nada para nós. Os plug-ins de After Effects, o Nexus e o Flow usam nossos servidores, e cada um está explicado abaixo.*

### Vale para todos os apps daqui

- **Não vendemos seus dados** e nossos apps não têm anúncios.
- **Atualizações:** os apps de Windows perguntam ao GitHub se existe versão nova e baixam de lá. O GitHub vê seu endereço IP, como qualquer site que você abre. Desligar a atualização automática para a instalação, não essa consulta.
- **Seus dados ficam no PC quando você desinstala,** a não ser que marque a caixa para apagar. Para tirar tudo à mão, apague as pastas indicadas abaixo.
- **Outros sites têm as próprias regras.** Quando um app abre ou fala com GitHub, Google, Discord, Twitch e outros, vale a política deles.

### Rittomi e Rittomi Studio

- **No seu PC:** personagens, ajustes e a calibração de voz e de expressões (salva como números, nunca como áudio ou foto). Pastas: `%APPDATA%\7live` e `%APPDATA%\7live-cliente`. Um dos arquivos é uma cópia do último personagem aberto, com o nome e a pasta dele.
- **Instalação limpa ou desinstalar:** dá para apagar ajustes, o login da Twitch e do YouTube, o link do OBS e arquivos temporários. Seu trabalho sempre fica: personagens, Auto-Save, arquivos de recuperação, sons, acessórios e essa cópia do último personagem. Se quiser tirar tudo, apague as pastas à mão. Com os dois apps instalados, os ajustes que eles dividem também ficam.
- **Webcam e microfone:** processados no seu PC. Não enviamos nem gravamos. Desde a versão 0.0.9, o Rittomi só liga a webcam quando você clica para usar. Para quem já usava antes, continua como estava.
- **Google:** cada vez que você abre os apps, eles baixam do Google o modelo que acompanha o rosto, então o Google vê o seu endereço IP. Desde a versão 0.0.9 é só isso: a biblioteca do rosto (MediaPipe, do Google) não envia mais números de uso. As versões 0.0.8 e anteriores ainda podem enviar com a webcam ligada, como contagem de quadros e o seu sistema. Atualize para parar.
- **Chat:** o chat da Twitch e do YouTube conecta nesses sites. O login lá é opcional e acontece na página deles.

### Flare

- **No seu PC:** seus avisos, webhooks do Discord, histórico de avisos (com trechos de mensagens) e os logins das redes que você conecta. Pasta: `%APPDATA%\VGen Notifier`. Desde a versão 2.16, os webhooks são criptografados. Os cookies de login **não são**: quem usar a sua conta do Windows pode copiá-los. Atualizou da 2.15? A cópia de segurança feita nessa atualização ainda tem os webhooks antigos legíveis, até duas cópias mais novas a substituírem.
- **O que sai:** o Flare abre as redes que você adicionou, com o seu próprio login, para ler as novidades. Se você usa o Discord, cada aviso vai para o webhook que você escolheu, com trechos de mensagens privadas se você ligou esses avisos.
- **Apagar tudo:** desinstale e marque **Apagar também meus ajustes e login**. Desde a versão 2.16, isso inclui as cópias de segurança.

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

- **Quando você ativa:** sua chave de licença, o nome do PC, "Windows", a versão do plug-in e um código feito a partir do seu PC vão para o nosso servidor. Também guardamos a data e o seu endereço IP, atualizados a cada conferência, e perguntamos ao Gumroad se a chave é válida. Do Gumroad, não lemos nem guardamos seu nome ou e-mail.
- **Durante o uso:** mais ou menos a cada 6 horas, uma versão embaralhada da chave e o código do PC confirmam a licença. Dá para trabalhar até 3 dias sem internet.
- **O que não pegamos:** seus projetos, vídeos e renders.
- **Por quanto tempo:** não tem prazo automático. Guardamos o registro da licença, com o nome do PC e o último endereço IP, até você pedir para apagar. Apagar desativa a licença.
- **No seu PC:** a licença, em `C:\ProgramData\7ZONE`, e ajustes e um registro curto de erros, em `%APPDATA%\7ZONE`.

### Nexus

- **No seu PC:** ajustes, notas, histórico do navegador, tempo por projeto (com a pasta do projeto) e seus logins. Pasta: `%APPDATA%\7ZONE\toolkit`. Os cookies do navegador são criptografados.
- **Relatos de erro:** quando algo quebra, o Nexus nos envia o erro, os últimos botões e ações nos plug-ins, as versões do app e do After Effects, o idioma, se há licença ativa, a configuração do PC e um código aleatório. Antes, ele tira caminhos de arquivos e e-mails. Desde a versão 2.6.1, também filtra os nomes de composições, camadas e projetos, mas algum ainda pode escapar. Nosso servidor acrescenta o país e uma versão embaralhada do seu endereço IP. O relato é apagado 180 dias depois da última vez que aquele erro aconteceu. Em **Configurações › Bugs e travamentos** dá para ver exatamente o que é enviado e, desde a versão 2.6.1, desligar.
- **Conta do Discord (opcional):** se você entrar, guardamos seu ID, nome e foto do Discord e uma cópia dos ajustes do Nexus, com o nome do PC. Não pedimos seu e-mail. Senhas, cookies, webhooks, notas e histórico ficam de fora. A pontuação e o progresso dos jogos também dependem desse login. Nada disso tem prazo automático, e sair da conta não apaga: peça para nós.
- **Status do Discord:** com o Discord aberto, seu perfil mostra o projeto e a composição. Vem ligado, e dá para esconder os nomes ou desligar na aba Discord.
- **Só se você usar:** o navegador, os downloads, os avisos de render no seu próprio webhook e estes dois:
  - **Painel no celular (vem desligado):** com ele ligado e a conta conectada, nosso servidor recebe o endereço do PC na rede da sua casa e um código aleatório desse PC. Ele cria um nome aleatório na internet, terminado em `n.7zone.com.br`, que aponta para lá. Esse nome é público, mas não mostra quem você é. Desligar o painel não apaga o nome: peça para nós. As notificações vão direto do PC para o serviço do seu navegador (Google, Apple, Mozilla ou Microsoft), com o texto criptografado.
  - **Avisos por mensagem no Discord (vêm desligados):** o título e o texto de cada aviso passam pelo nosso servidor a caminho do Discord. Não guardamos.
- **Registros de acesso:** nosso servidor anota o endereço IP, a data e a página de cada visita, por cerca de 200 dias.

### Flow, o bot do Discord

Tem página própria, com cada tipo de dado e por quanto tempo fica: [política de privacidade do Flow](https://bot.7zone.com.br/#privacidade).

### Ver, corrigir ou apagar seus dados

Escreva para **contato@7zone.com.br**. Ainda não existe um botão para apagar, então fazemos à mão: respondemos em até 15 dias e apagamos em até 30. Nossas cópias de segurança podem guardar por até mais 30 dias. Para relatos de erro do Nexus, envie o código que aparece em **Configurações › Bugs e travamentos**, porque os relatos não têm o seu nome. O que um app guarda no seu PC está só no seu PC: não conseguimos ver nem apagar por você.

A [política da 7ZONE](https://7zone.com.br/privacidade) também cobre nossos sites. Se esta página mudar, a data no topo muda junto.
