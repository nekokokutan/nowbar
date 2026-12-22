// Nowbar's page: the bridge the account corner uses, the "Account" card in Advanced and the question about which settings to use.
// Only in Nowbar's own window. In a browser the corner stays hidden.
(() => {
  const box = document.getElementById('conta'), hear = {};
  const up = new Promise((ok) => (window.pywebview?.api?.account ? ok() : addEventListener('pywebviewready', ok, { once: true })));
  const call = (name, arg = null) => up.then(() => pywebview.api.account(name, arg));
  window.conta7 = { push: (channel, value) => hear[channel]?.(value) };
  window.contaCanto = { call: (n, a) => call(n, a).then((r) => { if (r?.error === 'off') throw new Error('off'); return r; }), on: (fn) => (hear.canto = fn) };
  hear.recarregar = () => location.reload();

  const TX = {
    pt: { h: 'Conta', copy: 'Cópia dos ajustes', same: 'Salva na conta', saving: 'Salvando…', later: 'Sem conexão. A Nowbar tenta de novo sozinha.', update: 'A cópia é de uma versão mais nova. Atualize a Nowbar.', wait: 'Escolha qual usar', pick: 'Escolher', again: 'Tentar agora',
      arriveT: 'Trazer seus ajustes?', arriveP: 'Sua conta tem os perfis e ajustes da Nowbar.', bring: 'Trazer', chooseT: 'Quais ajustes usar?', chooseP: 'Os deste PC e os da conta estão diferentes. Os que você não escolher são substituídos.', theirs: 'Usar os da conta', mine: 'Usar os deste PC', no: 'Agora não' },
    en: { h: 'Account', copy: 'Settings copy', same: 'Saved to your account', saving: 'Saving…', later: 'No connection. Nowbar will try again by itself.', update: 'The copy is from a newer version. Update Nowbar.', wait: 'Choose which one to use', pick: 'Choose', again: 'Try now',
      arriveT: 'Bring your settings?', arriveP: 'Your account has your Nowbar profiles and settings.', bring: 'Bring them', chooseT: 'Which settings should Nowbar use?', chooseP: 'This PC and your account have different settings. The ones you don’t choose are replaced.', theirs: 'Use my account’s', mine: 'Use this PC’s', no: 'Not now' },
  };
  const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
  let v = null, asked = false, dlg = null;
  const head = el('h2', { hidden: true }), card = el('div', { className: 'card', hidden: true }); document.querySelector('.pane[data-pane="avancado"] .card').after(head, card);
  const t = () => TX[v?.lang === 'en' ? 'en' : 'pt'], waiting = () => v.step === 'choose' || v.step === 'arrive';
  async function answer(keep) { dlg.close(); if (keep !== 'no') draw(await call('copia-escolher', keep)); }
  function ask() {
    const x = t(), arrive = v.step === 'arrive'; if (!dlg) document.body.append(dlg = el('dialog', { id: 'contaAsk' })); dlg.setAttribute('aria-labelledby', 'contaAskT');
    const acts = arrive ? [['no', x.no], ['there', x.bring, 1]] : [['no', x.no, 0, 1], ['here', x.mine], ['there', x.theirs]];
    dlg.replaceChildren(el('div', { className: 'sheet' }, el('h3', { id: 'contaAskT', textContent: arrive ? x.arriveT : x.chooseT }), el('p', { textContent: arrive ? x.arriveP : x.chooseP }),
      el('div', { className: 'foot' }, ...acts.map(([k, text, main, left]) => el('button', { type: 'button', className: `btn${main ? ' main' : ''}${left ? ' left' : ''}`, textContent: text, onclick: () => answer(k) })))));
    if (!dlg.open) dlg.showModal();
  }
  function draw(s) {
    if (!s || s.error) return; v = s; const x = t(); head.hidden = card.hidden = v.step === 'off';
    head.textContent = x.h; const b = waiting() ? [x.pick, ask] : v.step === 'later' ? [x.again, async () => draw(await call('copia-tentar'))] : null;
    card.replaceChildren(el('div', { className: 'row' }, el('div', { className: 'g' }, el('span', { textContent: x.copy }), el('div', { className: 'd', textContent: waiting() ? x.wait : x[v.step] || '' })), ...(b ? [el('button', { type: 'button', className: 'btn', textContent: b[0], onclick: b[1] })] : [])));
    if (!waiting()) { asked = false; if (dlg?.open) dlg.close(); } else if (!asked && ![...document.querySelectorAll('dialog')].some((d) => d.open)) { asked = true; ask(); }
  }
  hear.copia = draw; up.then(() => call('copia')).then(draw, () => {});
  document.getElementById('uiLang')?.addEventListener('change', () => setTimeout(async () => { hear.canto?.(await call('get')); draw(await call('copia')); }, 600));
  if (!new URLSearchParams(location.search).has('w')) box.hidden = true;
})();
