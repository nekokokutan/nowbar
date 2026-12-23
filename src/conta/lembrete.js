// Weekly reminder for people without an account: a small card in the middle of the app's window, one line per week.
// The account decides when (client.remind, once a week for the whole PC). The page only picks a calm moment: window in front, nothing open, nobody typing.
// Goes after canto.js. Apps without canto.js call contaLembrete.watch({ ask, open }) by themselves; ask() returns null or { n, app, lang }.
(() => {
  const TX = {
    pt: { q: 'Quer criar sua conta 7ZONE? Seus ajustes ficam salvos e voltam em qualquer PC. É grátis e opcional.', yes: 'Quero criar', no: 'Agora não', lines: [
      "Tikko-taco, o tempo voa. Guarda numa conta, que memória boa!",
      "Seus ajustes estão soltos por aí. Bora dar um lar pra eles aqui?",
      "Fazer conta aqui não tem matemática, só vantagem prática.",
      "Conta com a gente, e a gente conta com você.",
      "Formatou o PC? Seus dados não vão junto pro “lixo de você”.",
      "Quem tem conta não se perde, nem os ajustes da gente.",
      "Seus dados trancados a sete chaves, e nenhuma fica com a gente.",
      "Criptografia tão forte que nem nós conseguimos dar uma espiadinha.",
      "A gente guarda o cofre, mas a senha do coração é só sua.",
      "Um código no e-mail e pronto: sem senha, sem drama, sem trama.",
      "PC novo, vida nova, e os ajustes velhos de sempre.",
      "Não deixe seus ajustes órfãos. Adota uma conta!",
      "Seus temas, seus tempos, seus jeitos, tudo guardadinho do seu jeito.",
      "Sem conta, seus dados moram de favor. Dá uma casa pra eles, por favor!",
      "Uma conta só, e todos os apps no mesmo nó.",
      "Perder ajuste dói mais que pisar em Lego.",
      "Salvar é grátis. Arrependimento é que cobra juros.",
      "Quem avisa amigo é, e quem cria conta não perde a fé.",
      "Seu PC pode até pifar, mas seus dados vão te esperar.",
      "Bateu saudade dos ajustes? Com conta, eles sabem o caminho de volta.",
      "Tá tudo na nuvem, e sem chuva de problema.",
      "Uma conta pra todos reinar, e no PC novo tudo voltar.",
      "Seus gráficos do Tikko merecem passar de ano.",
      "O Whisk limpa a memória do PC, mas a conta guarda a sua.",
      "A Nowbar toca a música, e a conta guarda o refrão.",
      "O Flare avisa de tudo. A conta avisa: “tá salvo!”.",
      "Não é cadastro chato, é contrato de afeto.",
      "Leva menos tempo que escolher a música da live.",
      "Sem Google, sem senha, sem lenga-lenga.",
      "Um minutinho agora poupa uma tarde de configuração depois.",
      "Conta criada, preocupação apagada.",
      "Seus dados viajam com você, sem pagar excesso de bagagem.",
      "Se o PC mudar de casa, seus ajustes vão de carona.",
      "É seguro, é grátis, é seu. Só falta o “sim” seu.",
      "Criar conta é igual a backup: você só lembra quando precisa.",
      "Teu esforço não merece um “ctrl+z” da vida.",
      "Tudo bem dizer “agora não”. A gente volta, com carinho e sem sermão.",
      "Nada de pressão, só um lembrete com coração.",
      "Semana que vem a gente pergunta de novo, mas com outra rima no bolso.",
      "Não insistimos, só existimos. Até a próxima semana!",
    ] },
    en: { q: 'Want to create your 7ZONE account? Your settings stay saved and come back on any PC. It’s free and optional.', yes: 'Sure, let’s go', no: 'Not now', lines: [
      "Tick-tock, Tikko knows: save your time before it goes.",
      "Your settings are homeless. Give them an account to call home.",
      "Don’t worry, this account involves zero math.",
      "You can count on us. Now make an account on us.",
      "New PC, who dis? Your settings, if you had an account.",
      "Lock it, save it, love it. Only you hold the key.",
      "Encrypted so tight, even we can’t take a bite.",
      "We keep the safe, but only you know the combo.",
      "No passwords, no stress. Just a code and a yes.",
      "Your settings deserve a backup plan, not a breakup.",
      "Don’t let your settings ghost you.",
      "Signing up takes less time than picking your stream song.",
      "PC crashed? Your stuff stays stashed.",
      "Losing your setup hurts more than stepping on a LEGO.",
      "Saving is free. Regret charges interest.",
      "One account to rule them all, across every PC, big or small.",
      "Your data travels with you, no baggage fees.",
      "Whisk cleans your PC’s memory. Your account keeps yours.",
      "Nowbar plays the song. Your account remembers the chorus.",
      "Flare sends the alerts. Your account sends “all saved!”",
      "Cloud storage, zero storms.",
      "Account made, worries fade.",
      "It’s safe, it’s free, it’s yours. Just say yes, of course.",
      "Your Tikko charts deserve to graduate.",
      "Moving to a new PC? Your settings can hitch a ride.",
      "Backups are like umbrellas: you only miss them when it rains.",
      "One minute now saves an afternoon later.",
      "No Google, no password, no nonsense.",
      "Your effort deserves better than a Ctrl+Z from life.",
      "Sign up once, stress a lot less. The account remembers for you.",
      "Your themes, your times, your vibes, all kept for the rest of your PC lives.",
      "Private by design, not by promise.",
      "We can’t read your data. We tried to be nosy. Encryption said no.",
      "Keep calm and carry your settings.",
      "Not a sign-up, a glow-up for your setup.",
      "Your settings called. They want a safer place to live.",
      "“Not now” is fine. We’ll be back with another line.",
      "No pressure, just a reminder with a heart.",
      "See you next week, with a fresh rhyme to speak.",
      "We won’t insist, we’ll just exist. Until next week!",
    ] },
  };
  const COLOR = { flare: ['#f7a02b', '#ffb347', '#231300', '247,160,43'], nowbar: ['#d6337f', '#e2468f', '#fff', '214,51,127'], tikko: ['#2fc79d', '#48d6ae', '#00231a', '47,199,157'], whisk: ['#d9dee8', '#eceff5', '#17191e', '160,172,194'], rittomi: ['#7a4be8', '#8b5ff2', '#fff', '122,75,232'], rittomistudio: ['#7a4be8', '#8b5ff2', '#fff', '122,75,232'], nexus: ['#2a6fe8', '#3b7ff5', '#fff', '42,111,232'] };
  const CSS = `#contaLembrete{position:fixed;inset:0;margin:auto;padding:28px 26px 22px;border:0;box-sizing:border-box;width:340px;max-width:calc(100vw - 32px);height:fit-content;max-height:calc(100vh - 32px);overflow:auto;border-radius:26px;corner-shape:superellipse(1.4);background:radial-gradient(280px 150px at 50% 0,rgba(var(--l-glow),.2),transparent) #1b1a1c;color:rgba(255,255,255,.93);box-shadow:inset 0 0 0 1px rgba(255,255,255,.1),0 0 0 1px rgba(0,0,0,.35),0 18px 50px rgba(0,0,0,.5);font:400 13px/18px "Segoe UI Variable Text","Segoe UI",system-ui,sans-serif;text-align:center;user-select:none;-webkit-app-region:no-drag;outline:none}#contaLembrete::backdrop{background:rgba(0,0,0,.45)}#contaLembrete[open]{display:block;animation:contaLembrete .32s cubic-bezier(.2,.9,.25,1)}@keyframes contaLembrete{from{opacity:0;transform:translateY(10px) scale(.97)}}@media (prefers-reduced-motion:reduce){#contaLembrete[open]{animation:none}}#contaLembrete h2{margin:0;padding:0;border:0;color:inherit;font:600 19px/26px "Segoe UI Variable Display","Segoe UI",system-ui,sans-serif;letter-spacing:0;text-transform:none;text-align:center;text-wrap:balance;overflow-wrap:break-word}#contaLembrete p{margin:12px 0 0;padding:0;color:rgba(255,255,255,.66);font:inherit;text-align:center;text-wrap:pretty}#contaLembrete div{display:grid;gap:8px;margin:22px 0 0}#contaLembrete button{all:unset;box-sizing:border-box;height:42px;border-radius:21px;padding:0 16px;font-size:14px;line-height:42px;text-align:center;background:rgba(255,255,255,.1);color:inherit}#contaLembrete button:hover{background:rgba(255,255,255,.16)}#contaLembrete button.yes{background:var(--l-acc);color:var(--l-on);font-weight:600}#contaLembrete button.yes:hover{background:var(--l-hi)}#contaLembrete button:active{transform:scale(.985)}#contaLembrete button:focus-visible{outline:3px solid rgba(var(--l-glow),.75);outline-offset:2px}`;
  let card = null;
  function show({ n = 0, app, lang }, open) {
    if (card) return; const t = TX[lang === 'en' ? 'en' : 'pt'], c = COLOR[app] || COLOR.flare, el = (tag, text) => { const e = document.createElement(tag); e.textContent = text; return e; };
    if (!document.getElementById('contaLembreteCss')) { const s = el('style', CSS); s.id = 'contaLembreteCss'; document.head.append(s); }
    const d = card = document.createElement('dialog'), h = el('h2', t.lines[n % t.lines.length]), p = el('p', t.q), b = document.createElement('div'), yes = el('button', t.yes), no = el('button', t.no);
    d.id = 'contaLembrete'; d.tabIndex = -1; d.autofocus = true; h.id = 'contaLembreteT'; p.id = 'contaLembreteP'; d.setAttribute('aria-labelledby', h.id); d.setAttribute('aria-describedby', p.id); ['--l-acc', '--l-hi', '--l-on', '--l-glow'].forEach((k, i) => d.style.setProperty(k, c[i]));
    yes.type = no.type = 'button'; yes.className = 'yes'; no.onclick = () => d.close(); yes.onclick = () => { d.close(); open(); }; b.append(yes, no); d.append(h, p, b);
    for (const k of ['keydown', 'keyup']) d.addEventListener(k, (e) => e.stopPropagation()); // the app's own shortcuts stay quiet
    const back = document.activeElement; d.addEventListener('close', () => { d.remove(); card = null; back?.focus?.({ preventScroll: true }); });
    document.body.append(d); d.showModal(); d.focus({ preventScroll: true }); // focus on the card, not on a button: a stray Enter or Space answers nothing
  }
  const open = (sel) => { try { return !!document.querySelector(sel); } catch { return false; } }; // older Chromium does not know :popover-open
  const busy = () => { const a = document.activeElement; return !!card || document.hidden || !document.hasFocus() || !!document.fullscreenElement || open('dialog[open]') || open(':popover-open') || !!(a && (a.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName))); };
  function watch({ ask, open: go, hold = () => false }) {
    let next = 0, calm = 0, asking = false;
    return setInterval(async () => {
      if (busy() || hold()) { calm = 0; return; } if (++calm < 3 || asking || Date.now() < next) return; // about 15 s of calm first
      asking = true; next = Date.now() + 10 * 60e3; try { const r = await ask(); if (r && Number.isInteger(r.n)) show(r, go); } catch { /* next time */ } asking = false;
    }, 5000);
  }
  window.contaLembrete = { show, watch, busy };
  if (window.contaCanto && !window.contaLembreteManual) watch({ ask: () => contaCanto.call('remind'), open: () => contaCanto.call('open'), hold: () => !!window.contaOcupada?.() });
})();
