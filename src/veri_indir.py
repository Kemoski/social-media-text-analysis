"""Sentiment140 veri setini Stanford'un sitesinden indirip data/raw/ klasörüne açar.

Veri boyutu nedeniyle (239 MB) GitHub reposunda yer almaz; bu betik ile indirilir.
Kullanım: python src\\veri_indir.py
"""
import urllib.request
import zipfile

from common import RAW_DIR, RAW_TEST, RAW_TRAIN

ADRES = "https://cs.stanford.edu/people/alecmgo/trainingandtestdata.zip"


def main():
    if RAW_TRAIN.exists() and RAW_TEST.exists():
        print("Veri zaten var:", RAW_DIR)
        return
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    zip_yolu = RAW_DIR / "trainingandtestdata.zip"
    print("İndiriliyor (~81 MB):", ADRES)
    urllib.request.urlretrieve(ADRES, zip_yolu)
    with zipfile.ZipFile(zip_yolu) as z:
        for ad in z.namelist():                       # yalnızca beklenen iki CSV dosyası açılır
            if ad in (RAW_TRAIN.name, RAW_TEST.name):
                z.extract(ad, RAW_DIR)
    zip_yolu.unlink()
    print("Hazır:", RAW_TRAIN, RAW_TEST, sep="\n  ")


if __name__ == "__main__":
    main()
