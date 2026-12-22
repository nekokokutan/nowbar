// 7ZONE installer screens. The same file in every app: it only shows and asks.
// The app's own installer does the work, through a bridge ("api"):
//   info()                -> { screen: 'install' | 'manage' | 'uninstall', version, installed, lang, newer, target, have }
//                            target: where After Effects is ('' = not found); have: names of the parts already installed
//   isOpen()              -> true while the app (or After Effects) is open
//   run(action, options)     action: 'install' | 'repair' | 'clean' | 'uninstall' | 'download'; options: { data, lang, picks }
//   extra()                  the small link of the install screen, or "Choose folder"
//   cancel()                 stops the download of a new version
//   close(), minimize()
// The bridge reports back with setup.state({ step, pct }) and setup.finish('' or an error code).
const SETUP_TEXT = {
  pt: {
    pick: 'Escolha o idioma', next: 'Continuar', install: 'Instalar', back: 'Voltar', cancel: 'Cancelar', close: 'Fechar', min: 'Minimizar', other: 'English', retry: 'Tentar de novo',
    have: '{O} {p} está instalado', haveMany: '{O} {p} estão instalados', haveNot: '{O} {p} não está mais instalado', ver: 'Versão {i}', verNew: 'Versão {i}. Este instalador tem a {v}.',
    repair: 'Reparar', update: 'Atualizar para a {v}', older: 'Voltar para a {v}', repairD: 'Coloca os arquivos de novo. Seus ajustes ficam.', updateD: 'Troca os arquivos. Seus ajustes ficam.',
    clean: 'Instalação limpa', cleanD: 'Apaga seus ajustes e instala do zero.', un: 'Desinstalar', unD: 'Tira {o} {p} deste PC.',
    cleanT: 'Apagar e instalar do zero?', unT: 'Desinstalar {o} {p}?', noUndo: 'Não dá para desfazer.', goes: 'O que sai', stays: 'O que fica', program: 'O programa e os atalhos', startup: 'O início com o Windows', cleanGo: 'Apagar e instalar',
    openT: 'O {h} está aberto', openClose: 'Ele vai fechar para continuar.', openAsk: 'Salve o que estiver fazendo e feche o {h}. Depois, continue por aqui.', closeGo: 'Fechar e continuar', closed: 'Já fechei',
    wInstall: 'Instalando {o} {p}', wRepair: 'Reparando {o} {p}', wUpdate: 'Atualizando {o} {p}', wUn: 'Desinstalando {o} {p}', wDown: 'Baixando a versão {n}', wDown0: 'Baixando o instalador',
    sClose: 'Fechando o app', sCopy: 'Copiando os arquivos', sErase: 'Apagando os ajustes', sRemove: 'Removendo os arquivos', sDown: 'O instalador novo abre sozinho', sCheck: 'Conferindo a assinatura',
    dInstall: '{P} instalado{s}', dRepair: '{P} reparado{s}', dUpdate: '{P} atualizado{s}', dGone: '{P} desinstalado{s}', leaves: 'Vai sair', opening: 'Abrindo…', kept: 'Seus ajustes ficaram guardados.', wiped: 'Seus ajustes foram apagados.',
    newT: 'Saiu a versão {n}', newD: 'Este instalador tem a {v}.', newGo: 'Baixar a {n}', newNo: 'Usar a {v}',
    fail: 'Não deu certo', eOpen: 'O {h} não fechou. Feche e tente de novo.', eLive: 'Você está ao vivo ou gravando. Tente de novo quando terminar.', eBusy: 'Outro programa está usando um dos arquivos. Feche os outros programas e tente de novo.', eDisk: 'Falta espaço no disco. Libere um pouco e tente de novo.', eNet: 'O download parou. Confira a internet e tente de novo.', eSign: 'O arquivo baixado não é o nosso, então ele foi apagado. Nada mudou no seu PC.', eOther: 'Nada mudou no seu PC. Baixe o instalador de novo e tente mais uma vez.',
  },
  en: {
    pick: 'Choose your language', next: 'Continue', install: 'Install', back: 'Back', cancel: 'Cancel', close: 'Close', min: 'Minimize', other: 'Português', retry: 'Try again',
    have: '{P} is installed', haveMany: '{P} are installed', haveNot: '{P} is no longer installed', ver: 'Version {i}', verNew: 'Version {i}. This installer has {v}.',
    repair: 'Repair', update: 'Update to {v}', older: 'Go back to {v}', repairD: 'Puts the files back. Your settings stay.', updateD: 'Replaces the files. Your settings stay.',
    clean: 'Clean install', cleanD: 'Deletes your settings and starts over.', un: 'Uninstall', unD: 'Removes {p} from this PC.',
    cleanT: 'Delete and start over?', unT: 'Uninstall {p}?', noUndo: 'This can’t be undone.', goes: 'What goes', stays: 'What stays', program: 'The program and shortcuts', startup: 'Starting with Windows', cleanGo: 'Delete and install',
    openT: '{h} is open', openClose: 'It will close to continue.', openAsk: 'Save your work and close {h}. Then continue here.', closeGo: 'Close and continue', closed: 'I closed it',
    wInstall: 'Installing {p}', wRepair: 'Repairing {p}', wUpdate: 'Updating {p}', wUn: 'Uninstalling {p}', wDown: 'Downloading version {n}', wDown0: 'Downloading the installer',
    sClose: 'Closing the app', sCopy: 'Copying files', sErase: 'Deleting settings', sRemove: 'Removing files', sDown: 'The new installer opens by itself', sCheck: 'Checking the signature',
    dInstall: '{P} installed', dRepair: '{P} repaired', dUpdate: '{P} updated', dGone: '{P} uninstalled', leaves: 'Will be removed', opening: 'Opening…', kept: 'Your settings were kept.', wiped: 'Your settings were deleted.',
    newT: 'Version {n} is out', newD: 'This installer has {v}.', newGo: 'Download {n}', newNo: 'Use {v}',
    fail: 'That didn’t work', eOpen: '{h} didn’t close. Close it and try again.', eLive: 'You are live or recording. Try again when you finish.', eBusy: 'Another program is using one of the files. Close your other programs and try again.', eDisk: 'The disk is full. Free some space and try again.', eNet: 'The download stopped. Check your internet and try again.', eSign: 'The downloaded file isn’t ours, so it was deleted. Nothing changed on your PC.', eOther: 'Nothing changed on your PC. Download the installer again and retry.',
  },
};
const SETUP_ICON = {
  min: '<svg viewBox="0 0 12 12"><path d="M1.5 6h9"/></svg>',
  close: '<svg viewBox="0 0 12 12"><path d="M2 2l8 8M10 2l-8 8"/></svg>',
  go: '<svg class="go" viewBox="0 0 12 12"><path d="M4.5 2l4 4-4 4"/></svg>',
  ok: '<svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.500"/></svg>',
  repair: '<svg viewBox="0 0 24 24"><path d="M4.5 12a7.5 7.5 0 0 1 13-5.1L20 9.5M20 4.5v5h-5M19.5 12a7.5 7.5 0 0 1-13 5.1L4 14.5M4 19.5v-5h5"/></svg>',
  clean: '<svg viewBox="0 0 24 24"><path d="M12 3.5l1.7 4.8 4.8 1.7-4.8 1.7L12 16.5l-1.7-4.8L5.5 10l4.8-1.7L12 3.5ZM18.5 15.5l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8.8-2.2Z"/></svg>',
  un: '<svg viewBox="0 0 24 24"><path d="M5 7h14M10 7V4.5h4V7M7 7l.8 12.5h8.4L17 7M10.5 10.5v5.5M13.5 10.5v5.5"/></svg>',
};

