"""Öğrenci 5 (a) — Grafikler.

Her grafik fonksiyonu tek bir CSV okur; CSV, aynı isimli SQL sorgusunun sonucudur:
    grafik_en_sik_hashtagler()  <-  reports/tables/07_en_sik_hashtagler.csv  <-  sorgular/07_en_sik_hashtagler.sql
Grafikler reports/figures/ klasörüne grafik_<isim>.png olarak kaydedilir.
"""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from common import FIG_DIR, REPORT_DIR, TABLE_DIR

YESIL, KIRMIZI, MAVI, MOR = "#4CC38A", "#E5636B", "#1AC8DB", "#DFAC0D"

# Sunumla aynı koyu tema (arka plan lacivert, yazılar beyaz)
plt.rcParams.update({
    "figure.facecolor": "#1A192E", "axes.facecolor": "#1A192E", "savefig.facecolor": "#1A192E",
    "text.color": "white", "axes.labelcolor": "white", "xtick.color": "white", "ytick.color": "white",
    "axes.edgecolor": "#5A5980", "axes.titlesize": 15, "axes.titleweight": "bold", "font.size": 13,
    "legend.facecolor": "#24233F", "legend.edgecolor": "#5A5980",
})


def tablo(ad):
    return pd.read_csv(TABLE_DIR / f"{ad}.csv")


def kaydet(fig, ad):
    fig.tight_layout()
    fig.savefig(FIG_DIR / f"grafik_{ad}.png", dpi=150)
    plt.close(fig)


def grafik_gunluk_trend():
    """Sütun: o gün atılan tweet sayısı. Çizgi: o günkü tweetlerin pozitif oranı (etiketten)."""
    d = tablo("08_gunluk_trend"); d["gun"] = pd.to_datetime(d["gun"])
    fig, ax = plt.subplots(figsize=(12, 4.5))
    ax.bar(d["gun"], d["tweet_sayisi"], color=MAVI, alpha=0.6, label="tweet sayısı")
    ax.set_ylabel("tweet sayısı")
    ax2 = ax.twinx()                                  # sağ eksen: oran (0-1)
    ax2.plot(d["gun"], d["pozitif_orani"], color=YESIL, marker="o", ms=3, label="pozitif oranı (etiket)")
    ax2.axhline(0.5, color="gray", ls="--", lw=0.8)
    ax2.set_ylim(0, 1); ax2.set_ylabel("pozitif oranı")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.set_title("Günlük tweet hacmi ve pozitif oranı")
    ax.legend(loc="upper left"); ax2.legend(loc="upper right")
    kaydet(fig, "gunluk_trend")


def grafik_etiket_vs_model():
    """Etiketlere göre ve modelin tahminine göre günlük pozitif oranı (21_gunluk_tahmin_trendi.sql)."""
    d = tablo("21_gunluk_tahmin_trendi"); d["gun"] = pd.to_datetime(d["gun"])
    fig, ax = plt.subplots(figsize=(12, 4.5))
    ax.plot(d["gun"], d["etiket_pozitif_orani"], color=YESIL, marker="o", ms=4, label="etikete göre")
    ax.plot(d["gun"], d["tahmin_pozitif_orani"], color=MOR, marker="s", ms=4, label="model tahminine göre")
    ax.axhline(0.5, color="gray", ls="--", lw=0.8)
    ax.set(ylim=(0, 1), ylabel="pozitif oranı", title="Günlük pozitif oranı: veri setinin etiketi vs. modelin tahmini")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b")); ax.legend()
    kaydet(fig, "etiket_vs_model")


def grafik_saat_ve_gun():
    saat = tablo("09_saatlik"); gun = tablo("10_haftanin_gunu")
    turkce = {"Sun": "Paz", "Mon": "Pzt", "Tue": "Sal", "Wed": "Çar", "Thu": "Per", "Fri": "Cum", "Sat": "Cmt"}
    fig, ax = plt.subplots(1, 2, figsize=(12, 4))
    ax[0].bar(saat["saat"], saat["tweet_sayisi"], color=MAVI)
    ax[0].set(title="Saate göre tweet sayısı (UTC)", xlabel="saat", ylabel="tweet")
    ax[1].bar([turkce[g] for g in gun["gun"]], gun["tweet_sayisi"], color=MAVI)
    ax[1].set(title="Haftanın gününe göre tweet sayısı", ylabel="tweet")
    kaydet(fig, "saat_ve_gun")


def grafik_en_sik_kelimeler():
    d = tablo("04_en_sik_kelimeler").iloc[::-1]       # ters çevir: en sık olan en üstte
    fig, ax = plt.subplots(figsize=(7, 7))
    ax.barh(d["kelime"], d["pozitif"], color=YESIL, label="pozitif tweetlerde")
    ax.barh(d["kelime"], d["negatif"], left=d["pozitif"], color=KIRMIZI, label="negatif tweetlerde")
    ax.set(title="En sık 25 kelime", xlabel="geçme sayısı"); ax.legend()
    kaydet(fig, "en_sik_kelimeler")


def grafik_pozitif_negatif_kelimeler():
    poz = tablo("05_en_pozitif_kelimeler").iloc[::-1]
    neg = tablo("06_en_negatif_kelimeler").iloc[::-1]
    fig, ax = plt.subplots(1, 2, figsize=(12, 5.5))
    ax[0].barh(poz["kelime"], poz["pozitif_orani"], color=YESIL); ax[0].set(title="En pozitif kelimeler", xlim=(0.5, 1), xlabel="pozitif tweet oranı")
    ax[1].barh(neg["kelime"], neg["negatif_orani"], color=KIRMIZI); ax[1].set(title="En negatif kelimeler", xlim=(0.5, 1), xlabel="negatif tweet oranı")
    kaydet(fig, "pozitif_negatif_kelimeler")


