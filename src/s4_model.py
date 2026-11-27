"""Öğrenci 4 — Duygu sınıflandırma modeli (Spark MLlib).

Adımlar:
  1) Veriyi %80 eğitim / %20 test olarak böl.
  2) Kelimeleri sayılara çevir:  HashingTF (kelime sayımı)  ->  IDF (nadir kelimeye fazla ağırlık)
  3) İki model eğit:  Lojistik Regresyon  ve  Naive Bayes
  4) Doğruluğu ölç:   %20 test kümesi  +  Stanford'un elle etiketlediği 359 tweet
  5) En iyi modelin tahminlerini kaydet (SQL'de 'tahminler' tablosu olur)

Çıktı: reports/s4_model.json, reports/tables/s4_*.csv, data/interim/tahminler.parquet
"""
from pyspark.ml import Pipeline
from pyspark.ml.classification import LogisticRegression, NaiveBayes
from pyspark.ml.evaluation import MulticlassClassificationEvaluator
from pyspark.ml.feature import IDF, HashingTF
from pyspark.sql import functions as F

from common import CLEAN_PARQUET, RAW_TEST, REPORT_DIR, TABLE_DIR, TAHMIN_PARQUET, get_spark, raw_schema, save_json, timer, write_parquet
from s1_veri_hazirlama import standardize
from sql_calistir import sorgu_calistir, tablolari_kaydet
from textproc import preprocess

KELIME_SAYISI = 2 ** 18   # HashingTF vektör boyutu (262.144 sütun)


def model_hattlari():
    """Her model: kelime sayımı -> IDF ağırlığı -> sınıflandırıcı."""
    def ozellikler():
        return [HashingTF(inputCol="tokens", outputCol="tf", numFeatures=KELIME_SAYISI),
                IDF(inputCol="tf", outputCol="features", minDocFreq=3)]
    return {
        "Lojistik Regresyon": Pipeline(stages=ozellikler() + [LogisticRegression(maxIter=30, regParam=0.01)]),
        "Naive Bayes":        Pipeline(stages=ozellikler() + [NaiveBayes(modelType="multinomial")]),
    }


def dogruluk(tahmin_df):
    """Doğruluk = doğru tahmin sayısı / toplam (SQL karşılığı: sorgular/20_model_dogrulugu.sql)."""
    return round(MulticlassClassificationEvaluator(labelCol="label", metricName="accuracy").evaluate(tahmin_df), 4)


def f1(tahmin_df):
    return round(MulticlassClassificationEvaluator(labelCol="label", metricName="f1").evaluate(tahmin_df), 4)


def elle_etiketli_test(spark):
    """Stanford'un insanlarca etiketlediği test tweetleri (nötr olanlar çıkarılır: 359 tweet)."""
    ham = spark.read.csv(str(RAW_TEST), schema=raw_schema(), encoding="ISO-8859-1", quote='"', escape='"')
    ham = ham.where(F.col("target").isin("0", "4"))
    return preprocess(standardize(ham)).where("n_tokens > 0")


def belirleyici_kelimeler(lr_hatti, kelimeler, n=15):
    """Lojistik regresyon katsayısı en pozitif / en negatif kelimeler."""
    htf = lr_hatti.stages[0]
    katsayilar = lr_hatti.stages[-1].coefficients.toArray()
    puanlar = sorted((float(katsayilar[htf.indexOf(k)]), k) for k in kelimeler)
    return puanlar[:n], puanlar[-n:][::-1]


def main():
    spark = get_spark("S4-Model")
    sureler = {}
    veri = spark.read.parquet(str(CLEAN_PARQUET)).select("id", "created_at", "tokens", "label")
    egitim, test = veri.randomSplit([0.8, 0.2], seed=42)
    egitim.cache(); test.cache()
    elle = elle_etiketli_test(spark).cache()
    sonuc = {"egitim_tweet": egitim.count(), "test_tweet": test.count(), "elle_etiketli_tweet": elle.count(), "modeller": {}}

    en_iyi_ad, en_iyi_model = None, None
    for ad, hat in model_hattlari().items():
        with timer(f"egitim {ad}", sureler):
            model = hat.fit(egitim)
        test_tahmin = model.transform(test)
        sonuc["modeller"][ad] = {
            "test_dogruluk": dogruluk(test_tahmin), "test_f1": f1(test_tahmin),
            "elle_etiketli_dogruluk": dogruluk(model.transform(elle)),
            "egitim_suresi_sn": sureler[f"egitim {ad}"],
        }
        print(ad, sonuc["modeller"][ad])
        if en_iyi_ad is None or sonuc["modeller"][ad]["test_dogruluk"] > sonuc["modeller"][en_iyi_ad]["test_dogruluk"]:
            en_iyi_ad, en_iyi_model = ad, model
    sonuc["en_iyi_model"] = en_iyi_ad

    # En iyi modelin test tahminlerini kaydet -> SQL'de "tahminler" tablosu
    tahminler = en_iyi_model.transform(test).select("id", "created_at", "label", F.col("prediction").cast("int").alias("prediction"))
    write_parquet(tahminler, TAHMIN_PARQUET)
    tablolari_kaydet(spark)
    for ad in ("20_model_dogrulugu", "21_gunluk_tahmin_trendi"):   # aynı sonuçların SQL ile hesabı
        sorgu_calistir(spark, ad).toPandas().to_csv(TABLE_DIR / f"{ad}.csv", index=False)

    # Lojistik regresyonun en belirleyici kelimeleri
    lr = en_iyi_model if en_iyi_ad == "Lojistik Regresyon" else model_hattlari()["Lojistik Regresyon"].fit(egitim)
    sik = [r.k for r in egitim.select(F.explode("tokens").alias("k")).groupBy("k").count().where("count >= 200").collect()]
    negatif, pozitif = belirleyici_kelimeler(lr, sik)
    import pandas as pd
    pd.DataFrame({"negatif_kelime": [k for _, k in negatif], "negatif_katsayi": [round(p, 2) for p, _ in negatif],
                  "pozitif_kelime": [k for _, k in pozitif], "pozitif_katsayi": [round(p, 2) for p, _ in pozitif]}) \
        .to_csv(TABLE_DIR / "s4_belirleyici_kelimeler.csv", index=False, encoding="utf-8-sig")

    save_json(sonuc, REPORT_DIR / "s4_model.json")
    spark.stop()


if __name__ == "__main__":
    main()