class Setup {
  constructor(root, app, icon, api) {
    Object.assign(this, { root, app, icon, api, L: 'pt', here: '', act: '', wipe: false, error: '', prog: {} });
    this.off = new Set((app.picks || []).filter((p) => !p[1]).map((p) => p[0]));
    root.classList.add('setup');
    const c = app.color;
    for (const [k, v] of [['acc', c.acc], ['acc-hi', c.hi], ['on-acc', c.on], ['tint', c.tint], ['ring', c.ring]]) root.style.setProperty('--' + k, v);
    root.onclick = (e) => { const b = e.target.closest('[data-do]'); if (b) this.click(b.dataset.do, b); };
    root.onchange = (e) => { if (e.target.matches('.switch')) { this.wipe = e.target.checked; this.draw(); this.focus('.switch'); } };
    root.onkeydown = (e) => this.key(e);
  }

  async start() {
    this.I = await this.api.info();
    this.L = this.I.lang === 'pt' ? 'pt' : 'en';
    if (this.I.screen === 'uninstall') { this.act = 'uninstall'; this.go('confirm'); }
    else if (this.I.screen === 'manage') this.go(this.I.newer ? 'newer' : 'manage');
    else this.go('lang');
  }

  // ---- text
  own(k) { return this.app[this.L][k]; }
  t(k) {
    const o = this.own('o') || 'o', p = this.own('p') || this.app.name, up = (s) => s[0].toUpperCase() + s.slice(1);
    const v = { o, O: up(o), p, P: up(p), s: this.own('plural') ? 's' : '', h: this.app.host || this.app.name, i: this.I.installed, v: this.I.version, n: this.I.newer, ae: this.I.target || 'After Effects' };
    return (SETUP_TEXT[this.L][k] ?? this.own(k) ?? '').replace(/\{(\w+)\}/g, (m, x) => v[x] ?? '');
  }
  // 1 = this installer is newer than what is installed, -1 = older, 0 = the same (or not installed)
  compare() {
    if (!this.I.installed) return 0;
    const a = this.I.version.split('.'), b = this.I.installed.split('.');
    for (let i = 0; i < 3; i++) { const d = (+a[i] || 0) - (+b[i] || 0); if (d) return Math.sign(d); }
    return 0;
  }

