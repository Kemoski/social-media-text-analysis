"""Öğrenci 1 — Ham veri setinin sütun sütun profili.

Soru: "Her sütun ne anlama geliyor, min/max/ortalama değerleri ne, boş değer var mıydı?"
Ham CSV (temizlenmeden önceki hâli) doğrudan okunur; her sütun için:
    eksik (null), boş metin (''), yalnızca boşluk, farklı değer sayısı, min, max, ortalama
Çıktı: reports/tables/s1_sutun_profili.csv, reports/s1_sutun_profili.json
SQL karşılığı: sorgular/16_ham_sutun_profili.sql
"""
from pyspark.sql import functions as F

from common import RAW_TRAIN, REPORT_DIR, TABLE_DIR, get_spark, raw_schema, save_json
from s1_veri_hazirlama import standardize

ANLAM = {
    "target": "Duygu etiketi (0 = negatif, 4 = pozitif)",
    "id": "Tweet'in Twitter kimlik numarası",
    "date_str": "Tweet'in atıldığı tarih-saat (metin, PDT saat dilimi)",
    "query": "Tweet'i bulmak için kullanılan arama sorgusu (belgede: flag)",
    "user": "Tweet'i atan kullanıcının adı",
    "text": "Tweet metni",
}


def bosluk_sayilari(df, sutun):
    c = F.col(sutun)
    return df.agg(
        F.sum(c.isNull().cast("int")).alias("null"),
        F.sum((c == "").cast("int")).alias("bos_metin"),
        F.sum(((F.trim(c) == "") & (c != "")).cast("int")).alias("sadece_bosluk"),
        F.countDistinct(c).alias("farkli_deger"),
    ).first().asDict()


def main():
    spark = get_spark("S1-SutunProfili")
    ham = spark.read.csv(str(RAW_TRAIN), schema=raw_schema(), encoding="ISO-8859-1", quote='"', escape='"').cache()
    n = ham.count()
    tip = standardize(ham).withColumn("uzunluk", F.length("text")).withColumn(
        "kelime", F.size(F.split(F.trim("text"), r"\s+"))).cache()

    satirlar = []
    for sutun in ["target", "id", "date_str", "query", "user", "text"]:
        b = bosluk_sayilari(ham, sutun)
        satir = {"sutun": sutun, "anlami": ANLAM[sutun], **b}
        if sutun == "target":
            s = ham.agg(F.min(F.col("target").cast("int")), F.max(F.col("target").cast("int")),
                        F.avg(F.col("target").cast("int"))).first()
            satir.update(min=s[0], max=s[1], ortalama=round(s[2], 3),
                         not_="Değerler: " + ", ".join(f"{r.target} → {r['count']:,}" for r in ham.groupBy("target").count().orderBy("target").collect()))
        elif sutun == "id":
            s = tip.agg(F.min("id"), F.max("id")).first()
            satir.update(min=s[0], max=s[1], ortalama=None,
                         not_=f"{n - b['farkli_deger']:,} id iki kez geçiyor (etiketleri çelişkili)")
        elif sutun == "date_str":
            # Tarih Spark içinde (UTC) metne çevrilir; Python'a datetime olarak alınırsa yerel saate (+3) kayar
            s = tip.agg(F.date_format(F.min("created_at"), "yyyy-MM-dd HH:mm:ss"), F.date_format(F.max("created_at"), "yyyy-MM-dd HH:mm:ss"),
                        F.sum(F.col("created_at").isNull().cast("int"))).first()
            gun = tip.select(F.to_date("created_at")).distinct().count()
            satir.update(min=s[0] + " UTC", max=s[1] + " UTC", ortalama=None,
                         not_=f"Metinden zaman damgasına, PDT'den UTC'ye çevrildi; tarihe çevrilemeyen satır: {s[2]}; veri olan gün sayısı: {gun}")
        elif sutun == "query":
            satir.update(min=None, max=None, ortalama=None, not_="Tüm satırlarda aynı: " +
                         ", ".join(r.query for r in ham.select("query").distinct().collect()))
        elif sutun == "user":
            k = ham.groupBy("user").count()
            s = k.agg(F.min("count"), F.max("count"), F.avg("count"), F.expr("percentile_approx(count, 0.5)")).first()
            en = k.orderBy(F.desc("count")).first()
            satir.update(min=s[0], max=s[1], ortalama=round(s[2], 2),
                         not_=f"Kullanıcı başına tweet; medyan {s[3]}; en aktif: {en.user} ({en['count']})")
        elif sutun == "text":
            s = tip.agg(F.min("uzunluk"), F.max("uzunluk"), F.avg("uzunluk"), F.expr("percentile_approx(uzunluk, 0.5)"),
                        F.min("kelime"), F.max("kelime"), F.avg("kelime")).first()
            tekrar = n - b["farkli_deger"]
            satir.update(min=s[0], max=s[1], ortalama=round(s[2], 1),
                         not_=f"Karakter uzunluğu (medyan {s[3]}); kelime: min {s[4]}, max {s[5]}, ort {s[6]:.1f}; "
                              f"aynı metin tekrarı: {tekrar:,}")
        satirlar.append(satir)

    import pandas as pd
    tablo = pd.DataFrame(satirlar).rename(columns={"not_": "not"})
    tablo.to_csv(TABLE_DIR / "s1_sutun_profili.csv", index=False, encoding="utf-8-sig")

    # Ek kontroller: en uzun / en kısa tweet örnekleri, aynı metnin farklı kullanıcılarca tekrarı
    en_kisa = [r.text for r in tip.orderBy("uzunluk", "id").select("text").limit(3).collect()]
    en_uzun = tip.orderBy(F.desc("uzunluk")).select("uzunluk", "text").first()
    tekrar_metin = (ham.groupBy("text").agg(F.count("*").alias("adet"), F.countDistinct("user").alias("kullanici"),
                                           F.countDistinct("target").alias("etiket"))
                    .where("adet > 1").orderBy(F.desc("adet")).limit(5).collect())
    save_json({
        "satir": n, "sutun": len(ham.columns), "profil": satirlar,
        "en_kisa_tweetler": en_kisa, "en_uzun_tweet": {"uzunluk": en_uzun[0], "text": en_uzun[1]},
        "en_cok_tekrar_eden_metinler": [r.asDict() for r in tekrar_metin],
    }, REPORT_DIR / "s1_sutun_profili.json")
    with pd.option_context("display.max_colwidth", 70, "display.width", 250):
        print(tablo.drop(columns="anlami").to_string(index=False))
    print("\nEn kısa:", en_kisa, "\nEn uzun:", en_uzun[0], repr(en_uzun[1][:200]))
    for r in tekrar_metin:
        print("Tekrar:", r.adet, "kez,", r.kullanici, "kullanıcı,", r.etiket, "etiket:", repr(r.text[:80]))
    spark.stop()


if __name__ == "__main__":
    main()
