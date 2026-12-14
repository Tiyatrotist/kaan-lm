"""tmp/kt_hakem_girdi.json -> gzip JSON (2 parça) -> tmp/kt_hakem_girdi_<ad>.json.gz ; sonra: kaggle_is.py --hesap 4 betik ..."""
import gzip, json, sys, pathlib
g = json.loads(pathlib.Path("/srv/apps/kaan/tmp/kt_hakem_girdi.json").read_text())
ad = sys.argv[1]
pathlib.Path(f"/srv/apps/kaan/tmp/kt_hakem_girdi_{ad}.json.gz").write_bytes(gzip.compress(json.dumps({"parcalar": [g[0::2], g[1::2]], "dakika": 100, "batch": 8}, ensure_ascii=False).encode()))
print(len(g))
