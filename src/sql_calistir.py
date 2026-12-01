"""Spark SQL sorgularını çalıştıran küçük yardımcı.

Sunumdaki her sayı ve grafik, sorgular/ klasöründeki bir .sql dosyasından gelir.
Sınıfta bir soruya cevap vermek için:

    python src\\sql_calistir.py konsol                  (etkileşimli: SQL yaz, sonucu gör)
    python src\\sql_calistir.py 07_en_sik_hashtagler
    python src\\sql_calistir.py 90_hashtag_detay hashtag=fb
    python src\\sql_calistir.py "SELECT COUNT(*) FROM tweets"

Kullanılabilen tablolar (view):
    csv_ham    : indirilen CSV dosyasının hiç dokunulmamış hâli (target, id, date_str, query, user, text — hepsi metin)
    tweets_ham : Öğrenci 1'in hazırladığı ham veri   (id, created_at, user, text, label)
    tweets     : Öğrenci 2'nin temizlediği veri       (+ clean_text, tokens, hashtags, mentions ...)
    tahminler  : Öğrenci 4'ün model tahminleri        (id, created_at, label, prediction)
"""
import sys

from common import CLEAN_PARQUET, RAW_TRAIN, ROOT, TAHMIN_PARQUET, TWEETS_PARQUET, get_spark, raw_schema

SORGU_KLASORU = ROOT / "sorgular"


def tablolari_kaydet(spark):
    """Parquet dosyalarını SQL'de kullanılabilir tablo adlarıyla kaydeder."""
    if RAW_TRAIN.exists():   # ham CSV, hiçbir işlem yapılmadan (dosya Latin-1 kodlamalı, başlık satırı yok)
        spark.read.csv(str(RAW_TRAIN), schema=raw_schema(), encoding="ISO-8859-1", quote='"', escape='"') \
            .createOrReplaceTempView("csv_ham")
    if TWEETS_PARQUET.exists():
        spark.read.parquet(str(TWEETS_PARQUET)).createOrReplaceTempView("tweets_ham")
    if CLEAN_PARQUET.exists():
        spark.read.parquet(str(CLEAN_PARQUET)).createOrReplaceTempView("tweets")
    if TAHMIN_PARQUET.exists():
        spark.read.parquet(str(TAHMIN_PARQUET)).createOrReplaceTempView("tahminler")


def sorguyu_oku(ad):
    """'07_en_sik_hashtagler' -> sorgular/07_en_sik_hashtagler.sql içeriği."""
    return (SORGU_KLASORU / f"{ad}.sql").read_text(encoding="utf-8")


def sorgu_calistir(spark, ad_veya_sql, parametreler=None):
    """Dosya adı verilirse dosyadaki sorguyu, değilse verilen SQL metnini çalıştırır."""
    dosya = SORGU_KLASORU / f"{ad_veya_sql}.sql"
    sql = sorguyu_oku(ad_veya_sql) if dosya.exists() else ad_veya_sql
    return spark.sql(sql, args=parametreler or None)


def konsol(spark):
    """Etkileşimli SQL konsolu: Spark bir kez açılır, sorgular tek tek yazılıp çalıştırılır.

    - SQL yazıp sonuna ; koyun (birden çok satıra yazılabilir).
    - Sorgu dosyası adı yazılırsa (ör. 07_en_sik_hashtagler) o dosya çalışır.
      Parametreli dosyalar: 90_hashtag_detay hashtag=fb
    - .tablolar  -> tabloları ve sütunlarını gösterir
    - .sorgular  -> sorgu dosyalarını listeler
    - cikis      -> konsolu kapatır
    """
    print("\nSpark SQL konsolu hazır. Tablolar: csv_ham, tweets_ham, tweets, tahminler")
    print("SQL yazıp ; ile bitirin  |  dosya adı: 07_en_sik_hashtagler  |  .tablolar  .sorgular  cikis")
    print("Spark arayüzü: http://localhost:4040\n")
    tampon = []
    while True:
        try:
            satir = input("SQL> " if not tampon else "...> ")
        except EOFError:
            break
        satir = satir.replace("﻿", "")     # PowerShell'in eklediği görünmez BOM karakteri
        komut = satir.strip()
        if not tampon and komut.lower() in ("cikis", "çıkış", "exit", "quit"):
            break
        if not tampon and komut == ".tablolar":
            for t in spark.catalog.listTables():
                print(f"\n{t.name}:", ", ".join(f"{c.name} ({c.dataType})" for c in spark.catalog.listColumns(t.name)))
            print(); continue
        if not tampon and komut == ".sorgular":
            print(*sorted(p.stem for p in SORGU_KLASORU.glob("*.sql")), sep="\n"); continue
        if not tampon and komut and (SORGU_KLASORU / f"{komut.split()[0]}.sql").exists():
            ad, *parcalar = komut.split()
            sql, parametreler = sorguyu_oku(ad), dict(p.split("=", 1) for p in parcalar)
            print(sql)                         # dosyadaki SQL'i de ekrana yaz
        else:
            tampon.append(satir)
            if not komut.endswith(";"):
                continue
            sql, parametreler = "\n".join(tampon).strip().rstrip(";"), {}
            tampon = []
        try:
            sonuc = sorgu_calistir(spark, sql, parametreler)
            if sql.lstrip().upper().startswith("EXPLAIN"):   # yürütme planını satır satır yaz
                print(sonuc.first()[0], "\n")
            else:
                sonuc.show(30, truncate=90)
        except Exception as hata:   # yazım hatasında konsol kapanmasın
            satirlar = [s.strip() for s in str(hata).splitlines() if s.strip()]
            print("HATA:", (satirlar[0] if satirlar else repr(hata))[:300], "\n")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Kullanım:\n  python src\\sql_calistir.py konsol\n  python src\\sql_calistir.py <sorgu_adı> [param=değer]\n\nSorgular:",
              *sorted(p.stem for p in SORGU_KLASORU.glob("*.sql")), sep="\n  ")
        sys.exit(0)
    ad = sys.argv[1]
    if ad == "konsol":
        spark = get_spark("SQL-Konsol")
        tablolari_kaydet(spark)
        konsol(spark)
        spark.stop()
        sys.exit(0)
    parametreler = dict(arg.split("=", 1) for arg in sys.argv[2:])   # hashtag=fb -> {"hashtag": "fb"}
    spark = get_spark("SQL")
    tablolari_kaydet(spark)
    if (SORGU_KLASORU / f"{ad}.sql").exists():
        print(sorguyu_oku(ad))
    sorgu_calistir(spark, ad, parametreler).show(30, truncate=90)
    spark.stop()
