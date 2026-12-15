// Google girişinden dönüş: adresin # kısmındaki id_token'ı kapıya verir (POST /v1/oturum/google), sonra Kaan'a döner.
// state, giriş ekranında sessionStorage'a yazılan değerle eşleşmeli (başka sitenin başlattığı girişi kabul etme).
(() => {
  const p = new URLSearchParams(location.hash.slice(1));
  history.replaceState(null, '', location.pathname);   // jeton adreste / geçmişte kalmasın
  let k = {};
  try { k = JSON.parse(sessionStorage.getItem('kaan.google') || '{}'); sessionStorage.removeItem('kaan.google'); } catch { /* boş */ }
  const yaz = (m) => {
    document.getElementById('durum').textContent = m;
    document.getElementById('halka').hidden = true;
    document.getElementById('geri').hidden = false;
  };
  if (p.get('error')) { yaz(p.get('error') === 'access_denied' ? 'Google girişinden vazgeçtin.' : 'Google girişi tamamlanamadı. Yeniden dene.'); return; }
  const jeton = p.get('id_token');
  if (!jeton || !k.durum || p.get('state') !== k.durum) { yaz('Giriş isteği doğrulanamadı. Kaan’a dönüp yeniden dene.'); return; }
  // k.sil: Ayarlar → Hesabımı sil, Google'la yeniden doğrulama (kapı: POST /v1/oturum/sil)
  fetch(k.sil ? '/v1/oturum/sil' : '/v1/oturum/google', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id_token: jeton }), cache: 'no-store' })
    .then(async (r) => {
      const g = await r.json().catch(() => ({}));
      if (r.ok && k.sil) { try { localStorage.clear(); } catch { /* sorun değil */ } location.replace('/#silindi'); }
      else if (r.ok) location.replace(k.bagla ? '/#bagli=google' : '/');
      else yaz(g?.hata?.mesaj || 'Giriş yapılamadı.');
    })
    .catch(() => yaz('Bağlantı koptu. Kaan’a dönüp yeniden dene.'));
})();
