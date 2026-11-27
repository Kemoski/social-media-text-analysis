"""Öğrenci 2 — Metin temizleme ve tokenization fonksiyonları (Spark sütun ifadeleri).

Tüm adımlar Spark'ın yerleşik fonksiyonlarıyla yazıldı (Python UDF yok), bu sayede
JVM içinde paralel ve hızlı çalışır.
"""
from __future__ import annotations

from pyspark.sql import Column, DataFrame
from pyspark.sql import functions as F

URL_RE = r"(https?://\S+|www\.\S+)"
MENTION_RE = r"@\w+"
HASHTAG_RE = r"#(\w+)"

# Duygu için anlam taşıyan olumsuzluk kelimelerini durdurma listesinden çıkarıyoruz.
NEGATIONS = {"not", "no", "nor", "never", "don't", "can't", "won't", "isn't",
             "didn't", "doesn't", "wasn't", "aren't", "couldn't", "shouldn't", "wouldn't"}

# Sık kullanılan sosyal medya kısaltmaları -> açık hali
SLANG = {
    "u": "you", "ur": "your", "r": "are", "im": "i'm", "dont": "don't",
    "cant": "can't", "wont": "won't", "didnt": "didn't", "isnt": "isn't",
    "thx": "thanks", "pls": "please", "plz": "please", "lol": "lol",
}


def html_unescape(col: Column) -> Column:
    for src, dst in (("&amp;", "&"), ("&quot;", '"'), ("&lt;", "<"), ("&gt;", ">"), ("&#39;", "'")):
        col = F.regexp_replace(col, src, dst)
    return col


def add_entities(df: DataFrame, text_col: str = "text") -> DataFrame:
    """Hashtag ve mention dizilerini, URL sayısını ham metinden çıkarır."""
    t = F.col(text_col)
    low = F.lower(t)
    return (
        df.withColumn("hashtags", F.regexp_extract_all(low, F.lit(HASHTAG_RE), 1))
        .withColumn("mentions", F.regexp_extract_all(low, F.lit(r"@(\w+)"), 1))
        .withColumn("n_urls", F.size(F.regexp_extract_all(t, F.lit(URL_RE), 0)))
        .withColumn("n_mentions", F.size("mentions"))
        .withColumn("n_hashtags", F.size("hashtags"))
        .withColumn("n_exclaim", F.length(t) - F.length(F.regexp_replace(t, "!", "")))
    )


def clean_text(col: Column) -> Column:
    """Ham tweet metnini normalize eder.

    1) HTML varlıkları  2) küçük harf  3) URL/mention silme  4) '#' işaretini kaldır,
    kelimeyi tut  5) 3+ tekrar eden harfi 2'ye indir (sooo -> soo)  6) harf/apostrof
    dışını boşluk yap  7) fazla boşlukları sil.
    """
    c = html_unescape(col)
    c = F.lower(c)
    c = F.regexp_replace(c, URL_RE, " ")
    c = F.regexp_replace(c, MENTION_RE, " ")
    c = F.regexp_replace(c, r"#", " ")
    c = F.regexp_replace(c, r"(\w)\1{2,}", "$1$1")
    c = F.regexp_replace(c, r"[^a-z' ]", " ")
    c = F.regexp_replace(c, r"(^|\s)'+|'+(\s|$)", " ")  # kelime kenarındaki tırnaklar
    c = F.trim(F.regexp_replace(c, r"\s+", " "))
    return c


def build_token_stages(input_col: str = "clean_text"):
    """Spark ML tokenizer + stopword aşamaları (pipeline içinde de kullanılır)."""
    from pyspark.ml.feature import RegexTokenizer, StopWordsRemover

    tok = RegexTokenizer(inputCol=input_col, outputCol="tokens_all", pattern=r"\s+", minTokenLength=2)
    stop = [w for w in StopWordsRemover.loadDefaultStopWords("english") if w not in NEGATIONS]
    stop += ["amp", "quot", "lt", "gt", "im", "i'm", "it's", "i'll", "i've", "u"]
    rem = StopWordsRemover(inputCol="tokens_all", outputCol="tokens", stopWords=stop)
    return tok, rem


def normalize_slang(df: DataFrame, col: str = "tokens_all") -> DataFrame:
    mapping = F.create_map(*[F.lit(x) for kv in SLANG.items() for x in kv])
    return df.withColumn(col, F.transform(col, lambda w: F.coalesce(F.element_at(mapping, w), w)))


def preprocess(df: DataFrame, text_col: str = "text") -> DataFrame:
    """Tam ön işleme: varlık çıkarımı + temizlik + tokenization + stopword."""
    tok, rem = build_token_stages()
    df = add_entities(df, text_col).withColumn("clean_text", clean_text(F.col(text_col)))
    df = tok.transform(df)
    df = normalize_slang(df)
    df = rem.transform(df)
    return df.withColumn("n_tokens", F.size("tokens"))
