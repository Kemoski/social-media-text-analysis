"""Öğrenci 1 — Veri setini hazırlar; veri hacmi ve dil özelliklerini analiz eder.

Girdi : data/raw/training.1600000.processed.noemoticon.csv (Sentiment140, latin-1)
Çıktı : data/interim/tweets.parquet, reports/s1_veri_profili.json, reports/figures/s1_*.png
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pyspark.sql import functions as F

from common import FIG_DIR, RAW_TRAIN, REPORT_DIR, TABLE_DIR, TWEETS_PARQUET, get_spark, save_json, timer, write_parquet
from textproc import add_entities


def load_raw(spark):
    from common import raw_schema

    return (
        spark.read.csv(str(RAW_TRAIN), schema=raw_schema(), encoding="ISO-8859-1",
                       quote='"', escape='"', multiLine=False)
    )


def standardize(df):
    """Tip dönüşümleri: etiket 0/4 -> 0/1, tarih -> timestamp (UTC)."""
    return (
        df.withColumn("label", (F.col("target").cast("int") == 4).cast("int"))
        .withColumn("id", F.col("id").cast("long"))
        .withColumn("created_at", F.to_timestamp("date_str", "EEE MMM dd HH:mm:ss zzz yyyy"))
        .drop("target", "query", "date_str")
    )


def detect_language_sample(sdf, n: int = 5000, seed: int = 42):
    """langdetect ile örneklem üzerinde dil dağılımı (tüm veri için pahalı)."""
    from langdetect import DetectorFactory, detect

    DetectorFactory.seed = 0
    frac = min(1.0, n * 1.2 / sdf.count())
    texts = [r.text for r in sdf.sample(fraction=frac, seed=seed).limit(n).collect()]
    counts: dict[str, int] = {}
    for t in texts:
        try:
            lang = detect(t)
        except Exception:
            lang = "bilinmiyor"
        counts[lang] = counts.get(lang, 0) + 1
    return dict(sorted(counts.items(), key=lambda kv: -kv[1])), len(texts)


def main():
    spark = get_spark("S1-VeriHazirlama")
    times: dict = {}

    with timer("csv_okuma_ve_donusum", times):
        raw = load_raw(spark)
        df = standardize(raw).cache()
        n_rows = df.count()

    profile: dict = {"kaynak": "Sentiment140 (Go, Bhayani & Huang, 2009) — Stanford",
                     "dosya_boyutu_MB": round(RAW_TRAIN.stat().st_size / 1e6, 1),
                     "satir_sayisi": n_rows}

    # --- Veri kalitesi ---
    with timer("kalite_kontrolleri", times):
        profile["null_sayilari"] = df.select([F.sum(F.col(c).isNull().cast("int")).alias(c) for c in df.columns]).first().asDict()
        profile["tekrar_eden_id"] = n_rows - df.select("id").distinct().count()
        profile["tekrar_eden_metin"] = n_rows - df.select("text").distinct().count()
        profile["benzersiz_kullanici"] = df.select("user").distinct().count()
        # date_format Spark içinde (UTC) çalışır; datetime olarak alınırsa Python yerel saate (+3) kaydırır
        rng = df.agg(F.date_format(F.min("created_at"), "yyyy-MM-dd HH:mm:ss 'UTC'").alias("ilk"),
                     F.date_format(F.max("created_at"), "yyyy-MM-dd HH:mm:ss 'UTC'").alias("son")).first()
        profile["tarih_araligi"] = {"ilk": rng["ilk"], "son": rng["son"]}
        profile["etiket_dagilimi"] = {("pozitif" if r["label"] else "negatif"): r["count"]
                                      for r in df.groupBy("label").count().collect()}

    # --- Metin / dil özellikleri ---
    with timer("dil_ozellikleri", times):
        feats = add_entities(df).withColumn("n_chars", F.length("text")) \
            .withColumn("n_words", F.size(F.split(F.trim("text"), r"\s+"))) \
            .withColumn("upper_ratio", F.length(F.regexp_replace("text", "[^A-Z]", "")) / F.greatest(F.length("text"), F.lit(1)))
        stats = feats.agg(
            F.avg("n_chars").alias("ort_karakter"), F.expr("percentile_approx(n_chars, 0.5)").alias("medyan_karakter"),
            F.max("n_chars").alias("max_karakter"),
            F.avg("n_words").alias("ort_kelime"), F.expr("percentile_approx(n_words, 0.5)").alias("medyan_kelime"),
            F.avg((F.col("n_urls") > 0).cast("int")).alias("url_iceren_oran"),
            F.avg((F.col("n_mentions") > 0).cast("int")).alias("mention_iceren_oran"),
            F.avg((F.col("n_hashtags") > 0).cast("int")).alias("hashtag_iceren_oran"),
            F.avg((F.col("n_exclaim") > 0).cast("int")).alias("unlem_iceren_oran"),
            F.avg("upper_ratio").alias("ort_buyuk_harf_orani"),
        ).first().asDict()
        profile["metin_istatistikleri"] = {k: round(float(v), 4) for k, v in stats.items()}
        profile["etikete_gore_ort_kelime"] = {("pozitif" if r["label"] else "negatif"): round(r["m"], 2)
                                              for r in feats.groupBy("label").agg(F.avg("n_words").alias("m")).collect()}
        # Kelime dağarcığı (ham, boşlukla bölünmüş, küçük harf)
        vocab = feats.select(F.explode(F.split(F.lower("text"), r"[^a-z']+")).alias("w")).where(F.length("w") > 1)
        profile["toplam_token_ham"] = vocab.count()
        profile["benzersiz_kelime_ham"] = vocab.distinct().count()

    with timer("dil_tespiti_ornek", times):
        langs, n_sample = detect_language_sample(df)
        profile["dil_dagilimi_ornek"] = {"ornek_boyutu": n_sample, "dagilim": langs}

    # --- Kullanıcı aktivitesi ---
    users = df.groupBy("user").count()
    profile["kullanici_basina_tweet"] = {k: round(float(v), 2) for k, v in users.agg(
        F.avg("count").alias("ort"), F.expr("percentile_approx(count, 0.5)").alias("medyan"),
        F.max("count").alias("max")).first().asDict().items()}
    users.orderBy(F.desc("count")).limit(20).toPandas().to_csv(TABLE_DIR / "s1_en_aktif_kullanicilar.csv", index=False)

    # --- Grafikler ---
    pdf = feats.select("n_chars", "n_words", "label").sample(fraction=0.1, seed=1).toPandas()
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    ax[0].hist(pdf["n_chars"], bins=60, color="#4C72B0")
    ax[0].set(title="Tweet uzunluğu (karakter)", xlabel="karakter", ylabel="frekans")
    for lab, name, c in ((0, "negatif", "#C44E52"), (1, "pozitif", "#55A868")):
        ax[1].hist(pdf.loc[pdf.label == lab, "n_words"], bins=range(0, 40), alpha=0.6, label=name, color=c)
    ax[1].set(title="Kelime sayısı (etikete göre)", xlabel="kelime", ylabel="frekans")
    ax[1].legend()
    fig.tight_layout()
    fig.savefig(FIG_DIR / "s1_uzunluk_dagilimi.png", dpi=130)
    plt.close(fig)

    day_counts = df.groupBy(F.to_date("created_at").alias("gun")).count().orderBy("gun").toPandas()
    fig, ax = plt.subplots(figsize=(11, 3.5))
    ax.bar(day_counts["gun"].astype(str), day_counts["count"], color="#4C72B0")
    ax.set(title="Günlük tweet hacmi", ylabel="tweet sayısı")
    ax.tick_params(axis="x", rotation=90, labelsize=7)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "s1_gunluk_hacim.png", dpi=130)
    plt.close(fig)

    # --- Standart veriyi kaydet (sonraki öğrencilerin girdisi) ---
    with timer("parquet_yazma", times):
        write_parquet(df.select("id", "created_at", "user", "text", "label"), TWEETS_PARQUET)
    profile["parquet_boyutu_MB"] = round(TWEETS_PARQUET.stat().st_size / 1e6, 1)
    profile["sureler_sn"] = times

    save_json(profile, REPORT_DIR / "s1_veri_profili.json")
    print(f"\nSatır: {n_rows:,} | Kullanıcı: {profile['benzersiz_kullanici']:,} | "
          f"Tarih: {rng['ilk']} – {rng['son']}")
    spark.stop()


if __name__ == "__main__":
    main()
