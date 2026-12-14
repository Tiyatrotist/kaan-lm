# Kaan-orta v0.4 ADAY-1 (deneme sürümü; sohbet uygulamasında yayında değildi; 2026-11-27)

537M parametreli Kaan-orta, sohbet ince ayarı SFT-3, 48 bin parçalı tokenizer (data/tokenizer_v2).
- Kaynak checkpoint: `workspaces/kaan-orta-sohbet-3/cikti/cikti/son.pt` — sha256 `9162966af2bf35816d8bb14ee85c72965066997443870e89e5b29b5a3c70ee68`
- Nicemleme: karma int8 (`torch.ao.quantization.quantize_dynamic`, per-channel, qint8, nn.Linear). Bloklar 10, 12, 13, 22 ile gömme/çıkış fp32.
  Ölçülen: ~9,8 tok/sn, val kaybı farkı %1,5 (fp32'ye göre).
- `model.pt` yalnız çıkarım içindir (nicemlenmiş state_dict + `"nicemleme": "karma_int8"` işareti, optimizer yok). Yükleyici
  (`cekirdek.egitim.checkpoint_yukle`) işareti görünce aynı yapıyı kurup yükler; işaret yoksa eski davranış.
- Üretim: `source/hatlar/nicemle_paketle.py son.pt model.pt 10 12 13 22`.
- Sınırlar: Kaan-küçük ile aynı genel uyarılar (olgusal güvenilmezlik); karma_int8 küçük kalite kaybı getirir.
