import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from common import get_spark  # noqa: E402
from textproc import preprocess  # noqa: E402


@pytest.fixture(scope="module")
def spark():
    s = get_spark("test", master="local[2]", shuffle_partitions=2)
    yield s
    s.stop()


def run(spark, text):
    return preprocess(spark.createDataFrame([(text,)], ["text"])).first()


def test_url_mention_removed(spark):
    r = run(spark, "@bob check http://bit.ly/abc www.x.com now")
    assert "http" not in r.clean_text and "bob" not in r.clean_text
    assert r.mentions == ["bob"] and r.n_urls == 2


def test_hashtag_extracted_and_word_kept(spark):
    r = run(spark, "Loving the #iranElection news #FF")
    assert r.hashtags == ["iranelection", "ff"]
    assert "iranelection" in r.tokens


def test_html_and_repeats(spark):
    r = run(spark, "Sooooo happy &amp; excited!!!")
    assert r.clean_text == "soo happy excited"
    assert r.n_exclaim == 3


def test_negation_kept_and_stopwords_removed(spark):
    r = run(spark, "I am not happy and I dont like the rain")
    assert "not" in r.tokens and "don't" in r.tokens
    assert "the" not in r.tokens and "and" not in r.tokens


def test_slang(spark):
    r = run(spark, "thx u r great")
    assert r.tokens == ["thanks", "great"]


def test_only_url_becomes_empty(spark):
    r = run(spark, "http://twitpic.com/abc @someone")
    assert r.n_tokens == 0