  // ---- screens
  focus(sel) { const e = this.root.querySelector(sel); if (e && !this.root.classList.contains('still')) e.focus({ focusVisible: false, preventScroll: true }); }
  go(s) { this.here = s; this.draw(); this.focus('[data-focus]'); } // where something is deleted, the focus starts on Cancel
  draw() {
    const same = this.drawn === this.here, busy = this.here === 'work';
    this.drawn = this.here;
    this.root.lang = this.L === 'pt' ? 'pt-BR' : 'en';
    this.root.innerHTML = `<div class="bar"><button data-do="min" title="${this.t('min')}" aria-label="${this.t('min')}">${SETUP_ICON.min}</button>`
      + `<button class="x" data-do="close" title="${this.t('close')}" aria-label="${this.t('close')}" ${busy ? 'disabled' : ''}>${SETUP_ICON.close}</button></div>` + this[this.here]();
    const bar = this.root.querySelector('.track:not(.wait) i'); // set here and not in the markup, so a strict CSP allows it
    if (bar) bar.style.width = this.prog.pct + '%';
    if (same) this.root.querySelector('.page').classList.add('same');
  }
  btn(k, act, cls = '', focus = false) { return `<button class="btn ${cls}" data-do="${act}" ${focus ? 'data-focus' : ''}>${this.t(k)}</button>`; }
  list(a) { return a.map((x) => `<li>${x}</li>`).join(''); }
  logo() { return `<img class="logo" src="${this.icon}" alt="">`; }
  beta() { return this.app.beta ? '<span class="beta">beta</span>' : ''; }
  mid(title, text, buttons, attr = '') { return `<div class="page mid" ${attr}>${this.logo()}<h1>${title}</h1>${text}${buttons}</div>`; }

