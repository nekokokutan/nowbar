// App page: draws the corner in <div id="conta"> and follows what changes. Needs cartao.js first.
(async () => {
  const box = document.getElementById('conta'), st = document.createElement('style'); st.textContent = contaCartao.css; document.head.append(st);
  let c = null, was = '';
  const draw = (s) => { if (was !== s.lang) { was = s.lang; c = contaCartao.cartaoConta(box, { letras, ...s, onOpen: () => contaCanto.call('open'), onName: (t) => contaCanto.call('name', t), onPic: (p) => contaCanto.call('pic', p) }); } else c.set({ email: s.email, name: s.name, pic: s.pic, expired: s.expired }); if (s.hello) c.hello(); };
  const { letras, ...first } = await contaCanto.call('get').catch(() => ({})); if (!letras) { box.hidden = true; return; } // app without the account turned on
  draw(first); contaCanto.on(draw);
})();
