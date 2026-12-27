"""Yeni bir çalışma kopyasında yalnız eğitim dosyalarını hazırla."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import numpy as np
from sklearn.model_selection import StratifiedKFold

from experiment import digest, require, write_json
from ortak_ayrim import DATA, ROOT, SEED, make_split, read_training, sha


def hazirla(csv):
    require(__debug__, "Kontroller için Python'u -O olmadan çalıştırın.")
    require(not DATA.exists(), "data/ortak zaten var. Mevcut ayrım korunuyor.")
    schema = json.loads((ROOT / "docs/train_schema.json").read_text("utf8"))
    bolme = json.loads((ROOT / "docs/bolme.json").read_text("utf8"))
    once = csv.stat()
    egitim, _, bilgi = make_split(csv)
    require(bilgi["train_index_sha256"] == bolme["train_index_sha256"],
            "Eğitim sırası farklı. CSV sürümünü ve satır sırasını kontrol edin.")
    ham, eksik, isaretler = read_training(csv, egitim)
    sonra = csv.stat()
    require((once.st_size, once.st_mtime_ns) == (sonra.st_size, sonra.st_mtime_ns),
            "Hazırlık sırasında CSV değişti.")
    # Arşivi yeniden yazmadan sayımları karşılaştır. Satır sonu biçimi önemli değil.
    require(len(ham) == schema["n"] and eksik == schema["missing"]
            and isaretler == schema["null_tokens"], "Eğitim şeması farklı.")
    katlar = StratifiedKFold(5, shuffle=True, random_state=SEED)
    parcalar = katlar.split(ham, ham.body_type.fillna("Bilinmiyor"))
    bilgi["fold_sha256"] = sha(np.concatenate([v for _, v in parcalar]))
    require(bilgi == bolme, "Ortak ayrım veya katlar farklı.")

    DATA.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=DATA.parent) as gecici:
        dizin = Path(gecici) / "ortak"
        dizin.mkdir()
        dosya = dizin / "train.parquet"
        ham.to_parquet(dosya, index=False)
        bilgi["train_sha256"] = digest(dosya)
        require(bilgi["train_sha256"] == schema["train_sha256"],
                "Eğitim dosyasının imzası farklı. Bağımlılık sürümlerini kontrol edin.")
        write_json(dizin / "split.json", bilgi)
        require(not DATA.exists(), "Mevcut ayrımın üzerine yazılmadı.")
        dizin.rename(DATA)
    print(len(ham), "eğitim ilanı hazır.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="Kaggle sürüm 1 CSV dosyası")
    hazirla(parser.parse_args().csv)
