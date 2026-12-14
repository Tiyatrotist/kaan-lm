const api = "http://127.0.0.1:" + (new URLSearchParams(location.search).get("api") || "8750");
const alan = document.getElementById("a"), kutu = document.getElementById("t"), form = document.getElementById("f"), gonder = document.getElementById("g");
let gecmis = [];

function balon(metin, sinif) {
  const d = document.createElement("div");
  d.className = "m " + sinif;
  d.textContent = metin;               // model çıktısı yalnız textContent ile yazılır
  alan.appendChild(d);
  alan.scrollTop = alan.scrollHeight;
  return d;
}

document.getElementById("yeni").onclick = () => { gecmis = []; alan.replaceChildren(); balon("Merhaba. Ne sormak istersin?", "h"); };
kutu.addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); form.requestSubmit(); } });

form.onsubmit = async e => {
  e.preventDefault();
  const metin = kutu.value.trim();
  if (!metin) return;
  kutu.value = "";
  gonder.disabled = true;
  balon(metin, "s");
  gecmis.push({ rol: "kullanici", icerik: metin });
  const bekle = balon("…", "k");
  try {
    const r = await fetch(api + "/v1/sohbet", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ mesajlar: gecmis }) });
    const j = await r.json();
    const cevap = j.cevap || (j.hata && j.hata.mesaj) || "Cevap alınamadı.";
    bekle.textContent = cevap;
    gecmis.push({ rol: "asistan", icerik: cevap });
  } catch (_) {
    bekle.textContent = "Sunucuya ulaşılamadı. baslat.py çalışıyor mu?";
    gecmis.pop();
  }
  gonder.disabled = false;
  kutu.focus();
};
