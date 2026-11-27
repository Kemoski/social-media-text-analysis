"""Öğrenci 2 — Temizleme, tokenization ve metin ön işleme.

Adımlar:
  1) Çelişkili etiketli tweetleri çıkar: aynı id iki kez var, biri pozitif biri negatif.
  2) Metni temizle ve kelimelere böl (src/textproc.py -> preprocess).
  3) Temizlikten sonra hiç kelimesi kalmayan tweetleri çıkar (yalnızca link / @kişi).

Girdi : data/interim/tweets.parquet          (SQL tablosu: tweets_ham)
Çıktı : data/interim/tweets_clean.parquet    (SQL tablosu: tweets)
        reports/s2_on_isleme.json, reports/tables/s2_*.csv
"""
from pyspark.sql import functions as F

from common import CLEAN_PARQUET, REPORT_DIR, TABLE_DIR, TWEETS_PARQUET, get_spark, save_json, timer, write_parquet
from textproc import preprocess


def celiskili_idler(df):
    """Hem pozitif hem negatif etiketle gelen tweet id'leri.

    SQL karşılığı:
        SELECT id FROM tweets_ham GROUP BY id HAVING COUNT(DISTINCT label) = 2
    """
    return df.groupBy("id").agg(F.countDistinct("label").alias("etiket_cesidi")).where("etiket_cesidi = 2").select("id")


def kaydet_csv(sdf, ad):
    sdf.toPandas().to_csv(TABLE_DIR / f"{ad}.csv", index=False, encoding="utf-8-sig")


def main():
    spark = get_spark("S2-OnIsleme")
    sureler = {}
    ham = spark.read.parquet(str(TWEETS_PARQUET))
    n_ham = ham.count()

    # 1) Çelişkili etiketli tweetler: iki kopyası da çıkarılır (hangisinin doğru olduğu bilinemez)
    celiskili = celiskili_idler(ham).cache()
    n_celiskili_id = celiskili.count()
    kaydet_csv(ham.join(celiskili, "id").orderBy("id", "label").limit(6).select("id", "label", "text"), "s2_celiskili_ornekler")
    tutarli = ham.join(celiskili, "id", "left_anti")        # left_anti: celiskili listesinde OLMAYAN satırlar

    # 2) Temizleme + tokenization
    with timer("on_isleme", sureler):
        islenmis = preprocess(tutarli).cache()
        islenmis.count()

    # 3) Temizlikten sonra kelimesi kalmayan tweetler
    bos = islenmis.where("n_tokens = 0")
    n_bos = bos.count()
    kaydet_csv(bos.select("text").limit(6), "s2_bos_kalan_ornekler")
    temiz = islenmis.where("n_tokens > 0")
    n_temiz = temiz.count()

    # Önce / sonra kelime çeşidi (sözlük boyutu)
    ham_sozluk = ham.select(F.explode(F.split(F.lower("text"), r"\s+")).alias("w")).distinct().count()
    temiz_sozluk = temiz.select(F.explode("tokens").alias("w")).distinct().count()

    rapor = {
        "girdi_satir": n_ham,
        "celiskili_etiketli_id": n_celiskili_id,
        "celiskili_cikarilan_satir": 2 * n_celiskili_id,
        "bos_kalan_tweet": n_bos,
        "cikti_satir": n_temiz,
        "sozluk_boyutu": {"ham_bosluk_bolmeli": ham_sozluk, "temiz_token": temiz_sozluk,
                          "azalma_orani": round(1 - temiz_sozluk / ham_sozluk, 4)},
        "ort_token": round(temiz.agg(F.avg("n_tokens")).first()[0], 2),
    }
    kaydet_csv(temiz.select("text", "clean_text", F.concat_ws(" ", "tokens").alias("tokens"),
                            F.concat_ws(" ", "hashtags").alias("hashtags")).sample(fraction=0.0002, seed=7).limit(30),
               "s2_ornekler")

    with timer("parquet_yazma", sureler):
        write_parquet(temiz.select("id", "created_at", "user", "label", "text", "clean_text", "tokens",
                                   "hashtags", "mentions", "n_urls", "n_mentions", "n_hashtags",
                                   "n_exclaim", "n_tokens"), CLEAN_PARQUET)
    rapor["sureler_sn"] = sureler
    save_json(rapor, REPORT_DIR / "s2_on_isleme.json")
    print(f"{n_ham:,} satır -> çelişkili {2 * n_celiskili_id:,} satır çıktı -> boş kalan {n_bos:,} çıktı -> {n_temiz:,} temiz tweet")
    spark.stop()


if __name__ == "__main__":
    main()
