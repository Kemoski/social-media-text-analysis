"""Ortak yardımcılar: yollar, Spark oturumu, ham veri şeması, rapor kaydetme."""
from __future__ import annotations

import json
import os
import sys
import time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
INTERIM_DIR = ROOT / "data" / "interim"
REPORT_DIR = ROOT / "reports"
FIG_DIR = REPORT_DIR / "figures"
TABLE_DIR = REPORT_DIR / "tables"

RAW_TRAIN = RAW_DIR / "training.1600000.processed.noemoticon.csv"
RAW_TEST = RAW_DIR / "testdata.manual.2009.06.14.csv"
TWEETS_PARQUET = INTERIM_DIR / "tweets.parquet"
CLEAN_PARQUET = INTERIM_DIR / "tweets_clean.parquet"
TAHMIN_PARQUET = INTERIM_DIR / "tahminler.parquet"

for _d in (INTERIM_DIR, FIG_DIR, TABLE_DIR):
    _d.mkdir(parents=True, exist_ok=True)


def get_spark(app_name: str = "SosyalMedyaAnaliz", master: str | None = None,
              shuffle_partitions: int | None = None):
    """Yerel Spark oturumu. Windows'ta Python yolunu açıkça veriyoruz."""
    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
    os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)
    import pyspark

    # Windows cmd betikleri ASCII olmayan yolda (ör. "Masaüstü") classpath'i bozar;
    # bu yüzden sanal ortam ASCII bir yolda olmalı (README: C:\dev\venvs\sma311).
    os.environ.setdefault("SPARK_HOME", os.path.dirname(os.path.abspath(pyspark.__file__)))
    if not os.environ["SPARK_HOME"].isascii():
        print("UYARI: pyspark ASCII olmayan bir yolda; sanal ortamı C:\\dev\\venvs altına kurun (README).",
              file=sys.stderr)
    from pyspark.sql import SparkSession

    master = master or os.environ.get("SPARK_MASTER", "local[*]")
    builder = (
        SparkSession.builder.appName(app_name)
        .master(master)
        .config("spark.driver.memory", os.environ.get("SPARK_DRIVER_MEMORY", "6g"))
        .config("spark.sql.shuffle.partitions", str(shuffle_partitions or 24))
        .config("spark.sql.session.timeZone", "UTC")
        # "Mon Apr 06 22:19:45 PDT 2009" biçimini çözmek için
        .config("spark.sql.legacy.timeParserPolicy", "LEGACY")
        .config("spark.sql.execution.arrow.pyspark.enabled", "true")
        .config("spark.ui.showConsoleProgress", "false")
    )
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def raw_schema():
    from pyspark.sql.types import StringType, StructField, StructType

    return StructType([
        StructField("target", StringType()),
        StructField("id", StringType()),
        StructField("date_str", StringType()),
        StructField("query", StringType()),
        StructField("user", StringType()),
        StructField("text", StringType()),
    ])


def save_json(obj, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, default=str)


def write_parquet(sdf, path: Path):
    """Spark DataFrame'i parquet'e yazar.

    Windows'ta winutils.exe olmadan Spark'ın kendi yazıcısı hata verir; bu yüzden
    Arrow üzerinden pandas'a alıp pyarrow ile yazıyoruz (1.6M satır belleğe sığar).
    Linux/küme ortamında doğrudan sdf.write.parquet kullanılır.
    """
    if os.name != "nt":
        sdf.write.mode("overwrite").parquet(str(path))
        return
    import shutil

    if path.exists():
        shutil.rmtree(path) if path.is_dir() else path.unlink()
    # pandas varsayılanı nanosaniye timestamp; Spark 3.5 okuyamıyor -> mikrosaniyeye çevir
    sdf.toPandas().to_parquet(path, index=False, coerce_timestamps="us", allow_truncated_timestamps=True)


@contextmanager
def timer(label: str, sink: dict | None = None):
    t0 = time.perf_counter()
    yield
    dt = time.perf_counter() - t0
    print(f"[süre] {label}: {dt:.2f} sn")
    if sink is not None:
        sink[label] = round(dt, 3)