  lang() {
    const opts = [['pt', 'Português'], ['en', 'English']].map(([l, n]) => { const on = l === this.L; return `<button class="card" role="radio" lang="${l}" aria-checked="${on}" tabindex="${on ? 0 : -1}" data-do="pick-${l}" ${on ? 'data-focus' : ''}><b>${n}</b>${SETUP_ICON.ok}</button>`; });
    return this.mid(this.t('pick'), `<div class="langs" role="radiogroup" aria-label="${this.t('pick')}">${opts.join('')}</div>`, this.btn('next', 'next', 'main big near'));
  }
  install() {
    const extra = this.own('extra') ? `<div class="foot"><button class="link" data-do="extra">${this.own('extra')}</button></div>` : '';
    return this.mid((this.own('name') || this.app.name) + this.beta(), `<p>${this.own('what')}</p>`, this.btn(this.app.picks ? 'next' : 'install', 'install', 'main big', true) + extra);
  }
  // "Repair" of an app with parts (keep): the installed ones come checked, and what is unchecked leaves
  picks() {
    const keep = this.act === 'repair', gone = !keep && this.I.target === '', all = this.app.picks.map((p, i) => [p[0], i, p[2]]).filter((p) => !(keep && p[2]));
    const some = all.some(([p]) => !this.off.has(p)), none = this.own('pickNone'), go = keep ? this.repairKey() : 'install';
    const text = ([p, i]) => keep && this.off.has(p) && this.I.have.includes(p) ? `<small class="out">${this.t('leaves')}</small>` : `<small>${this.own('picks')[i]}</small>`;
    const cards = all.map(([p, i]) => `<button class="card" role="checkbox" aria-checked="${!this.off.has(p)}" data-do="toggle" data-pick="${p}"><span class="box">${SETUP_ICON.ok}</span><span><b>${p}</b>${text([p, i])}</span></button>`);
    return `<div class="page"><h1>${this.t('pickT')}</h1><p>${this.t(keep ? 'keepD' : gone ? 'pickNo' : 'pickD')}</p><div class="picks">${cards.join('')}</div><div class="foot">${this.own('folder') && !keep ? `<button class="link" data-do="extra">${this.own('folder')}</button>` : ''}`
      + `${this.btn('back', 'back')}<button class="btn main" data-do="picked" data-focus ${(some || none) && !gone ? '' : 'disabled'}>${some || !none ? this.t(go) : none}</button></div></div>`;
  }
  repairKey() { return ['repair', 'update', 'older'].at(this.compare()); }
  manage() {
    const c = this.compare();
    const card = (k, d, act, icon, cls = '') => `<button class="card ${cls}" data-do="${act}" ${cls ? 'data-focus' : ''}>${SETUP_ICON[icon]}<span><b>${this.t(k)}</b><small>${this.t(d)}</small></span>${SETUP_ICON.go}</button>`;
    return `<div class="page"><div class="head">${this.logo()}<div><h1>${this.t(this.own('plural') ? 'haveMany' : 'have')}${this.beta()}</h1><p>${this.t(c ? 'verNew' : 'ver')}</p></div></div>`
      + card(this.repairKey(), c ? 'updateD' : 'repairD', 'repair', 'repair', 'first') + card('clean', 'cleanD', 'clean', 'clean') + card('un', 'unD', 'uninstall', 'un')
      + `<div class="foot"><button class="link" data-do="lang">${this.t('other')}</button></div></div>`;
  }
  confirm() {
    const un = this.act === 'uninstall', wipe = this.wipe || !un, data = this.own('data'), files = this.own('files'), start = this.app.startup ? [this.t('startup')] : [];
    const goes = [...(un ? [this.own('program') || this.t('program')] : []), ...(wipe ? data : []), ...start], stays = [...(wipe ? [] : data), ...files];
    return `<div class="page"><h1>${this.t(un ? 'unT' : 'cleanT')}</h1><p>${wipe ? this.t('noUndo') : this.own('gone') || this.t('unD')}</p>`
      + `<div class="card lists"><div><b>${this.t('goes')}</b><ul>${this.list(goes)}</ul></div><div><b>${this.t('stays')}</b><ul>${this.list(stays)}</ul></div></div>`
      + (un ? `<label class="card"><span>${this.own('also')}</span><input type="checkbox" role="switch" class="switch" ${this.wipe ? 'checked' : ''}></label>` : '')
      + (wipe && this.own('shared') ? `<p class="note">${this.own('shared')}</p>` : '')
      + `<div class="foot">${this.btn('cancel', 'cancel', '', true)}${this.btn(un ? 'un' : 'cleanGo', 'yes', 'red')}</div></div>`;
  }
  open() { const c = this.app.close; return this.mid(this.t('openT'), `<p>${this.t(c ? 'openClose' : 'openAsk')}</p>`, `<div class="row">${this.btn('cancel', 'cancel', 'big')}${this.btn(c ? 'closeGo' : 'closed', 'closed', 'main big', true)}</div>`); }
  newer() { return this.mid(this.t('newT'), `<p>${this.t('newD')}</p>`, `<div class="row">${this.btn('newNo', 'keep', 'big')}${this.btn('newGo', 'download', 'main big', true)}</div>`); }
  work() {
    const { step, pct } = this.prog, known = pct >= 0, k = { install: 'wInstall', clean: 'wInstall', uninstall: 'wUn', download: 'wDown' }[this.act] || (this.compare() ? 'wUpdate' : 'wRepair');
    return this.mid(this.t(k), `<div class="track ${known ? '' : 'wait'}"><i></i></div><p class="step">${step ? this.t('s' + step) : ''}${known ? ` ${Math.round(pct)}%` : ''}</p>`, this.act === 'download' ? this.btn('cancel', 'cancel', 'big') : '', 'role="status"');
  }
  done() {
    const un = this.act === 'uninstall', next = !un && ((this.act === 'repair' && this.own('again')) || this.own('next')), k = un ? 'dGone' : this.act === 'repair' ? (this.compare() ? 'dUpdate' : 'dRepair') : 'dInstall';
    const text = next ? `<ol class="card">${this.list(next)}</ol>` : `<p>${this.t(!un ? 'opening' : this.wipe ? 'wiped' : 'kept')}</p>`;
    return this.mid(this.t(k), text, un || next ? this.btn('close', 'close', 'main big', true) : '');
  }
  fail() { return this.mid(this.t('fail'), `<p>${this.t('e' + this.error) || this.t('eOther')}</p>`, `<div class="row">${this.btn('close', 'close', 'big')}${this.btn('retry', 'retry', 'main big', true)}</div>`, 'role="alert"'); }

