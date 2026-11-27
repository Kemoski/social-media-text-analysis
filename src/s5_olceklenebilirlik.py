"""Öğrenci 5 (b) — Veri büyüklüğünün işlem süresine etkisini ölçer.

Deney 1 (veri boyutu): 1.6M tweetin %5..%100'ü ve 2x/4x çoğaltılmış hali (3.2M, 6.4M)
          için üç iş yükü ölçülür: ön işleme, aggregation, model eğitimi (TF-IDF+LR).
Deney 2 (çekirdek sayısı): tam veri, local[1|2|4|8|12] -> hızlanma (speed-up).

Her ölçümden önce veri cache'e alınıp sayılır (okuma süresi hariç tutulur).
Kullanım: python s5_olceklenebilirlik.py [--hizli]
Çıktı: reports/tables/s5_olcek_boyut.csv, reports/tables/s5_olcek_cekirdek.csv
"""
from __future__ import annotations

import argparse
import time

import pandas as pd
from pyspark.ml import Pipeline
from pyspark.ml.classification import LogisticRegression
from pyspark.ml.feature import IDF, HashingTF
from pyspark.sql import functions as F

from common import TABLE_DIR, TWEETS_PARQUET, get_spark
from textproc import preprocess


def scaled(df, factor: float):
    if factor <= 1:
        return df.sample(fraction=factor, seed=3) if factor < 1 else df
    out = df
    for i in range(1, int(factor)):
        out = out.unionByName(df.withColumn("id", F.col("id") + i * 10**10))
    return out


def run_workloads(df, train_model: bool) -> dict:
    res = {}
    t0 = time.perf_counter()
    pre = preprocess(df).where("n_tokens > 0").cache()
    pre.count()
    res["on_isleme_sn"] = time.perf_counter() - t0

    t0 = time.perf_counter()
    pre.select(F.explode("tokens").alias("w")).groupBy("w").count().orderBy(F.desc("count")).limit(100).collect()
    pre.select(F.explode("hashtags").alias("h")).groupBy("h").count().orderBy(F.desc("count")).limit(50).collect()
    pre.groupBy(F.to_date("created_at")).agg(F.count("*"), F.avg("label")).collect()
    pre.groupBy("user").agg(F.count("*"), F.avg("label")).orderBy(F.desc("count(1)")).limit(50).collect()
    res["aggregation_sn"] = time.perf_counter() - t0

    if train_model:
        t0 = time.perf_counter()
        Pipeline(stages=[HashingTF(inputCol="tokens", outputCol="tf", numFeatures=1 << 18),
                         IDF(inputCol="tf", outputCol="features", minDocFreq=3),
                         LogisticRegression(maxIter=10, regParam=0.01)]).fit(pre)
        res["model_egitimi_sn"] = time.perf_counter() - t0
    pre.unpersist()
    res["toplam_sn"] = sum(v for k, v in res.items() if k.endswith("_sn"))
    return {k: round(v, 2) for k, v in res.items()}


def size_experiment(factors, model_max: float):
    spark = get_spark("S5-Olcek-Boyut")
    base = spark.read.parquet(str(TWEETS_PARQUET))
    # ısınma (JVM/JIT ve ilk okuma maliyetini ölçümden çıkarmak için)
    run_workloads(base.limit(20000).cache(), train_model=True)
    rows = []
    for f in factors:
        df = scaled(base, f).repartition(24).cache()
        n = df.count()
        r = run_workloads(df, train_model=f <= model_max)
        r.update({"carpan": f, "satir": n, "verim_satir_sn": round(n / r["toplam_sn"])})
        print(r); rows.append(r)
        df.unpersist()
    spark.stop()
    out = pd.DataFrame(rows)
    out.to_csv(TABLE_DIR / "s5_olcek_boyut.csv", index=False)
    return out


def core_experiment(cores, factor: float):
    rows = []
    for c in cores:
        spark = get_spark(f"S5-Olcek-Cekirdek{c}", master=f"local[{c}]", shuffle_partitions=max(4, 2 * c))
        base = spark.read.parquet(str(TWEETS_PARQUET))
        run_workloads(base.limit(20000).cache(), train_model=False)
        df = scaled(base, factor).repartition(max(4, 2 * c)).cache()
        n = df.count()
        r = run_workloads(df, train_model=False)
        r.update({"cekirdek": c, "satir": n}); print(r); rows.append(r)
        spark.stop()
    out = pd.DataFrame(rows)
    out["hizlanma"] = (out["toplam_sn"].iloc[0] / out["toplam_sn"]).round(2)
    out["verimlilik"] = (out["hizlanma"] / out["cekirdek"]).round(2)
    out.to_csv(TABLE_DIR / "s5_olcek_cekirdek.csv", index=False)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hizli", action="store_true", help="küçük deney (test amaçlı)")
    args = ap.parse_args()
    if args.hizli:
        size_df = size_experiment([0.02, 0.05, 0.1], model_max=1)
        core_df = core_experiment([1, 2], factor=0.05)
    else:
        size_df = size_experiment([0.05, 0.1, 0.25, 0.5, 1, 2, 4], model_max=2)
        core_df = core_experiment([1, 2, 4, 8, 12], factor=1)
    print(size_df); print(core_df)   # grafikler: s5_gorsellestirme.grafik_olceklenebilirlik()


if __name__ == "__main__":
    main()
