"""Öğrenci 3 — Spark SQL ile kelime, hashtag, zaman ve kullanıcı bazlı aggregation.

Her analiz sorgular/ klasöründe ayrı bir .sql dosyasıdır. Bu betik hepsini sırayla
çalıştırır ve sonucu aynı isimle reports/tables/<sorgu_adı>.csv olarak kaydeder.
Örnek: sorgular/07_en_sik_hashtagler.sql -> reports/tables/07_en_sik_hashtagler.csv
"""
from common import TABLE_DIR, get_spark, timer
from sql_calistir import sorgu_calistir, tablolari_kaydet

SORGULAR = [
    "01_veri_hacmi",              # Öğrenci 1: kaç tweet, kaç kullanıcı, tarih aralığı
    "02_metin_ozellikleri",       # Öğrenci 1: ortalama uzunluk, mention/hashtag yüzdesi
    "03_temizlik_ornekleri",      # Öğrenci 2: temizlik öncesi / sonrası
    "04_en_sik_kelimeler",        # kelime bazlı
    "05_en_pozitif_kelimeler",
    "06_en_negatif_kelimeler",
    "07_en_sik_hashtagler",       # hashtag bazlı
    "08_gunluk_trend",            # zaman bazlı
    "09_saatlik",
    "10_haftanin_gunu",
    "11_hashtag_gunluk",
    "12_gunun_yukselen_kelimesi",
    "13_en_aktif_kullanicilar",   # kullanıcı bazlı
    "14_kullanici_gruplari",
    "15_en_cok_anilan_hesaplar",
]


def main():
    spark = get_spark("S3-Aggregation")
    tablolari_kaydet(spark)
    sureler = {}
    for ad in SORGULAR:
        with timer(ad, sureler):
            sonuc = sorgu_calistir(spark, ad).toPandas()
        sonuc.to_csv(TABLE_DIR / f"{ad}.csv", index=False, encoding="utf-8-sig")
        print(sonuc.head(5).to_string(index=False), "\n")
    spark.stop()


if __name__ == "__main__":
    main()