  // ---- actions
  home() { return this.I.screen === 'manage' ? 'manage' : 'install'; }
  click(d, el) {
    if (d === 'min') return this.api.minimize();
    if (d === 'close') return this.here !== 'work' && this.api.close();
    if (d === 'extra') return this.api.extra();
    if (d.startsWith('pick-')) { this.L = d.slice(5); return this.go('lang'); }
    if (d === 'lang') { this.L = this.L === 'pt' ? 'en' : 'pt'; return this.go('manage'); }
    if (d === 'next') return this.go(this.I.newer ? 'newer' : 'install');
    if (d === 'keep') { this.I.newer = ''; return this.go(this.home()); }
    if (d === 'toggle') { const p = el.dataset.pick; if (!this.off.delete(p)) this.off.add(p); this.draw(); return this.focus(`[data-pick="${p}"]`); }
    if (d === 'back') return this.go(this.home());
    if (d === 'install' && this.app.picks) { this.act = d; return this.go('picks'); }
    if (d === 'clean' || d === 'uninstall') { this.act = d; this.wipe = false; return this.go('confirm'); }
    if (d === 'cancel' && this.here === 'work') { this.api.cancel(); return this.go('newer'); }
    if (d === 'cancel') return this.I.screen === 'uninstall' ? this.api.close() : this.go(this.home());
    if (d === 'repair' && this.app.keep) { this.act = d; this.off = new Set(this.app.picks.map((p) => p[0]).filter((p) => !this.I.have.includes(p))); return this.go('picks'); }
    if (d === 'install') this.act = 'install';
    if (d === 'repair' || d === 'download') this.act = d;
    return this.run(d === 'closed');
  }
  // "Close and continue" goes on, and the installer closes the app. "I closed it" checks again.
  async run(answered) {
    if (this.act !== 'download' && !(answered && this.app.close) && await this.api.isOpen()) return this.go('open');
    this.prog = {}; this.go('work');
    const fresh = this.act === 'install' || this.act === 'clean'; // repairing and updating keep the app's own language
    this.api.run(this.act, { data: this.wipe || this.act === 'clean', lang: fresh ? this.L : '', picks: (this.app.picks || []).map((p) => p[0]).filter((p) => !this.off.has(p)) });
  }
  state(p) { this.prog = p; if (this.here === 'work') this.draw(); }
  finish(error) { if (this.here !== 'work') return; this.error = error; this.go(error ? 'fail' : 'done'); }
  key(e) {
    if (this.here === 'lang' && e.key.startsWith('Arrow')) { e.preventDefault(); this.click('pick-' + (this.L === 'pt' ? 'en' : 'pt')); }
    else if (this.here === 'lang' && e.key === 'Enter' && !e.target.closest('.bar')) { e.preventDefault(); if (!e.repeat) this.click('next'); }
    else if (e.key === 'Escape' && (this.here === 'confirm' || this.here === 'open')) this.click('cancel');
  }
}
