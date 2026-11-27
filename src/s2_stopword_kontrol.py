"""Öğrenci 2 — Stopword (dolgu kelimesi) listesinin kaynağı ve bu kelimelerin veride duygu taşıyıp taşımadığı.

Soru: "Bu kelimelerin anlamsız olduğuna neye göre karar verdiniz?"
Cevap: Spark'ın hazır İngilizce listesi (Snowball + NLTK, 181 kelime) kullanıldı; olumsuzluklar listeden çıkarıldı.
Bu betik, her kelimeyi içeren tweetlerin pozitif oranını hesaplayarak kararı veriyle kontrol eder.
SQL karşılığı (temiz metindeki her kelime, tweet başına bir kez):
    SELECT kelime, COUNT(*), AVG(label)
    FROM (SELECT label, EXPLODE(ARRAY_DISTINCT(SPLIT(clean_text, ' '))) AS kelime FROM tweets)
    WHERE kelime IN ('the', 'and', 'i', 'you', 'not', ...) GROUP BY kelime

Çıktı: reports/s2_stopword_kontrol.json, reports/tables/s2_stopword_kontrol.csv
"""
import zipfile
from pathlib import Path

import pyspark
from pyspark.ml.feature import StopWordsRemover
from pyspark.sql import functions as F

import textproc as T
from common import CLEAN_PARQUET, REPORT_DIR, TABLE_DIR, get_spark, save_json

# (kelime, grup) — grup sunumdaki renklendirme için
INCELENEN = [("the", "stopword"), ("a", "stopword"), ("and", "stopword"), ("of", "stopword"),
             ("i", "stopword"), ("my", "stopword"), ("you", "stopword"),
             ("not", "korunan"), ("no", "korunan"), ("sad", "karsilastirma"), ("love", "karsilastirma")]


def spark_liste_kaynagi():
    """Spark'ın jar dosyası içindeki stopwords/README metni (listenin nereden geldiği)."""
    jarlar = list((Path(pyspark.__file__).parent / "jars").glob("spark-mllib_*.jar"))
    with zipfile.ZipFile(jarlar[0]) as z:
        return z.read("org/apache/spark/ml/feature/stopwords/README").decode("utf-8", "ignore").strip()


def main():
    spark = get_spark("S2-Stopword")
    varsayilan = StopWordsRemover.loadDefaultStopWords("english")
    _, kaldirici = T.build_token_stages()
    son_liste = kaldirici.getStopWords()

    df = spark.read.parquet(str(CLEAN_PARQUET)).select("label", F.array_distinct(F.split("clean_text", " ")).alias("k"))
    toplam = df.count()
    kelimeler = [k for k, _ in INCELENEN]
    tablo = (df.select("label", F.explode("k").alias("kelime")).where(F.col("kelime").isin(kelimeler))
             .groupBy("kelime").agg(F.count("*").alias("tweet"), F.round(F.avg("label"), 3).alias("pozitif_orani"))
             .withColumn("tweet_yuzdesi", F.round(100 * F.col("tweet") / toplam, 1))).toPandas()
    grup = dict(INCELENEN)
    tablo["grup"] = tablo["kelime"].map(grup)
    tablo["sira"] = tablo["kelime"].map({k: i for i, (k, _) in enumerate(INCELENEN)})
    tablo = tablo.sort_values("sira").drop(columns="sira")
    tablo.to_csv(TABLE_DIR / "s2_stopword_kontrol.csv", index=False, encoding="utf-8-sig")

    sonuc = {
        "spark_liste_boyutu": len(varsayilan),
        "listeden_cikarilan_olumsuzluklar": [w for w in varsayilan if w in T.NEGATIONS],
        "eklenen_kelimeler": [w for w in son_liste if w not in varsayilan],
        "son_liste_boyutu": len(son_liste),
        "kaynak": spark_liste_kaynagi(),
        "genel_pozitif_orani": round(df.agg(F.avg("label")).first()[0], 3),
    }
    save_json(sonuc, REPORT_DIR / "s2_stopword_kontrol.json")
    print(tablo.to_string(index=False)); print(sonuc)
    spark.stop()


if __name__ == "__main__":
    main()
