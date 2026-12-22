// What changes from one app to another: name, color, sentences and the lists of what goes and what stays.
//   close:   true = the installer closes the app by itself; false = it asks the person to close it (live, recording, unsaved work)
//   startup: the app can start with Windows
//   host:    the program that must be closed, when it is not the app itself
//   shared:  one more line, shown when settings are about to be deleted
//   picks:   optional parts, as [name, checked at first, only when installing]
//   keep:    "Repair" opens the parts, to choose which ones stay
const SETUP_BLUE = { acc: '#1f6ae5', hi: '#3a80f0', on: '#ffffff', tint: '#7db5ff', ring: 'rgba(125,181,255,.7)' };
const SETUP_PURPLE = { acc: '#7a45ea', hi: '#8d5cf5', on: '#ffffff', tint: '#c0a4ff', ring: 'rgba(192,164,255,.7)' };
const SETUP_APPS = {
  flare: {
    name: 'Flare', beta: true, close: true, startup: true,
    color: { acc: '#f7a02b', hi: '#ffb347', on: '#231300', tint: '#ffb545', ring: 'rgba(247,160,43,.7)' },
    pt: { what: 'Avisa no PC ou no Discord quando algo acontece nas suas redes.', data: ['Ajustes e canais', 'Login das redes', 'Histórico e registros'], files: ['Seus arquivos', 'Os outros apps'], also: 'Apagar também meus ajustes e login' },
    en: { what: 'Alerts from your networks, on your PC or Discord.', data: ['Settings and channels', 'Network logins', 'History and logs'], files: ['Your files', 'Your other apps'], also: 'Also delete my settings and logins' },
  },
  tikko: {
    name: 'Tikko', beta: true, close: true, startup: true,
    color: { acc: '#2fc79d', hi: '#48d6ae', on: '#00231a', tint: '#6fe7c6', ring: 'rgba(111,231,198,.7)' },
    pt: { what: 'Conta quanto tempo você passa em cada programa.', data: ['Ajustes', 'Lista de programas', 'Todo o tempo contado'], files: ['Seus arquivos', 'Os outros apps'], also: 'Apagar também meus ajustes e o tempo contado' },
    en: { what: 'Counts the time you spend in each program.', data: ['Settings', 'Program list', 'All counted time'], files: ['Your files', 'Your other apps'], also: 'Also delete my settings and counted time' },
  },
  whisk: {
    name: 'Whisk', beta: true, close: true, startup: true,
    color: { acc: '#d9dee8', hi: '#eceff5', on: '#17191e', tint: '#e2e6ee', ring: 'rgba(217,222,232,.7)' },
    pt: { what: 'Libera memória do PC e limpa arquivos velhos.', data: ['Ajustes', 'Lista de programas para fechar'], files: ['Seus arquivos', 'Os outros apps'], also: 'Apagar também meus ajustes' },
    en: { what: 'Frees up memory and clears old files.', data: ['Settings', 'List of programs to close'], files: ['Your files', 'Your other apps'], also: 'Also delete my settings' },
  },
  nowbar: {
    name: 'Nowbar', close: true, startup: true,
    color: { acc: '#d6337f', hi: '#e2468f', on: '#ffffff', tint: '#ff8fc0', ring: 'rgba(255,143,192,.7)' },
    pt: { what: 'Mostra na live a música que você está ouvindo.', extra: 'Usar sem instalar', data: ['Ajustes e perfis', 'Imagem personalizada', 'Registro de erros'], files: ['Suas músicas', 'Suas cenas do OBS'], also: 'Apagar também meus ajustes e perfis', gone: 'O OBS para de mostrar a música.' },
    en: { what: 'Shows the song you’re playing on your stream.', extra: 'Use without installing', data: ['Settings and profiles', 'Custom image', 'Error log'], files: ['Your music', 'Your OBS scenes'], also: 'Also delete my settings and profiles', gone: 'OBS stops showing the music.' },
  },
  rittomi: {
    name: 'Rittomi', close: false, color: SETUP_PURPLE,
    pt: { what: 'Seu personagem ao vivo no OBS, mexendo a boca com você.', extra: 'Instalar em outra pasta', data: ['Ajustes e atalhos de teclado', 'Login da Twitch e do YouTube', 'Ligação com o OBS'], files: ['Projetos (.v7z)', 'Personagens, sons e acessórios', 'Auto-Save e recuperação'], also: 'Apagar também meus ajustes e login', shared: 'Se o Rittomi Studio estiver instalado, os ajustes e o login ficam, porque ele usa os mesmos.' },
    en: { what: 'Your character live in OBS, talking when you talk.', extra: 'Install in another folder', data: ['Settings and keyboard shortcuts', 'Twitch and YouTube login', 'OBS connection'], files: ['Projects (.v7z)', 'Characters, sounds, accessories', 'Auto-Save and recovery'], also: 'Also delete my settings and login', shared: 'If Rittomi Studio is installed, settings and login stay, because it uses the same ones.' },
  },
  studio: {
    name: 'Rittomi Studio', close: false, color: SETUP_PURPLE,
    pt: { what: 'Transforma seu desenho em PSD num personagem que se mexe.', extra: 'Instalar em outra pasta', data: ['Ajustes e atalhos de teclado', 'Login da Twitch e do YouTube', 'Ligação com o OBS'], files: ['Projetos (.v7z)', 'Personagens, sons e acessórios', 'Auto-Save e recuperação'], also: 'Apagar também meus ajustes e login', shared: 'Se o Rittomi estiver instalado, os ajustes e o login ficam, porque ele usa os mesmos.' },
    en: { what: 'Turns your PSD drawing into a character that moves.', extra: 'Install in another folder', data: ['Settings and keyboard shortcuts', 'Twitch and YouTube login', 'OBS connection'], files: ['Projects (.v7z)', 'Characters, sounds, accessories', 'Auto-Save and recovery'], also: 'Also delete my settings and login', shared: 'If Rittomi is installed, settings and login stay, because it uses the same ones.' },
  },
  nexus: {
    name: 'Nexus', close: false, host: 'After Effects', color: SETUP_BLUE,
    picks: [['7PhysX'], ['7Poly'], ['7Lume'], ['7Flux'], ['7Liquid']],
    pt: { extra: 'Licença de uso', what: 'Um painel com mais de 40 ferramentas no After Effects.', program: 'O painel, o FFmpeg e o plug-in auxiliar', pickT: 'Quer testar os plug-ins?', pickD: 'É opcional e grátis para testar. Os que você já tem ficam como estão.', pickNone: 'Instalar só o Nexus', picks: ['Física por pinos e balanço', 'Malha, 3D e iluminação', 'Luz pelas luzes da comp', 'Partículas com loop perfeito', 'Líquido dentro da camada'], data: ['Ajustes, layout e atalhos', 'Login, Discord e celulares', 'Histórico do navegador'], files: ['Notas, biblioteca e presets', 'Exportações e favoritos', 'Seus projetos e plug-ins'], also: 'Apagar também meus ajustes e login', next: ['Abra o After Effects.', 'Vá em Janela > Extensões > 7ZONE Nexus.'], gone: 'Seus projetos continuam iguais.' },
    en: { extra: 'License', what: 'A panel with 40+ tools inside After Effects.', program: 'The panel, FFmpeg and the helper plug-in', pickT: 'Want to try the plug-ins?', pickD: 'Optional, and free to try. The ones you already have stay as they are.', pickNone: 'Install only Nexus', picks: ['Pin physics and sway', 'Mesh, 3D and lighting', 'Light from your comp lights', 'Particles with a perfect loop', 'Liquid inside the layer'], data: ['Settings, layout and shortcuts', 'Login, Discord and phones', 'Browser history'], files: ['Notes, library and presets', 'Exports and bookmarks', 'Your projects and plug-ins'], also: 'Also delete my settings and login', next: ['Open After Effects.', 'Go to Window > Extensions > 7ZONE Nexus.'], gone: 'Your projects are unchanged.' },
  },
  plugins: {
    name: 'Plug-ins 7ZONE', close: false, host: 'After Effects', color: SETUP_BLUE,
    picks: [['7PhysX', 1], ['7Poly', 1], ['7Lume', 1], ['7Flux', 1], ['7Liquid', 1], ['Nexus', 1, 1]], keep: true,
    pt: { extra: 'Licença de uso', plural: true, o: 'os', p: 'plug-ins 7ZONE', what: 'Física, 3D, luz e líquido dentro do After Effects.', program: 'Os plug-ins do After Effects', pickT: 'Escolha os plug-ins', pickD: 'Vão para o {ae}.', pickNo: 'Não achamos o After Effects. Clique em Escolher pasta e mostre onde ele está.', keepD: 'Os que você desmarcar saem do After Effects.', picks: ['Física por pinos e balanço', 'Malha, 3D e iluminação', 'Luz pelas luzes da comp', 'Partículas com loop perfeito', 'Líquido dentro da camada', 'Painel grátis de ferramentas'], folder: 'Escolher pasta', data: ['A licença deste PC', 'Ajustes', 'Cache do 7Liquid e registros'], files: ['Sua chave de licença', 'Seus projetos e predefinições', 'O Nexus e os outros apps'], also: 'Apagar também meus ajustes e a licença deste PC', shared: 'Para ativar de novo, é só colar a sua chave.', next: ['Abra o After Effects.', 'Em Efeitos e predefinições, procure 7ZONE.', 'Arraste um para a camada e clique em Activate para colar a chave.'], again: ['Abra o After Effects.', 'A licença e os ajustes estão como antes.'], gone: 'Projetos que usam os plug-ins abrem sem o efeito até você instalar de novo.' },
    en: { extra: 'License', plural: true, name: '7ZONE plug-ins', p: '7ZONE plug-ins', what: 'Physics, 3D, light and liquid inside After Effects.', program: 'The After Effects plug-ins', pickT: 'Pick your plug-ins', pickD: 'They go into {ae}.', pickNo: 'We couldn’t find After Effects. Click Choose folder and show where it is.', keepD: 'The ones you untick leave After Effects.', picks: ['Pin physics and sway', 'Mesh, 3D and lighting', 'Light from your comp lights', 'Particles with a perfect loop', 'Liquid inside the layer', 'Free panel of tools'], folder: 'Choose folder', data: ['The license on this PC', 'Settings', '7Liquid cache and logs'], files: ['Your license key', 'Your projects and presets', 'Nexus and your other apps'], also: 'Also delete my settings and the license on this PC', shared: 'To activate again, just paste your key.', next: ['Open After Effects.', 'In Effects & Presets, look for 7ZONE.', 'Drag one onto a layer and click Activate to paste your key.'], again: ['Open After Effects.', 'Your license and settings are as they were.'], gone: 'Projects that use the plug-ins open without the effect until you install again.' },
  },
};
