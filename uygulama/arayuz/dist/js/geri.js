// Android geri tuşu / tarayıcı geri hareketi (kullanıcı isteği 2026-11-13: "geri tuşu uygulamadan atmasın, sayfalarda geri gitsin").
// - <dialog>lar (Ayarlar, Yenilikler, izinler) geri tuşunu tarayıcıdan zaten alır (CloseWatcher; Ayarlar önce alt sayfadan döner).
// - Diğer katmanlar (çekmece, ⋯ menüleri, tanışma ve giriş adımları) geriyleKapat() ile kaydolur: geçmişe kayıt eklemez, ölü basış olmaz.
// - Sohbetler arası geçiş ana.js'te history.pushState({sohbet}) ile; geri bir önceki sohbete döner, en baştaysa uygulamadan çıkılır.
// CloseWatcher yoksa (eski tarayıcı / masaüstü) sessizce hiçbir şey yapmaz; Esc ve düğmeler yine çalışır.
export function geriyleKapat(kapat) {
  if (typeof CloseWatcher !== 'function') return { bitir() {} };
  let w;
  try { w = new CloseWatcher(); } catch { return { bitir() {} }; }
  let bitti = false;
  w.onclose = () => { if (!bitti) { bitti = true; kapat(); } };
  return { bitir() { if (!bitti) { bitti = true; w.destroy(); } } };
}
