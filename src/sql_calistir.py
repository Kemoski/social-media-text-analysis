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

# Her tablonun ve sütunun ne işe yaradığı. Spark'ta sütun "comment"i olarak eklenir;
# konsolda  DESCRIBE tweets;  yazınca üçüncü sütunda bu açıklamalar görünür.
TABLOLAR = {
    "csv_ham": "İndirilen CSV dosyasının hiç dokunulmamış hâli (1.600.000 satır, tüm sütunlar metin)",
    "tweets_ham": "Öğrenci 1'in hazırladığı veri: tipler düzeltilmiş, flag sütunu çıkarılmış (1.600.000 satır)",
    "tweets": "Öğrenci 2'nin temizlediği veri: analiz, SQL ve model bu tabloyu kullanır (1.588.691 satır)",
    "tahminler": "Öğrenci 4'ün modelinin %20 test tweetleri için tahminleri (318.474 satır)",
}
SUTUN_ACIKLAMALARI = {
    "csv_ham": {
        "target": "Duygu etiketi, ham hâli: 0 = negatif, 4 = pozitif (belgedeki adı: target)",
        "id": "Tweet'in Twitter kimlik numarası (belgedeki adı: ids)",
        "date_str": "Tarih-saat, metin olarak, PDT saat dilimi (belgedeki adı: date)",
        "query": "Tweet'i bulan arama sorgusu; hep NO_QUERY → sonraki tablolarda yok (belgedeki adı: flag)",
        "user": "Tweet'i atan kullanıcının adı",
        "text": "Tweet metni, ham hâli",
    },
    "tweets_ham": {
        "id": "Tweet'in Twitter kimlik numarası (sayı)",
        "created_at": "Tweet'in atıldığı zaman (UTC); date_str'den çevrildi",
        "user": "Tweet'i atan kullanıcının adı",
        "text": "Tweet metni, ham hâli",
        "label": "Duygu etiketi: 0 = negatif, 1 = pozitif (target 0/4'ten çevrildi)",
    },
    "tahminler": {
        "id": "Tweet'in kimlik numarası",
        "created_at": "Tweet'in atıldığı zaman (UTC)",
        "label": "Gerçek etiket: 0 = negatif, 1 = pozitif",
        "prediction": "Modelin tahmini: 0 = negatif, 1 = pozitif (label ile eşitse doğru tahmin)",
    },
}
SUTUN_ACIKLAMALARI["tweets"] = {
    **SUTUN_ACIKLAMALARI["tweets_ham"],
    "clean_text": "Temizlenmiş metin: küçük harf, link / @kişi / # / noktalama silinmiş",
    "tokens": "Kelime listesi (dizi); dolgu kelimeleri (stopword) silinmiş. EXPLODE ile satırlara açılır",
    "hashtags": "Tweetteki #etiketler (dizi, küçük harf, # işaretsiz). ARRAY_CONTAINS ile aranır",
    "mentions": "Tweette anılan @kullanıcılar (dizi, @ işaretsiz)",
    "n_urls": "Tweetteki bağlantı (URL) sayısı",
    "n_mentions": "Tweetteki @kullanıcı sayısı",
    "n_hashtags": "Tweetteki #hashtag sayısı",
    "n_exclaim": "Tweetteki ünlem (!) sayısı",
    "n_tokens": "Temizlik sonrası kelime sayısı (0 olanlar silindi)",
}


def aciklama_ekle(df, tablo):
    """Sütunlara açıklama (comment) ekler; veriyi değiştirmez."""
    from pyspark.sql import functions as F
    aciklamalar = SUTUN_ACIKLAMALARI[tablo]
    return df.select([F.col(c).alias(c, metadata={"comment": aciklamalar.get(c, "")}) for c in df.columns])


def tablolari_kaydet(spark):
    """Veri dosyalarını SQL'de kullanılabilir tablo adlarıyla (açıklamalı) kaydeder."""
    kaynaklar = {
        # ham CSV, hiçbir işlem yapılmadan (dosya Latin-1 kodlamalı, başlık satırı yok)
        "csv_ham": (RAW_TRAIN, lambda p: spark.read.csv(str(p), schema=raw_schema(), encoding="ISO-8859-1", quote='"', escape='"')),
        "tweets_ham": (TWEETS_PARQUET, lambda p: spark.read.parquet(str(p))),
        "tweets": (CLEAN_PARQUET, lambda p: spark.read.parquet(str(p))),
        "tahminler": (TAHMIN_PARQUET, lambda p: spark.read.parquet(str(p))),
    }
    for ad, (yol, oku) in kaynaklar.items():
        if yol.exists():
            aciklama_ekle(oku(yol), ad).createOrReplaceTempView(ad)


def tablolari_yazdir(spark):
    """Konsoldaki .tablolar komutu: her tablo, sütunları, tipleri ve ne işe yaradıkları."""
    for t in sorted(spark.catalog.listTables(), key=lambda t: list(TABLOLAR).index(t.name) if t.name in TABLOLAR else 99):
        print(f"\n■ {t.name} — {TABLOLAR.get(t.name, '')}")
        for c in spark.catalog.listColumns(t.name):
            print(f"    {c.name:<12} {c.dataType:<14} {c.description or ''}")
    print()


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
    - .tablolar  -> tüm tabloları, sütunlarını, tiplerini ve açıklamalarını gösterir
                    (Spark SQL karşılığı: SHOW TABLES;  ve  DESCRIBE tweets;)
    - .sorgular  -> sorgu dosyalarını listeler
    - cikis      -> konsolu kapatır
    """
    print("\nSpark SQL konsolu hazır. Tablolar: csv_ham, tweets_ham, tweets, tahminler")
    print("SQL yazıp ; ile bitirin  |  dosya adı: 07_en_sik_hashtagler  |  .tablolar  .sorgular  cikis")
    print("Tablo ve sütunları görmek için:  .tablolar   ya da   SHOW TABLES;   DESCRIBE tweets;")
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
            tablolari_yazdir(spark); continue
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
            elif sql.lstrip().upper().startswith(("DESCRIBE", "DESC ")):   # açıklamalar kesilmesin
                sonuc.show(100, truncate=False)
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
