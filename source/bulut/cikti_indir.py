"""Kaggle kernel çıktısını AKIŞLA indirir: `kaggle kernels output` dosyayı önce tümüyle belleğe alıyor
(`out.write(response.content)`) → 537M'nin 3.3 GB son.pt'si 7 GB'lık sunucuda OOM (2026-10-24).
Anahtarlar için kaggle.sh üzerinden çalışır: `bulut/kaggle.sh --py bulut/cikti_indir.py <sahip/slug> <hedef klasör>`."""
import sys
import time
from pathlib import Path

import requests
from kaggle.api.kaggle_api_extended import ApiListKernelSessionOutputRequest, KaggleApi


def main(kernel: str, hedef: Path) -> None:
    sahip, slug = kernel.split("/")
    api = KaggleApi()
    api.authenticate()
    dosyalar, sayfa = [], None
    with api.build_kaggle_client() as k:
        while True:
            istek = ApiListKernelSessionOutputRequest()
            istek.user_name, istek.kernel_slug = sahip, slug
            if sayfa:
                istek.page_token = sayfa
            yanit = k.kernels.kernels_api_client.list_kernel_session_output(istek)
            dosyalar += yanit.files or []
            sayfa = yanit.next_page_token
            if not sayfa:
                break
    for f in dosyalar:
        yol = hedef / f.file_name
        yol.parent.mkdir(parents=True, exist_ok=True)
        gecici = yol.with_suffix(yol.suffix + ".part")
        gecici.unlink(missing_ok=True)
        for deneme in range(6):   # 2026-10-29: 3.2 GB'ın 1.9'unda bağlantı koptu → kaldığı yerden sürdür
            try:
                var = gecici.stat().st_size if gecici.exists() else 0
                with requests.get(f.url, stream=True, timeout=120, headers={"Range": f"bytes={var}-"} if var else {}) as r:
                    r.raise_for_status()
                    with open(gecici, "ab" if r.status_code == 206 else "wb") as g:
                        for parca in r.iter_content(1 << 20):
                            g.write(parca)
                break
            except requests.RequestException as e:
                print(f"{f.file_name}: deneme {deneme + 1} koptu ({e.__class__.__name__}), sürdürülüyor", flush=True)
                time.sleep(30)
        else:
            sys.exit(f"{f.file_name}: 6 denemede inmedi")
        gecici.replace(yol)   # yarım dosya son.pt adını almasın
        print(f"{f.file_name}: {yol.stat().st_size:,} bayt", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
