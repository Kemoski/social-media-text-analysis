"""Öğrenci 2 — Gerçek bir tweetin temizlik adımlarından tek tek geçişini gösterir.

Sunumdaki "Bir Tweetin Adım Adım Temizlenmesi" slaytı bu betiğin çıktısıdır.
Adımlar textproc.clean_text() ile birebir aynıdır; burada her adımın ara sonucu ayrıca kaydedilir.
Çıktı: reports/s2_adim_adim_ornek.json
"""
import json

from pyspark.sql import functions as F

import textproc as T
from common import REPORT_DIR, TWEETS_PARQUET, get_spark

ORNEK_ID = 1964396930   # veri setinden seçilen gerçek tweet (büyük harf, uzatılmış harf, link, hashtag ve @kişi içeriyor)


def ornek_tweet(spark):
    df = spark.read.parquet(str(TWEETS_PARQUET))
    satir = df.where(F.col("id") == ORNEK_ID).first()
    if satir is None:   # @kişi + &amp; + BÜYÜK harf + uzatılmış harf + !! içeren kısa bir tweet
        satir = (df.where(F.col("text").rlike("^@") & F.col("text").rlike("&amp;") & F.col("text").rlike("[A-Z]{3,}")
                          & F.col("text").rlike("([a-z])\\1\\1") & F.col("text").rlike("!!") & (F.length("text") < 95))
                 .orderBy("id").first())
    return satir


def main():
    spark = get_spark("S2-Ornek")
    satir = ornek_tweet(spark)
    d = spark.createDataFrame([(satir.text,)], ["text"])

    c = F.col("text"); adimlar = []
    c = T.html_unescape(c);                              adimlar.append(("HTML kodları çözülür (&amp; → &)", c))
    c = F.lower(c);                                      adimlar.append(("Küçük harfe çevrilir", c))
    c = F.regexp_replace(c, T.URL_RE, " ");              adimlar.append(("Bağlantılar (URL) silinir", c))
    c = F.regexp_replace(c, T.MENTION_RE, " ");          adimlar.append(("@kullanıcı etiketleri silinir", c))
    c = F.regexp_replace(c, r"#", " ");                  adimlar.append(("# işareti silinir, kelime kalır", c))
    c = F.regexp_replace(c, r"(\w)\1{2,}", "$1$1");      adimlar.append(("Uzatılmış harfler kısaltılır", c))
    c = F.regexp_replace(c, r"[^a-z' ]", " ")
    c = F.regexp_replace(c, r"(^|\s)'+|'+(\s|$)", " ")
    c = F.trim(F.regexp_replace(c, r"\s+", " "));        adimlar.append(("Noktalama, sayı ve fazla boşluk silinir", c))
    ara = d.select(*[x.alias(f"a{i}") for i, (_, x) in enumerate(adimlar)]).first()
    son = T.preprocess(d).first()

    sonuc = {
        "id": satir.id, "label": satir.label, "ham": satir.text,
        "adimlar": [[ad, ara[f"a{i}"]] for i, (ad, _) in enumerate(adimlar)],
        "kelimelere_bolunmus": son.tokens_all, "stopword_sonrasi": son.tokens,
        "hashtags": son.hashtags, "mentions": son.mentions,
    }
    # "happy" yazımlarının nasıl birleştiği
    v = spark.createDataFrame([(x,) for x in ["Happy", "happy!!", "HAPPY :)", "#happy", "happyyyy", "happyyyyyyy"]], ["text"])
    sonuc["happy_ornekleri"] = [[r.text, r.tokens] for r in T.preprocess(v).select("text", "tokens").collect()]
    (REPORT_DIR / "s2_adim_adim_ornek.json").write_text(json.dumps(sonuc, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(sonuc, ensure_ascii=False, indent=1))
    spark.stop()


if __name__ == "__main__":
    main()
