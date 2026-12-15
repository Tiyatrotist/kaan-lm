// Kaan → Alfabe Studio geçişi: kapı oturumuyla tek kullanımlık kod al, Studio'ya kodla git (çerez alan adları arasında paylaşılmaz).
(() => {
  const yaz = (m, girisLazim) => {
    document.getElementById('durum').textContent = m;
    document.getElementById('halka').hidden = true;
    const a = document.getElementById('geri');
    if (girisLazim) a.textContent = 'Kaan’a giriş yap';
    a.hidden = false;
  };
  fetch('/v1/studio/gecis', { method: 'POST', credentials: 'same-origin', cache: 'no-store' })
    .then(async (r) => {
      const g = await r.json().catch(() => ({}));
      if (r.ok && g.kod) location.replace('https://alfabe.tiyatrotist.com.tr/studio?kod=' + encodeURIComponent(g.kod));
      else if (r.status === 401) yaz('Studio için önce Kaan’a giriş yapmalısın.', true);
      else if (r.status === 404) yaz('Studio henüz açılmadı.');
      else yaz(g?.hata?.mesaj || 'Studio açılamadı. Biraz sonra yeniden dene.');
    })
    .catch(() => yaz('Bağlantı koptu. Biraz sonra yeniden dene.'));
})();
