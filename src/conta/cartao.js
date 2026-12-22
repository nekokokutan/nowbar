// Bottom left corner: picture, name and email. The picture comes from the first letter of the email; nothing is sent or saved here.
// Click the name to change it, the picture to see the others, the email to open the account.
// Use: const c = cartaoConta(element, { letras, lang, email, name, pic, expired, onOpen, onName, onPic }); c.set({ email, name, expired }); c.hello().
// pic: '' = letter of the email. onName(text) and onPic(letter) return (or promise) { name } or { pic } already clean, or { error }. Without an email it shows "Sign in".
(function (root) {
  const NS = 'http://www.w3.org/2000/svg';
  // First letter before the @ (ana.1: A, 7zone: Z). With none from A to Z, uses the @ drawing.
  function letraDe(email) { const m = /[A-Z]/.exec(String(email).split('@')[0].normalize('NFD').toUpperCase()); return m ? m[0] : '@'; }
  function avatar(letras, letra, size) {
    const d = letras[letra] || letras['@'], s = document.createElementNS(NS, 'svg'); s.setAttribute('viewBox', '0 0 100 100'); s.setAttribute('width', size); s.setAttribute('height', size); s.setAttribute('aria-hidden', 'true'); s.style.cssText = 'display:block;flex:none;border-radius:50%';
    ['M0 0h100v100H0z', d.a, d.b].forEach((p, i) => { const e = document.createElementNS(NS, 'path'); e.setAttribute('d', p); e.setAttribute('fill', d.c[i]); e.setAttribute('fill-rule', 'evenodd'); s.append(e); }); return s;
  }
  const TX = {
    pt: { title: 'Minha conta', enter: 'Entrar ou criar conta', sub: 'Guarde seus ajustes', again: 'Entrar de novo', edit: 'Trocar nome', ph: 'Seu nome', hello: 'Bem-vindo de volta', figure: 'Trocar figura', mine: 'Usar a letra do e-mail', none: 'Arroba' },
    en: { title: 'My account', enter: 'Sign in or sign up', sub: 'Keep your settings safe', again: 'Sign in again', edit: 'Change name', ph: 'Your name', hello: 'Welcome back', figure: 'Change picture', mine: 'Use my email letter', none: 'At sign' },
  };
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; if (tag === 'button') e.type = 'button'; return e; };
  // Own balloon, never the Windows one: rest the mouse for 0.5 s or reach the button with the keyboard. text() returning '' shows nothing.
  let tip = null, tipAt = null, tipTimer = 0;
  function noTip() { clearTimeout(tipTimer); tipAt = null; if (tip) { tip.remove(); tip = null; } }
  function balloon(b, text) {
    const show = () => {
      const v = b.isConnected && text(); noTip(); if (!v) return; tipAt = b; tip = el('div', 'conta-dica', v); tip.popover = 'manual'; tip.setAttribute('role', 'tooltip'); document.body.append(tip); tip.showPopover();
      const r = b.getBoundingClientRect(), t = tip.getBoundingClientRect(), up = r.top - t.height - 8; tip.style.left = Math.round(Math.max(8, Math.min(r.left + r.width / 2 - t.width / 2, innerWidth - t.width - 8))) + 'px'; tip.style.top = Math.round(up >= 8 ? up : r.bottom + 8) + 'px';
    };
    const soon = (ms) => { clearTimeout(tipTimer); tipTimer = setTimeout(show, ms); };
    for (const n of ['pointerenter', 'pointermove']) b.addEventListener(n, (e) => { if (tipAt !== b && !e.buttons && e.pointerType !== 'touch') soon(500); }); b.addEventListener('focus', () => { if (b.matches(':focus-visible')) soon(700); });
    for (const n of ['pointerleave', 'pointerdown', 'blur', 'keydown']) b.addEventListener(n, noTip);
  }
  const cut = (e) => !e.offsetWidth || e.scrollWidth > e.clientWidth; // hidden (narrow window) or cut short
  function cartaoConta(box, { letras, lang = 'pt', email = '', name = '', pic = '', expired = false, onOpen, onName, onPic }) {
    const t = TX[lang === 'en' ? 'en' : 'pt'], s = { email, name, pic, expired }; let editing = false, hi = 0, drawn = '';
    const open = () => onOpen && onOpen();
    function draw() {
      if (editing) return; // does not erase what is being typed
      const now = JSON.stringify([s.email, s.name, s.pic, s.expired, !!hi]); if (now === drawn && box.firstChild) return; drawn = now; // nothing new: keeps the focus and the open balloon
      noTip(); const c = el('div', 'conta'), w = el('div', 'txt');
      if (!s.email) {
        const b = el('button', 'entrar'), o = el('span', 'vazio'); o.innerHTML = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"><circle cx="12" cy="8.500" r="3.700"/><path d="M5 19.500c.6-3.600 3.400-5.500 7-5.500s6.400 1.900 7 5.500"/></svg>';
        w.append(el('b', '', t.enter), el('small', '', t.sub)); b.setAttribute('aria-label', `${t.enter}. ${t.sub}`); balloon(b, () => (cut(w) ? `${t.enter}. ${t.sub}` : '')); b.onclick = open; b.append(o, w); c.append(b); box.replaceChildren(c); return;
      }
      const f = el('button', 'fig'); balloon(f, () => t.figure); f.setAttribute('aria-label', t.figure); f.setAttribute('aria-haspopup', 'dialog'); f.onclick = () => pick(f); f.append(avatar(letras, s.pic || letraDe(s.email), 32));
      const n = el('button', 'nome', s.name || t.title), m = el('button', 'mail', hi ? t.hello : s.expired ? t.again : s.email); balloon(n, () => t.edit); n.setAttribute('aria-label', `${t.edit}: ${s.name || t.title}`); balloon(m, () => (m.textContent !== s.email || cut(m) ? s.email : '')); m.onclick = open;
      n.onclick = () => edit(w, n); w.append(n, m); if (hi) w.classList.add('ola'); c.append(f, w); box.replaceChildren(c);
    }
    // Picture grid: opens above everything; Esc or a click outside closes it.
    function pick(f) {
      const p = el('div', 'conta-figuras'), g = el('div', 'grade'), own = letraDe(s.email), now = s.pic || own; p.popover = 'auto'; p.setAttribute('role', 'dialog'); p.setAttribute('aria-label', t.figure);
      const choose = async (l) => {
        p.hidePopover(); const old = s.pic, v = l === own ? '' : l; if (v === old) return; s.pic = v; draw(); box.querySelector('.fig')?.focus();
        if (onPic) { let r; try { r = await onPic(v); } catch { r = { error: 'net' }; } if (s.pic === v) { s.pic = r && !r.error ? r.pic : old; draw(); } }
      };
      for (const l of [...'ABCDEFGHIJKLMNOPQRSTUVWXYZ@']) { const b = el('button'); b.setAttribute('aria-label', l === '@' ? t.none : l); b.setAttribute('aria-pressed', String(l === now)); b.append(avatar(letras, l, 32)); b.onclick = () => choose(l); g.append(b); }
      const foot = el('div', 'pe'), m = el('button', '', t.mine), o = el('button', '', t.title); m.disabled = now === own; m.onclick = () => choose(own); o.onclick = () => { p.hidePopover(); open(); }; foot.append(m, o); p.append(g, foot);
      p.addEventListener('toggle', (e) => { if (e.newState === 'closed') p.remove(); }); document.body.append(p); p.showPopover();
      const r = f.getBoundingClientRect(); p.style.left = Math.max(8, Math.min(r.left, innerWidth - p.offsetWidth - 8)) + 'px'; p.style.top = Math.max(8, r.top - p.offsetHeight - 8) + 'px'; g.querySelector('[aria-pressed=true]').focus({ focusVisible: false });
    }
    function edit(w, n) {
      const i = el('input', 'campo'); i.value = s.name; i.placeholder = t.ph; i.maxLength = 120; i.spellcheck = false; i.setAttribute('aria-label', t.ph); editing = true; drawn = ''; w.classList.remove('ola'); n.replaceWith(i); i.focus(); i.select();
      const end = async (save, back) => {
        if (!editing) return; editing = false; const old = s.name, v = i.value.trim(); if (save && v !== old) s.name = v; draw(); if (back) box.querySelector('.nome')?.focus();
        if (save && v !== old && onName) { let r; try { r = await onName(v); } catch { r = { error: 'net' }; } if (s.name === v) { s.name = r && !r.error ? r.name : old; draw(); } }
      };
      i.onkeydown = (e) => { if (e.isComposing) return; if (e.key === 'Enter') { e.preventDefault(); end(true, true); } else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); end(false, true); } };
      i.onblur = () => end(true);
    }
    draw();
    return { set(x) { Object.assign(s, x); draw(); }, hello() { if (!s.email || !s.name) return; clearTimeout(hi); hi = setTimeout(() => { hi = 0; draw(); }, 6000); draw(); } };
  }
  const css = `.conta-dica{position:fixed;inset:auto;margin:0;border:0;box-sizing:border-box;width:max-content;max-width:270px;padding:8px 12px;border-radius:12px;corner-shape:superellipse(1.3);background:#38363a;color:rgba(255,255,255,.93);box-shadow:0 0 0 .5px rgba(255,255,255,.1),0 8px 24px rgba(0,0,0,.45);font:400 12px/16px "Segoe UI Variable Text","Segoe UI",system-ui,sans-serif;overflow-wrap:break-word;pointer-events:none}.conta{display:flex;align-items:center;gap:4px;width:100%;color:inherit;font-family:inherit}.conta button{border:0;margin:0;background:none;color:inherit;font:inherit;text-align:left}.conta .fig{padding:4px;border-radius:50%;flex:none}.conta .fig:hover{background:rgba(255,255,255,.12)}.conta .txt{min-width:0;flex:1;display:flex;flex-direction:column}.conta .ola{flex-direction:column-reverse}.conta .nome,.conta .mail,.conta b,.conta small{display:block;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.conta .nome,.conta b{font-size:12.5px;line-height:17px;font-weight:600}.conta .nome{align-self:stretch;padding:2px 6px;border-radius:6px;cursor:text}.conta .nome:hover{background:rgba(255,255,255,.1)}.conta .mail,.conta small{font-size:11px;line-height:15px;color:rgba(255,255,255,.62)}.conta .mail{align-self:flex-start;padding:0 6px}.conta .mail:hover{color:#fff}.conta .campo{box-sizing:border-box;width:100%;height:21px;padding:2px 6px;border:0;border-radius:6px;outline:0;background:rgba(0,0,0,.35);box-shadow:0 0 0 1.5px var(--conta-cor,rgba(255,255,255,.55));color:inherit;font-family:inherit;font-size:12.5px;line-height:17px;font-weight:600;user-select:text}.conta .entrar{display:flex;align-items:center;gap:10px;width:100%;padding:4px;border-radius:12px}.conta .entrar:hover{background:rgba(255,255,255,.07)}.conta .vazio{width:32px;height:32px;flex:none;border-radius:50%;display:grid;place-items:center;background:rgba(255,255,255,.1)}.conta-figuras{position:fixed;inset:auto;margin:0;padding:12px;border:1px solid rgba(255,255,255,.12);border-radius:16px;background:#2a282c;color:#fff;box-shadow:0 12px 36px rgba(0,0,0,.5);font-size:12px;line-height:16px}.conta-figuras button{border:0;margin:0;background:none;color:inherit;font:inherit}.conta-figuras .grade{display:grid;grid-template-columns:repeat(7,40px)}.conta-figuras .grade button{padding:4px;border-radius:50%;width:40px;height:40px}.conta-figuras .grade button:hover{background:rgba(255,255,255,.14)}.conta-figuras .grade [aria-pressed=true]{box-shadow:inset 0 0 0 2px var(--conta-cor,#fff)}.conta-figuras .pe{display:flex;justify-content:space-between;margin-top:8px;padding-top:8px;border-top:1px solid rgba(255,255,255,.1)}.conta-figuras .pe button{padding:6px 8px;border-radius:8px}.conta-figuras .pe button:hover:not(:disabled){background:rgba(255,255,255,.1)}.conta-figuras .pe button:disabled{opacity:.45}.so-icone .conta{justify-content:center}.so-icone .conta .txt{display:none}.so-icone .conta .entrar{width:auto;padding:0}`;
  const api = { cartaoConta, avatar, letraDe, css };
  if (typeof module === 'object' && module.exports) module.exports = api; if (root.document) root.contaCartao = api;
})(typeof window === 'object' ? window : globalThis);