def grafik_en_sik_hashtagler():
    d = tablo("07_en_sik_hashtagler").iloc[::-1]
    renk = [YESIL if o >= 0.5 else KIRMIZI for o in d["pozitif_orani"]]   # yeşil: çoğunlukla pozitif
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.barh("#" + d["hashtag"], d["frekans"], color=renk)
    ax.set(title="En popüler 15 hashtag", xlabel="kullanım sayısı  (yeşil: çoğunlukla pozitif, kırmızı: çoğunlukla negatif)")
    kaydet(fig, "en_sik_hashtagler")


def grafik_hashtag_gunluk():
    d = tablo("11_hashtag_gunluk"); d["gun"] = pd.to_datetime(d["gun"])
    tablo_genis = d.pivot_table(index="gun", columns="hashtag", values="kullanim", fill_value=0)
    fig, ax = plt.subplots(figsize=(12, 4.5))
    for h in tablo_genis.columns:
        ax.plot(tablo_genis.index, tablo_genis[h], marker=".", label=f"#{h}")
    ax.set(title="En popüler 6 hashtagin günlük kullanımı", ylabel="kullanım")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b")); ax.legend(ncol=3)
    kaydet(fig, "hashtag_gunluk")


def grafik_kullanici_gruplari():
    d = tablo("14_kullanici_gruplari")
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    ax[0].bar(d["grup"], d["kullanici_sayisi"], color=MAVI); ax[0].set(title="Kullanıcı sayısı")
    ax[1].bar(d["grup"], d["toplam_tweet"], color=MAVI); ax[1].set(title="Bu kullanıcıların toplam tweeti")
    kaydet(fig, "kullanici_gruplari")


def grafik_model_karsilastirma():
    m = json.loads((REPORT_DIR / "s4_model.json").read_text(encoding="utf-8"))["modeller"]
    adlar = list(m)
    fig, ax = plt.subplots(figsize=(8, 4))
    x = range(len(adlar))
    b1 = ax.bar([i - 0.2 for i in x], [m[a]["test_dogruluk"] for a in adlar], 0.4, color=MAVI, label="%20 test kümesi")
    b2 = ax.bar([i + 0.2 for i in x], [m[a]["elle_etiketli_dogruluk"] for a in adlar], 0.4, color=MOR, label="elle etiketli 359 tweet")
    ax.bar_label(b1, fmt="%.3f"); ax.bar_label(b2, fmt="%.3f")
    ax.set_xticks(list(x), adlar); ax.set(ylim=(0.5, 0.9), ylabel="doğruluk", title="Model doğruluğu"); ax.legend()
    kaydet(fig, "model_karsilastirma")


def grafik_veri_boyutu_sure():
    """x: satır sayısı (milyon), y: süre (sn). Veri s5_olceklenebilirlik.py ile ölçülür."""
    d = tablo("s5_olcek_boyut")
    d["isleme_sn"] = d["on_isleme_sn"] + d["aggregation_sn"]   # her boyutta ölçülen kısım
    x = d["satir"] / 1e6
    fig, ax = plt.subplots(figsize=(9, 4.8))
    for sutun, etiket, renk in (("isleme_sn", "ön işleme + aggregation", "white"), ("on_isleme_sn", "ön işleme", MAVI),
                                ("aggregation_sn", "aggregation (SQL)", MOR),
                                ("model_egitimi_sn", "model eğitimi (3,2M'ye kadar)", YESIL)):
        ax.plot(x, d[sutun], marker="o", label=etiket, color=renk)
    ax.set(xlabel="satır sayısı (milyon)", ylabel="süre (saniye)", title="Veri büyüklüğü arttıkça işlem süresi")
    ax.grid(alpha=0.2); ax.legend()
    kaydet(fig, "veri_boyutu_sure")


def grafik_cekirdek_hizlanma():
    """Hızlanma = 1 çekirdekteki süre / n çekirdekteki süre. Kesikli çizgi: ideal (n kat)."""
    d = tablo("s5_olcek_cekirdek")
    fig, ax = plt.subplots(figsize=(7, 4.8))
    ax.plot(d["cekirdek"], d["hizlanma"], marker="o", color=MOR, label="ölçülen hızlanma")
    ax.plot(d["cekirdek"], d["cekirdek"], ls="--", color="gray", label="ideal")
    ax.set(xlabel="çekirdek sayısı  (local[n])", ylabel="hızlanma (kat)", title="Çekirdek sayısı arttıkça hızlanma")
    ax.grid(alpha=0.2); ax.legend()
    kaydet(fig, "cekirdek_hizlanma")


def main():
    for grafik in (grafik_veri_boyutu_sure, grafik_cekirdek_hizlanma,grafik_gunluk_trend, grafik_etiket_vs_model, grafik_saat_ve_gun, grafik_en_sik_kelimeler,
                   grafik_pozitif_negatif_kelimeler, grafik_en_sik_hashtagler, grafik_hashtag_gunluk,
                   grafik_kullanici_gruplari, grafik_model_karsilastirma):
        grafik()
        print("çizildi:", grafik.__name__)


if __name__ == "__main__":
    main()
