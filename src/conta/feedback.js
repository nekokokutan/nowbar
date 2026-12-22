// "Send feedback" box. Any element with data-feedback opens it, also ones created later. Needs the contaCanto bridge (see canto-preload.js).
// data-feedback="praise" (or idea, problem) picks the kind. The app's own colors are used when it has them.
(() => {
  const MAX = 1000, KINDS = ['idea', 'problem', 'praise'];
  const TX = {
    pt: { h: 'Enviar feedback', idea: 'Ideia', problem: 'Problema', praise: 'Elogio', text: 'Sua mensagem', idea_: 'O que deixaria o app melhor para você?', problem_: 'O que aconteceu? O que você estava fazendo na hora?', praise_: 'Do que você gostou?',
      pub: 'Aparece para todos no canal de sugestões do nosso Discord.', goes: (a) => `Vai junto: ${a}, em português. Seu nome e seu e-mail não vão.`, no: 'Cancelar', send: 'Enviar', sending: 'Enviando…', ok: 'Recebemos, obrigado!', okP: 'Sua mensagem já está no canal de sugestões.', done: 'Pronto',
      short: 'Escreva um pouquinho mais.', long: 'O texto passou do limite.', link: 'Tire links e e-mails. O canal é público.', wait: 'Você já mandou há pouco. Tente de novo mais tarde.', net: 'Não deu para enviar. Seu texto continua aqui, tente de novo.' },
    en: { h: 'Send feedback', idea: 'Idea', problem: 'Problem', praise: 'Praise', text: 'Your message', idea_: 'What would make the app better for you?', problem_: 'What happened? What were you doing at the time?', praise_: 'What did you like?',
      pub: 'Everyone can see it in the suggestions channel on our Discord.', goes: (a) => `Sent with it: ${a}, in English. Your name and email are not sent.`, no: 'Cancel', send: 'Send', sending: 'Sending…', ok: 'Got it, thank you!', okP: 'Your message is in the suggestions channel.', done: 'Done',
      short: 'Write a little more.', long: 'The text is over the limit.', link: 'Remove links and emails. The channel is public.', wait: 'You sent one a moment ago. Try again later.', net: 'It could not be sent. Your text is still here, try again.' },
  };
  const CSS = `.fb7{--a:var(--accent,var(--acc,#0a84ff));--on:var(--on-accent,var(--on-acc,#fff));box-sizing:border-box;position:fixed;inset:0;margin:auto;width:min(430px,calc(100vw - 32px));height:fit-content;max-height:calc(100vh - 32px);overflow:auto;padding:22px;border:0;outline:0;border-radius:26px;corner-shape:superellipse(1.4);background:var(--sheet,#2b292d);color:var(--text,#fff);font:inherit;font-size:13px;line-height:18px;box-shadow:0 0 0 .5px var(--edge,rgba(255,255,255,.15)),0 24px 70px rgba(0,0,0,.5);user-select:none;-webkit-app-region:no-drag}
.fb7::backdrop{background:rgba(0,0,0,.4)}.fb7[open]{animation:fb7 .26s cubic-bezier(.2,.9,.3,1)}@keyframes fb7{from{opacity:0;transform:translateY(8px) scale(.97)}}
.fb7 *{box-sizing:border-box;margin:0}.fb7 h3{font-size:17px;line-height:22px;font-weight:650;letter-spacing:-.01em}.fb7 .kinds{display:flex;gap:2px;margin:14px 0 10px;padding:2px;border-radius:11px;background:var(--fill,rgba(255,255,255,.1))}
.fb7 .kinds label{flex:1;position:relative;text-align:center;border-radius:9px;padding:5px 6px;cursor:default;transition:background .15s}.fb7 .kinds label:hover{background:var(--fill,rgba(255,255,255,.08))}.fb7 .kinds label:has(:checked){background:var(--fill-3,rgba(255,255,255,.22));font-weight:600}.fb7 .kinds input{position:absolute;inset:0;opacity:0;width:100%;height:100%}
.fb7 textarea{display:block;width:100%;height:132px;resize:none;padding:11px 13px;border:0;border-radius:14px;corner-shape:superellipse(1.4);background:rgba(0,0,0,.24);color:inherit;font:inherit;line-height:19px;outline:0;box-shadow:inset 0 0 0 .5px var(--edge,rgba(255,255,255,.15));user-select:text}.fb7 textarea::placeholder{color:var(--text-2,rgba(255,255,255,.6))}
.fb7 textarea:focus,.fb7 .kinds label:has(:focus-visible),.fb7 button:focus-visible{outline:2px solid var(--a);outline-offset:1px}.fb7 .under{display:flex;gap:12px;min-height:18px;margin:6px 2px 10px;color:var(--text-2,rgba(255,255,255,.62));font-size:12px;line-height:16px}.fb7 .err{flex:1;color:#ff9d96}.fb7 .n{margin-left:auto;font-variant-numeric:tabular-nums}
.fb7 .note{color:var(--text-2,rgba(255,255,255,.62));font-size:12px;line-height:17px}.fb7 .note b{color:var(--text,#fff);font-weight:600;display:block}.fb7 .foot{display:flex;justify-content:flex-end;gap:8px;margin-top:18px}
.fb7 button{height:32px;padding:0 16px;border:0;border-radius:16px;background:var(--fill,rgba(255,255,255,.1));color:inherit;font:inherit;cursor:default}.fb7 button:hover{background:var(--fill-2,rgba(255,255,255,.16))}.fb7 button.go{background:var(--a);color:var(--on);font-weight:600}.fb7 button.go:hover{filter:brightness(1.08)}.fb7 button:disabled{opacity:.45;pointer-events:none}
.fb7 .thanks{text-align:center;padding:14px 0 2px}.fb7 .thanks svg{width:52px;height:52px;margin-bottom:12px;color:var(--a)}.fb7 .thanks p{margin-top:4px;color:var(--text-2,rgba(255,255,255,.62))}.fb7 .thanks path{stroke-dasharray:40;animation:fb7d .45s .12s ease-out both}@keyframes fb7d{from{stroke-dashoffset:40}}
@media (max-height:470px){.fb7 textarea{height:92px}.fb7 .foot{margin-top:12px}}@media (prefers-reduced-motion:reduce){.fb7[open],.fb7 .thanks path{animation:none}}`;
  let d = null, draft = '', kind = 'idea', busy = false;
  const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
  async function open(want) {
    if (d?.open) return; const info = await contaCanto.call('feedback').catch(() => null); if (!info || info.error || d?.open) return;
    if (!d) { document.head.append(el('style', { textContent: CSS })); document.body.append(d = el('dialog', { className: 'fb7' })); d.addEventListener('cancel', (e) => { if (busy) e.preventDefault(); }); d.addEventListener('keydown', (e) => e.stopPropagation()); }
    const x = TX[info.lang === 'en' ? 'en' : 'pt']; if (KINDS.includes(want)) kind = want;
    const text = el('textarea', { maxLength: MAX, value: draft, spellcheck: false }), err = el('span', { className: 'err' }), n = el('span', { className: 'n' }), no = el('button', { type: 'button', textContent: x.no, onclick: () => d.close() }), go = el('button', { type: 'button', className: 'go', textContent: x.send });
    err.setAttribute('role', 'alert'); text.setAttribute('aria-label', x.text); d.setAttribute('aria-label', x.h);
    const kinds = el('div', { className: 'kinds' }, ...KINDS.map((k) => el('label', {}, el('input', { type: 'radio', name: 'fb7', value: k, checked: k === kind, onchange: () => { kind = k; draw(); } }), x[k]))); kinds.setAttribute('role', 'radiogroup');
    const draw = () => { draft = text.value; text.placeholder = x[kind + '_']; n.textContent = draft.length > MAX * .8 ? `${draft.length}/${MAX}` : ''; go.disabled = busy || draft.trim().length < 3; };
    const lock = (on) => { busy = on; text.readOnly = no.disabled = on; for (const i of kinds.querySelectorAll('input')) i.disabled = on; go.textContent = on ? x.sending : x.send; draw(); };
    text.oninput = () => { err.textContent = ''; draw(); }; text.onkeydown = (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey) && !go.disabled) go.click(); };
    go.onclick = async () => {
      err.textContent = ''; lock(true); const r = await contaCanto.call('feedback', { kind, text: text.value }).catch(() => ({ error: 'net' })); lock(false);
      if (!r || r.error) { err.textContent = x[r?.error] && typeof x[r.error] === 'string' ? x[r.error] : x.net; text.focus(); return; }
      draft = ''; const done = el('button', { type: 'button', className: 'go', textContent: x.done, onclick: () => d.close() }), box = el('div', { className: 'thanks' });
      box.innerHTML = '<svg viewBox="0 0 52 52" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="26" cy="26" r="24" opacity=".3"/><path d="M16 27l7 7 14-15"/></svg>';
      box.append(el('h3', { textContent: x.ok }), el('p', { textContent: x.okP })); d.replaceChildren(box, el('div', { className: 'foot' }, done)); done.focus();
    };
    d.replaceChildren(el('h3', { textContent: x.h }), kinds, text, el('div', { className: 'under' }, err, n), el('p', { className: 'note' }, el('b', { textContent: x.pub }), x.goes(`${info.app} ${info.version}`)), el('div', { className: 'foot' }, no, go));
    draw(); d.showModal(); text.focus();
  }
  window.contaFeedback = { open };
  document.addEventListener('click', (e) => { const b = e.target.closest?.('[data-feedback]'); if (b) { e.preventDefault(); open(b.dataset.feedback); } });
})();
