// Alfabe iç sayfaları (iletişim, marka kiti, gizlilik, 404): taş imzalar ve "metni kopyala". Veri toplamaz, ağ isteği yapmaz.
import { tasYazisi } from '../js/harfler.js?v=20261207174954';

const $ = (id) => document.getElementById(id);
$('imza')?.append(tasYazisi('alfabe', { palet: 'bor', canli: false, rol: '' }));
$('alt_imza')?.append(tasYazisi('alfabe', { palet: 'bor', canli: false, rol: '' }));
$('yok_harf')?.append(tasYazisi('?', { palet: 'bor', kayma: true, rol: '' }));

document.querySelectorAll('.kopya').forEach((d) => {
  const ilk = d.textContent;
  d.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText($(d.dataset.hedef).textContent.trim());
      d.textContent = 'Kopyalandı';
    } catch {
      d.textContent = 'Kopyalanamadı; metni seçip kopyalayın';
    }
    setTimeout(() => { d.textContent = ilk; }, 2200);
  });
});
