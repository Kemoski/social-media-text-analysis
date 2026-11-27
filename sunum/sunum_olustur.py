"""Proje sunumunu (sunum/Proje7_Sosyal_Medya_Analizi.pptx) üretir.

Tasarım, örnek sunumun (bva_final_son.pptx) şablonundan alınır: aynı arka plan, yazı tipleri
ve süsler. Sunumdaki sayılar reports/ altındaki JSON/CSV dosyalarından okunur, elle yazılmaz.
Çalıştırma:  python sunum\\sunum_olustur.py  <örnek_sunum.pptx>
"""
import copy
import json
import sys
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

KOK = Path(__file__).resolve().parent.parent
RAPOR, TABLO, GRAFIK = KOK / "reports", KOK / "reports" / "tables", KOK / "reports" / "figures"
CIKTI = KOK / "sunum" / "Proje7_Sosyal_Medya_Analizi.pptx"

ZEMIN, ALTIN, TURUNCU, CAMGOBEGI = "1A192E", "DFAC0D", "FFBD59", "1AC8DB"
KART, KART2, KART3, SOLUK, YESIL, KIRMIZI = "302F4F", "24233F", "2C2B4C", "C9C8DC", "4CC38A", "E5636B"
BASLIK_FONT, METIN_FONT, KOD_FONT = "Poppins", "Open Sauce", "Courier New"


def rgb(h):
    return RGBColor.from_string(h)


def bin_ayrac(n):
    return f"{n:,}".replace(",", ".")


# ---------------------------------------------------------------- şablon yardımcıları
class Sunum:
    def __init__(self, sablon_yolu):
        self.prs = Presentation(sablon_yolu)
        self.eski_slaytlar = list(self.prs.slides._sldIdLst)
        self.bos_duzen = [l for l in self.prs.slide_layouts if l.name == "Empty"][0]
        s = self.prs.slides
        # örnek sunumdaki süsler: kapak (1), içerik (2), bölüm (8), kapanış (47)
        self.susler = {
            "kapak": [self._sekil(s[0], "Freeform 2"), self._sekil(s[0], "Freeform 3")],
            "icerik": [self._sekil(s[1], "Freeform 2")],
            "bolum": [self._sekil(s[7], "Freeform 2")],
            "kapanis": [self._sekil(s[46], "Freeform 2"), self._sekil(s[46], "Freeform 3")],
        }

    @staticmethod
    def _sekil(slayt, ad):
        return slayt, [sh for sh in slayt.shapes if sh.name == ad][0]

    def _sus_kopyala(self, hedef, kaynak_slayt, sekil):
        el = copy.deepcopy(sekil._element)
        for node in el.iter():
            for attr in (qn("r:embed"), qn("r:link")):
                rid = node.get(attr)
                if rid:
                    parca = kaynak_slayt.part.related_part(rid)
                    node.set(attr, hedef.part.relate_to(parca, kaynak_slayt.part.rels[rid].reltype))
        hedef.shapes._spTree.insert(2, el)

    def slayt(self, tur="icerik"):
        s = self.prs.slides.add_slide(self.bos_duzen)
        s.background.fill.solid(); s.background.fill.fore_color.rgb = rgb(ZEMIN)
        for kaynak, sekil in self.susler[tur]:
            self._sus_kopyala(s, kaynak, sekil)
        return s

    def kaydet(self, yol):
        liste = self.prs.slides._sldIdLst
        for sld in self.eski_slaytlar:          # örnek sunumun kendi slaytlarını çıkar
            self.prs.part.drop_rel(sld.rId)
            liste.remove(sld)
        self.prs.save(yol)


def yazi(s, x, y, w, h, paragraflar, boyut=20, renk="FFFFFF", font=METIN_FONT, kalin=False,
         hiza=PP_ALIGN.LEFT, dikey=MSO_ANCHOR.TOP, aralik=6, ad=None):
    """paragraflar: str | liste. Liste öğesi str ya da dict(text, boyut, renk, kalin, font, madde)."""
    kutu = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if ad:
        kutu.name = ad
    tf = kutu.text_frame; tf.word_wrap = True; tf.vertical_anchor = dikey
    tf.margin_left = tf.margin_right = Inches(0.05)
    for i, p in enumerate([paragraflar] if isinstance(paragraflar, str) else paragraflar):
        p = {"text": p} if isinstance(p, str) else p
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.alignment = hiza; par.space_after = Pt(p.get("aralik", aralik))
        if p.get("madde"):
            pPr = par._p.get_or_add_pPr()
            pPr.set("marL", str(Inches(0.35))); pPr.set("indent", str(-Inches(0.3)))
            bu = pPr.makeelement(qn("a:buChar"), {"char": "•"})
            clr = pPr.makeelement(qn("a:buClr"), {}); srgb = clr.makeelement(qn("a:srgbClr"), {"val": p.get("madde_renk", ALTIN)})
            clr.append(srgb); pPr.append(clr); pPr.append(bu)
        parcalar = p["text"] if isinstance(p["text"], list) else [(p["text"], {})]
        for metin, ozel in parcalar:
            r = par.add_run(); r.text = metin
            f = r.font
            f.size = Pt(ozel.get("boyut", p.get("boyut", boyut)))
            f.bold = ozel.get("kalin", p.get("kalin", kalin))
            f.name = ozel.get("font", p.get("font", font))
            f.color.rgb = rgb(ozel.get("renk", p.get("renk", renk)))
    return kutu


def kutu(s, x, y, w, h, dolgu, metin="", boyut=20, renk="FFFFFF", font=BASLIK_FONT, kalin=True,
         hiza=PP_ALIGN.CENTER, sekil=MSO_SHAPE.ROUNDED_RECTANGLE, cizgi=None):
    k = s.shapes.add_shape(sekil, Inches(x), Inches(y), Inches(w), Inches(h))
    if sekil == MSO_SHAPE.ROUNDED_RECTANGLE:
        k.adjustments[0] = min(0.5, 0.18 / min(w, h))
    k.fill.solid(); k.fill.fore_color.rgb = rgb(dolgu)
    if cizgi:
        k.line.color.rgb = rgb(cizgi); k.line.width = Pt(1.5)
    else:
        k.line.fill.background()
    k.shadow.inherit = False
    tf = k.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Inches(0.15)
    satirlar = metin.split("\n") if isinstance(metin, str) else metin
    for i, satir in enumerate(satirlar):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.alignment = hiza
        r = par.add_run(); r.text = satir
        r.font.size = Pt(boyut); r.font.bold = kalin; r.font.name = font; r.font.color.rgb = rgb(renk)
    return k


def baslik(s, metin, alt=None):
    yazi(s, 1.1, 0.55, 16.9, 1.0, metin, boyut=44, renk=ALTIN, font=BASLIK_FONT, kalin=True, ad="Başlık")
    if alt:
        yazi(s, 1.12, 1.55, 16.8, 0.6, alt, boyut=20, renk=SOLUK, ad="Alt başlık")


def kod(s, x, y, w, h, metin, boyut=18):
    k = kutu(s, x, y, w, h, KART2, cizgi="3D3C66")
    k.text_frame.clear()
    tf = k.text_frame; tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = tf.margin_top = Inches(0.2)
    for i, satir in enumerate(metin.strip("\n").split("\n")):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.alignment = PP_ALIGN.LEFT; par.space_after = Pt(0)
        r = par.add_run(); r.text = satir if satir else " "
        r.font.name = KOD_FONT; r.font.size = Pt(boyut); r.font.bold = False
        r.font.color.rgb = rgb("8A89B0" if satir.strip().startswith(("--", "#")) else CAMGOBEGI)
    return k


def resim(s, ad, x, y, w=None, h=None, aciklama=None):
    yol = GRAFIK / ad
    pic = s.shapes.add_picture(str(yol), Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)
    pic.name = ad
    if aciklama:
        pic._element.nvPicPr.cNvPr.set("descr", aciklama)
    return pic


def kaynak(s, metin, y=10.35):
    """Slaydın altındaki 'bu sonuç hangi koddan geliyor' satırı."""
    yazi(s, 1.12, y, 17.4, 0.5, [{"text": [("Kaynak kod  ", {"kalin": True, "renk": TURUNCU}), (metin, {})]}],
         boyut=14, renk=SOLUK, ad="Kaynak kod")


def rakam(s, x, y, w, sayi, etiket, renk=ALTIN):
    kutu(s, x, y, w, 2.0, KART2)
    yazi(s, x, y + 0.2, w, 1.0, sayi, boyut=40, renk=renk, font=BASLIK_FONT, kalin=True, hiza=PP_ALIGN.CENTER)
    yazi(s, x + 0.15, y + 1.2, w - 0.3, 0.7, etiket, boyut=16, renk=SOLUK, hiza=PP_ALIGN.CENTER)


def bolum(sn, no, ad, kim, notlar):
    s = sn.slayt("bolum")
    yazi(s, 2.0, 2.6, 12.3, 2.6, f"{no}. Bölüm: {ad}", boyut=54, renk=TURUNCU, font=BASLIK_FONT, kalin=True, dikey=MSO_ANCHOR.BOTTOM)
    yazi(s, 2.0, 5.45, 12.0, 0.7, kim, boyut=26, renk=SOLUK)
    s.notes_slide.notes_text_frame.text = notlar
    return s


# ---------------------------------------------------------------- veriler
def oku():
    v = {
        "s1": json.loads((RAPOR / "s1_veri_profili.json").read_text(encoding="utf-8")),
        "s2": json.loads((RAPOR / "s2_on_isleme.json").read_text(encoding="utf-8")),
        "s4": json.loads((RAPOR / "s4_model.json").read_text(encoding="utf-8")),
    }
    for ad in ("01_veri_hacmi", "02_metin_ozellikleri", "03_temizlik_ornekleri", "07_en_sik_hashtagler",
               "12_gunun_yukselen_kelimesi", "13_en_aktif_kullanicilar", "14_kullanici_gruplari", "20_model_dogrulugu",
               "s5_olcek_boyut", "s5_olcek_cekirdek", "s4_belirleyici_kelimeler"):
        v[ad] = pd.read_csv(TABLO / f"{ad}.csv")
    return v


def tablo(s, x, y, w, satirlar, genislikler, satir_h=0.6, boyut=16, renkler=None, fontlar=None, ad=None):
    """satirlar[0] başlık satırıdır. renkler: {(satır, sütun): renk}, fontlar: {sütun: font}."""
    renkler = renkler or {}; fontlar = fontlar or {}
    sekil = s.shapes.add_table(len(satirlar), len(satirlar[0]), Inches(x), Inches(y), Inches(w), Inches(satir_h * len(satirlar)))
    if ad:
        sekil.name = ad
    t = sekil.table
    for j, g in enumerate(genislikler):
        t.columns[j].width = Inches(g)
    for i, satir in enumerate(satirlar):
        t.rows[i].height = Inches(satir_h)
        for j, deger in enumerate(satir):
            h = t.cell(i, j)
            h.fill.solid(); h.fill.fore_color.rgb = rgb(KART if i == 0 else (KART2 if i % 2 else KART3))
            h.margin_left = h.margin_right = Inches(0.12); h.margin_top = h.margin_bottom = Inches(0.04)
            h.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = h.text_frame; tf.word_wrap = True
            par = tf.paragraphs[0]; par.text = ""
            r = par.add_run(); r.text = str(deger)
            r.font.size = Pt(boyut); r.font.bold = (i == 0)
            r.font.name = BASLIK_FONT if i == 0 else fontlar.get(j, METIN_FONT)
            r.font.color.rgb = rgb(renkler.get((i, j), ALTIN if i == 0 else "FFFFFF"))
    return sekil


def notlar(s, metin):
    s.notes_slide.notes_text_frame.text = metin


ISIMLER = ["Anıl Can Şahin 233301015", "Ali Kemal Akdeniz 233301065", "İbrahim Agrud 233301104",
           "Harun Efe Ünver 233301075", "Berat Erşin 233301053"]


def oku_ek(v):
    v["adim"] = json.loads((RAPOR / "s2_adim_adim_ornek.json").read_text(encoding="utf-8"))
    v["celiskili"] = pd.read_csv(TABLO / "s2_celiskili_ornekler.csv")
    v["bos"] = pd.read_csv(TABLO / "s2_bos_kalan_ornekler.csv")
    v["stop"] = json.loads((RAPOR / "s2_stopword_kontrol.json").read_text(encoding="utf-8"))
    v["stop_tablo"] = pd.read_csv(TABLO / "s2_stopword_kontrol.csv")
    return v


# ---------------------------------------------------------------- slaytlar
def olustur(sablon):
    v = oku_ek(oku())
    sn = Sunum(sablon)
    hacim = v["01_veri_hacmi"].iloc[0]
    metin = v["02_metin_ozellikleri"].iloc[0]
    s2 = v["s2"]
    m = v["s4"]["modeller"]; lr, nb = m["Lojistik Regresyon"], m["Naive Bayes"]
    boyut, cekirdek = v["s5_olcek_boyut"], v["s5_olcek_cekirdek"]

    # 1 — Kapak
    s = sn.slayt("kapak")
    yazi(s, 3.0, 0.7, 14.0, 4.6, "BÜYÜK ÖLÇEKLİ SOSYAL MEDYA METİN ANALİZİ", boyut=84, renk=ALTIN,
         font=BASLIK_FONT, kalin=True, hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE)
    bolumler = ["1-) Veri seti ve dil özellikleri", "2-) Temizleme ve tokenization", "3-) Spark SQL ile aggregation",
                "4-) Duygu sınıflandırma modeli", "5-) Görselleştirme ve ölçeklenebilirlik"]
    yazi(s, 3.0, 7.45, 8.6, 3.4, [{"text": b, "aralik": 6} for b in bolumler], boyut=26, renk=ALTIN, font=BASLIK_FONT, kalin=True)
    yazi(s, 11.6, 7.45, 7.9, 3.4, [{"text": f"Öğrenci {i}  —  {ad}", "aralik": 6} for i, ad in enumerate(ISIMLER, 1)],
         boyut=22, renk="FFFFFF", font=BASLIK_FONT, kalin=True, ad="Öğrenci isimleri")
    notlar(s, "Bu sunumda Proje 7 kapsamında gerçekleştirilen büyük ölçekli sosyal medya metin analizi çalışması "
              "anlatılmaktadır. 1,6 milyon gerçek tweet üzerinde Apache Spark kullanılarak eğilim ve duygu analizi yapılmıştır. "
              "Sunum, görev dağılımına uygun olarak beş bölümden oluşmaktadır.")

    # 2 — Problem
    s = sn.slayt()
    baslik(s, "Problem ve Araştırma Sorusu")
    kutu(s, 1.1, 2.0, 8.3, 1.0, KART, "Problem", 26, ALTIN)
    yazi(s, 1.2, 3.15, 8.1, 1.6, "Çok büyük miktardaki kullanıcı paylaşımından eğilim ve duygu çıkarımı.", 22)
    kutu(s, 10.0, 2.0, 8.3, 1.0, KART, "Araştırma sorusu", 26, ALTIN)
    yazi(s, 10.1, 3.15, 8.1, 1.6, "Milyonlarca metinden toplumsal / e-ticari eğilim nasıl çıkarılır?", 22)
    gorevler = [("Öğrenci 1", "Veri setini hazırlama, hacim ve dil özelliklerini analiz etme.", "s1_veri_hazirlama.py"),
                ("Öğrenci 2", "Temizleme, tokenization ve metin ön işleme.", "s2_on_isleme.py  +  textproc.py"),
                ("Öğrenci 3", "Spark ile kelime, hashtag, zaman ve kullanıcı bazlı aggregation.", "s3_aggregation.py  +  sorgular/*.sql"),
                ("Öğrenci 4", "Duygu sınıflandırma modeli geliştirme.", "s4_model.py"),
                ("Öğrenci 5", "Eğilimleri görselleştirme, veri büyüklüğü / süre ölçümü.", "s5_gorsellestirme.py  +  s5_olceklenebilirlik.py")]
    for i, (o, g, d) in enumerate(gorevler):
        y = 5.0 + i * 1.05
        kutu(s, 1.1, y, 2.6, 0.85, KART3, o, 18, "FFFFFF")
        kutu(s, 3.85, y, 8.6, 0.85, KART2, g, 17, "FFFFFF", METIN_FONT, False, PP_ALIGN.LEFT)
        kutu(s, 12.6, y, 5.7, 0.85, KART2, d, 15, CAMGOBEGI, KOD_FONT, False, PP_ALIGN.LEFT)
    notlar(s, "Sosyal medyada her gün milyonlarca paylaşım yapılmaktadır. Bu paylaşımların tek bir bilgisayarda klasik "
              "yöntemlerle incelenmesi oldukça zordur. Projenin amacı, bu büyüklükteki metinden toplumun neyi konuştuğunu ve "
              "nasıl hissettiğini dağıtık bir sistemle ortaya çıkarmaktır. Tabloda her öğrencinin görevi ve bu görevin kodlandığı "
              "dosya görülmektedir.")

    # 3 — Spark kurulumu
    s = sn.slayt()
    baslik(s, "Apache Spark Kurulumu", "Spark ayrıca indirilmemiştir: PySpark paketi Spark motorunun kendisini içermektedir")
    adimlar = [("1", "Java 17", "Spark, Java Sanal Makinesi (JVM) üzerinde çalışır. Eclipse Temurin JDK 17 kurulmuş, JAVA_HOME ayarlanmıştır."),
               ("2", "Python 3.11", "Proje için uv aracıyla ayrı bir sanal ortam oluşturulmuştur: C:\\dev\\venvs\\sma311"),
               ("3", "pip install pyspark==3.5.3", "Paket PyPI deposundan indirilir; içinde Spark 3.5.3'ün tüm jar dosyaları (~317 MB) bulunur."),
               ("4", "SparkSession", "Spark, kod içinde local[*] modunda başlatılır: Driver ve Executor aynı bilgisayarda, 12 çekirdek kullanılır.")]
    for i, (n, b, a) in enumerate(adimlar):
        y = 2.45 + i * 1.75
        kutu(s, 1.1, y, 0.95, 0.95, ALTIN, n, 28, ZEMIN, sekil=MSO_SHAPE.OVAL)
        yazi(s, 2.3, y - 0.05, 7.0, 0.6, b, 22, ALTIN, BASLIK_FONT, True)
        yazi(s, 2.3, y + 0.55, 7.4, 1.1, a, 18)
    kod(s, 10.0, 2.45, 8.3, 4.4, """# src/common.py  ->  get_spark()
spark = (SparkSession.builder
  .appName("SosyalMedyaAnaliz")
  .master("local[*]")     # tüm çekirdekler
  .config("spark.driver.memory", "6g")
  .config("spark.sql.shuffle.partitions", "24")
  .getOrCreate())""", 17)
    kutu(s, 10.0, 7.15, 8.3, 2.85, KART3, "", 1)
    yazi(s, 10.2, 7.25, 8.0, 2.7, [{"text": "Windows ortamında karşılaşılan sorunlar", "kalin": True, "renk": TURUNCU, "boyut": 20},
        {"text": "Klasör yolundaki Türkçe karakter (\"Masaüstü\") Spark'ın başlatma betiklerini bozmuştur → ortam C:\\dev altına kurulmuştur.", "madde": True},
        {"text": "Python 3.12 ile Spark'ın Python işçileri çökmüştür → Python 3.11 kullanılmıştır.", "madde": True}], 18)
    kaynak(s, "src/common.py → get_spark()   |   requirements.txt   |   README.md → Kurulum")
    notlar(s, "Spark'ın resmî sitesinden ayrı bir dosya indirilmemiştir. Python'un paket deposu PyPI'da bulunan pyspark paketi, "
              "Spark'ın çalışması için gereken tüm Java kütüphanelerini içermektedir. Spark Java üzerinde çalıştığı için önce "
              "Java 17 kurulmuştur. Uygulama local[*] modunda çalışır; yani tek bilgisayardaki 12 çekirdeğin tamamı paralel "
              "olarak kullanılır. Gerçek bir kümeye geçmek için yalnızca master adresinin değiştirilmesi yeterlidir.")

    # 4 — Akış
    s = sn.slayt()
    baslik(s, "Proje Akışı", "Her aşamanın çıktısı bir sonraki aşamanın girdisidir")
    akis = [("Ham CSV", "239 MB\n1,6 milyon tweet", KART), ("Öğrenci 1", "tweets.parquet\ntablo: tweets_ham", KART3),
            ("Öğrenci 2", "tweets_clean.parquet\ntablo: tweets", KART3), ("Öğrenci 3", "sorgular/*.sql\n→ tables/*.csv", KART3),
            ("Öğrenci 4", "model\ntablo: tahminler", KART3), ("Öğrenci 5", "grafikler\nfigures/*.png", KART3)]
    for i, (b, a, r) in enumerate(akis):
        x = 1.1 + i * 2.95
        kutu(s, x, 2.6, 2.55, 0.9, ALTIN if i else CAMGOBEGI, b, 20, ZEMIN)
        kutu(s, x, 3.6, 2.55, 1.5, r, a, 16, "FFFFFF", METIN_FONT, False)
        if i < 5:
            ok = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 2.6), Inches(2.85), Inches(0.3), Inches(0.4))
            ok.fill.solid(); ok.fill.fore_color.rgb = rgb(SOLUK); ok.line.fill.background()
    yazi(s, 1.1, 5.6, 8.4, 4.6, [{"text": "Sonuçların izlenebilirliği", "kalin": True, "renk": TURUNCU, "boyut": 22},
        {"text": "Sunumdaki her sayının ve grafiğin altında, onu üreten kod dosyası belirtilmiştir.", "madde": True},
        {"text": "Sayılar, sorgular/ klasöründeki Spark SQL dosyalarıyla hesaplanmıştır.", "madde": True},
        {"text": "Grafikler, s5_gorsellestirme.py içindeki grafik_… fonksiyonlarıyla çizilmiştir.", "madde": True},
        {"text": "SQL dosyası, sonuç tablosu ve grafik aynı adı taşır.", "madde": True}], 20)
    kod(s, 10.0, 5.6, 8.3, 4.4, """# Tüm adımları çalıştırma
python src\\run_all.py

# Tek bir sorguyu çalıştırma
python src\\sql_calistir.py 07_en_sik_hashtagler

# Parametreli sorgu
python src\\sql_calistir.py 90_hashtag_detay hashtag=fb""", 16)
    notlar(s, "Proje beş aşamalı bir veri hattı olarak tasarlanmıştır. Ham CSV dosyası önce tablo hâline getirilir, sonra "
              "temizlenir, ardından Spark SQL ile özetlenir, model eğitilir ve sonuçlar görselleştirilir. Temizlenmiş veri "
              "SQL içinde 'tweets' adlı tablo olarak kullanılır. Sunumdaki her sonucun hangi koddan geldiği slaytların altında yazmaktadır.")

    # ================= 1. BÖLÜM
    bolum(sn, 1, "Veri Seti", f"Öğrenci 1 — {ISIMLER[0].rsplit(' ', 1)[0]}",
          "Bu bölümde kullanılan veri setinin kaynağı, sütunları, hacmi ve dil özellikleri incelenecektir.")

    s = sn.slayt()
    baslik(s, "Veri Seti: Sentiment140", "Stanford Üniversitesi tarafından 2009 yılında yayımlanmış, açık erişimli bir veri seti")
    rakam(s, 1.1, 2.4, 4.0, bin_ayrac(int(hacim.toplam_tweet)), "tweet")
    rakam(s, 5.35, 2.4, 4.0, bin_ayrac(int(hacim.farkli_kullanici)), "farklı kullanıcı")
    rakam(s, 9.6, 2.4, 4.0, f"{v['s1']['dosya_boyutu_MB']:.0f} MB", "ham CSV dosyası")
    rakam(s, 13.85, 2.4, 4.4, "80 gün", "7 Nisan – 25 Haziran 2009")
    yazi(s, 1.1, 4.8, 8.4, 5.4, [{"text": "Veri setinin seçilme nedeni", "kalin": True, "renk": TURUNCU, "boyut": 22},
        {"text": "Projedeki beş görevin tamamı için gereken bilgiler tek bir veri setinde bulunmaktadır: metin, tarih, kullanıcı, hashtag ve duygu etiketi.", "madde": True},
        {"text": f"Etiketler dengelidir: {bin_ayrac(int(hacim.pozitif_tweet))} pozitif ve {bin_ayrac(int(hacim.negatif_tweet))} negatif tweet.", "madde": True},
        {"text": "1,6 milyon satır, tek bilgisayarda klasik araçlarla zorlanılacak, Spark ile ise rahatça işlenebilecek bir büyüklüktedir.", "madde": True},
        {"text": "Ayrıca insanlar tarafından etiketlenmiş 498 tweetlik bir test dosyası da sunulmaktadır.", "madde": True}], 19)
    kod(s, 10.0, 4.8, 8.3, 5.4, """-- sorgular/01_veri_hacmi.sql
SELECT COUNT(*)             AS toplam_tweet,
       COUNT(DISTINCT user) AS farkli_kullanici,
       MIN(created_at)      AS ilk_tarih,
       MAX(created_at)      AS son_tarih,
       SUM(CASE WHEN label = 1
           THEN 1 ELSE 0 END) AS pozitif
FROM tweets_ham

-- İndirme adresi:
-- cs.stanford.edu/people/alecmgo/
--   trainingandtestdata.zip""", 16)
    kaynak(s, "sorgular/01_veri_hacmi.sql   |   src/s1_veri_hazirlama.py → load_raw(), standardize()")
    notlar(s, "Projede Stanford Üniversitesi'nin Sentiment140 veri seti kullanılmıştır. Veri seti 1,6 milyon İngilizce tweet "
              "içermektedir ve 2009 yılının Nisan–Haziran döneminde toplanmıştır. Tweetlerin yarısı pozitif, yarısı negatif olarak "
              "etiketlenmiştir. Sağdaki SQL sorgusu bu slayttaki sayıları hesaplamaktadır.")

    s = sn.slayt()
    baslik(s, "Ham Veri Setinin Sütunları", "CSV dosyasında başlık satırı yoktur; sütun adları veri setinin belgelerinden alınmıştır")
    ornek = "@switchfoot http://twitpic.com/2y1zl - Awww, that's a bummer…"
    satirlar = [["Sütun (belgedeki ad)", "Koddaki ad", "Anlamı", "Örnek değer", "Ne yapıldı?"],
                ["target", "target", "Duygu etiketi: 0 = negatif, 4 = pozitif", "0", "label'a dönüştürüldü (0/1)"],
                ["ids", "id", "Tweet'in Twitter'daki kimlik numarası", "1467810369", "Tutuldu"],
                ["date", "date_str", "Tweet'in atıldığı tarih ve saat (metin)", "Mon Apr 06 22:19:45 PDT 2009", "created_at'e dönüştürüldü"],
                ["flag", "query", "Tweet'i bulmak için kullanılan arama sorgusu", "NO_QUERY", "Kaldırıldı"],
                ["user", "user", "Tweet'i atan kullanıcının adı", "_TheSpecialOne_", "Tutuldu"],
                ["text", "text", "Tweet'in kendisi", ornek, "Tutuldu + temizlendi"]]
    renk = {(4, 4): KIRMIZI, (1, 4): ALTIN, (3, 4): ALTIN, (2, 4): YESIL, (5, 4): YESIL, (6, 4): YESIL}
    tablo(s, 1.1, 2.3, 17.2, satirlar, [2.6, 1.8, 4.5, 4.9, 3.4], satir_h=0.85, boyut=16, renkler=renk, fontlar={1: KOD_FONT, 3: KOD_FONT})
    yazi(s, 1.1, 8.55, 17.2, 1.6, [
        {"text": [("flag neden kaldırıldı? ", {"kalin": True, "renk": TURUNCU}),
                  ("1.600.000 satırın tamamında değer aynıdır: NO_QUERY. Her satırda aynı olan bir sütun hiçbir satırı diğerinden ayırmaz, "
                   "yani analize bilgi katmaz.", {})]}], 19)
    kaynak(s, "src/common.py → raw_schema()   |   src/s1_veri_hazirlama.py → standardize()   |   SQL: SELECT query, COUNT(*) FROM csv GROUP BY query")
    notlar(s, "Ham veri setinde altı sütun bulunmaktadır. target sütunu duygu etiketidir; 0 negatif, 4 pozitif anlamına gelir. "
              "ids sütunu tweetin kimlik numarası, date tweetin atıldığı zaman, user kullanıcı adı, text ise tweetin metnidir. "
              "flag sütunu tweetin hangi arama sorgusuyla bulunduğunu gösterir; ancak tüm satırlarda NO_QUERY yazdığı için "
              "bilgi taşımaz ve kaldırılmıştır. target ve date sütunları silinmemiş, kullanılabilir bir biçime dönüştürülmüştür.")

    s = sn.slayt()
    baslik(s, "Veriler Gerçek mi? Etiketler Nasıl Oluşturuldu?")
    kutu(s, 1.1, 2.0, 5.5, 0.9, YESIL, "Tamamı gerçek tweet", 22, ZEMIN)
    yazi(s, 1.1, 3.05, 5.5, 4.0, "1,6 milyon tweetin tamamı, 2009 yılında Twitter'ın arama arayüzü (API) ile toplanmış gerçek kullanıcı paylaşımlarıdır. "
         "Analizde yapay olarak üretilmiş (sentetik) tek bir satır bile yoktur.", 21)
    kutu(s, 6.95, 2.0, 5.5, 0.9, ALTIN, "Etiketler emojiden", 22, ZEMIN)
    yazi(s, 6.95, 3.05, 5.5, 4.0, "Etiketler insanlar tarafından verilmemiştir. :) içeren tweet pozitif, :( içeren tweet negatif kabul edilmiştir. "
         "Bu yönteme uzak denetim (distant supervision) denir.", 21)
    kutu(s, 12.8, 2.0, 5.5, 0.9, CAMGOBEGI, "Emojiler metinden silinmiş", 22, ZEMIN)
    yazi(s, 12.8, 3.05, 5.5, 4.0, "Etiketlendikten sonra emojiler metinden çıkarılmıştır (dosya adındaki \"noemoticon\"). "
         "Böylece model, cevabı emojiye bakarak değil kelimelerden öğrenmek zorundadır.", 21)
    kutu(s, 1.1, 6.6, 17.2, 2.9, KART2, "", 1)
    yazi(s, 1.35, 6.75, 16.8, 2.7, [{"text": "Dikkat edilen noktalar", "kalin": True, "renk": TURUNCU, "boyut": 22},
        {"text": "Ölçeklenebilirlik testinde kullanılan 3,2 ve 6,4 milyon satırlık veriler, gerçek verinin kopyalanmasıyla elde edilmiştir. "
                 "Yeni tweet üretilmemiştir ve bu kopyalar yalnızca süre ölçümünde kullanılmıştır; analiz sonuçlarına girmemiştir.", "madde": True},
        {"text": "Modeli insan gözüyle de denetlemek için Stanford'un elle etiketlediği gerçek test tweetleri kullanılmıştır.", "madde": True}], 20)
    kaynak(s, "Go, Bhayani & Huang (2009), \"Twitter Sentiment Classification using Distant Supervision\", Stanford   |   src/s5_olceklenebilirlik.py → scaled()")
    notlar(s, "Veri setindeki tüm tweetler gerçektir; 2009 yılında Twitter'dan toplanmıştır ve projede sentetik veri "
              "kullanılmamıştır. Etiketler ise emojilere göre otomatik verilmiştir: gülen yüz içeren tweet pozitif, üzgün yüz içeren "
              "tweet negatif sayılmıştır. Ardından emojiler metinden silinmiştir; aksi hâlde model yalnızca emojiye bakarak doğru "
              "cevabı bulurdu. Ölçek testindeki büyük veriler ise gerçek verinin kopyalarıdır ve sadece süre ölçümü için kullanılmıştır.")

    s = sn.slayt()
    baslik(s, "Dil Özellikleri", "Tweetler kısa, gündelik dille yazılmış ve büyük çoğunlukla İngilizce")
    rakam(s, 1.1, 2.4, 3.2, f"{metin.ort_karakter:.0f}", "ortalama karakter")
    rakam(s, 4.5, 2.4, 3.2, f"{metin.ort_kelime:.0f}", "ortalama kelime")
    rakam(s, 7.9, 2.4, 3.2, f"%{metin.mention_yuzde:.0f}", "@kullanıcı içeriyor", CAMGOBEGI)
    rakam(s, 11.3, 2.4, 3.2, f"%{metin.hashtag_yuzde:.1f}".replace(".", ","), "#hashtag içeriyor", CAMGOBEGI)
    ingilizce = v["s1"]["dil_dagilimi_ornek"]["dagilim"]["en"] / v["s1"]["dil_dagilimi_ornek"]["ornek_boyutu"] * 100
    rakam(s, 14.7, 2.4, 3.6, f"%{ingilizce:.0f}", "İngilizce (5.000 örnek)", YESIL)
    yazi(s, 1.1, 4.8, 8.4, 5.4, [{"text": "Bulgular", "kalin": True, "renk": TURUNCU, "boyut": 22},
        {"text": "Tweetlerin yaklaşık yarısı başka bir kullanıcıya yazılmış cevaplardır (@kullanıcı).", "madde": True},
        {"text": "Hashtag kullanımı yalnızca %2 düzeyindedir; bu özellik 2009 yılında henüz yaygın değildi.", "madde": True},
        {"text": f"Kullanıcıların çoğu tek tweet atmıştır (medyan 1, en fazla {int(v['s1']['kullanici_basina_tweet']['max'])}).", "madde": True},
        {"text": "Dil tespiti langdetect kütüphanesiyle yapılmıştır; İngilizce dışı görünenler çoğunlukla çok kısa argo tweetlerdir.", "madde": True}], 19)
    kod(s, 10.0, 4.8, 8.3, 5.4, """-- sorgular/02_metin_ozellikleri.sql
SELECT
  ROUND(AVG(LENGTH(text)), 1)
                     AS ort_karakter,
  ROUND(100 * AVG(CASE
     WHEN text RLIKE '@[A-Za-z0-9_]'
     THEN 1 ELSE 0 END), 1)
                     AS mention_yuzde
FROM tweets_ham""", 17)
    kaynak(s, "sorgular/02_metin_ozellikleri.sql   |   dil tespiti: src/s1_veri_hazirlama.py → detect_language_sample()")
    notlar(s, "Tweetler ortalama 74 karakter ve 13 kelimeden oluşmaktadır. Yaklaşık yarısı başka bir kullanıcıya yazılmış "
              "cevaplardır; hashtag ise sadece yüzde 2 oranında kullanılmıştır. Yüzde hesabında CASE WHEN ifadesiyle her tweet için "
              "1 veya 0 üretilmiş, bunların ortalaması alınmıştır; ortalama doğrudan oranı verir.")

    # ================= 2. BÖLÜM
    bolum(sn, 2, "Temizleme ve Tokenization", f"Öğrenci 2 — {ISIMLER[1].rsplit(' ', 1)[0]}",
          "Bu bölümde ham tweetlerin analiz ve model için kullanılabilir kelime listelerine nasıl dönüştürüldüğü anlatılacaktır.")

    s = sn.slayt()
    baslik(s, "Temizlemeden Önce ve Sonra: Sütunlar", "6 sütunlu ham tablo, 14 sütunlu temiz tabloya dönüştürülmüştür")
    once = [["Ham tablo", "Durum"], ["target", "→ label"], ["id", "aynen"], ["date_str", "→ created_at"],
            ["query (flag)", "kaldırıldı"], ["user", "aynen"], ["text", "aynen"]]
    tablo(s, 1.1, 2.3, 5.2, once, [2.6, 2.6], satir_h=0.68, boyut=17, fontlar={0: KOD_FONT},
          renkler={(1, 1): ALTIN, (3, 1): ALTIN, (4, 1): KIRMIZI, (4, 0): KIRMIZI, (2, 1): YESIL, (5, 1): YESIL, (6, 1): YESIL})
    sonra = [["Temiz tablo", "Açıklama"],
             ["label", "0 = negatif, 1 = pozitif"], ["created_at", "gerçek tarih-saat (UTC)"],
             ["id, user, text", "değişmedi; text karşılaştırma için tutuldu"],
             ["clean_text", "temizlenmiş metin"], ["tokens", "kelime listesi (dizi)"],
             ["hashtags", "#etiketler (dizi)"], ["mentions", "@kullanıcılar (dizi)"],
             ["n_urls, n_mentions, n_hashtags, n_exclaim, n_tokens", "sayımlar"]]
    tablo(s, 6.9, 2.3, 11.4, sonra, [5.2, 6.2], satir_h=0.68, boyut=17, fontlar={0: KOD_FONT},
          renkler={(i, 0): YESIL for i in range(4, 9)} | {(1, 0): ALTIN, (2, 0): ALTIN})
    yazi(s, 1.1, 8.65, 17.2, 1.6, [
        {"text": [("target → label: ", {"kalin": True, "renk": ALTIN}),
                  ("0/4 yerine 0/1 kullanılınca AVG(label) doğrudan pozitif oranını verir.   ", {}),
                  ("date → created_at: ", {"kalin": True, "renk": ALTIN}),
                  ("metin hâlindeki tarih sıralanamaz ve güne göre gruplanamaz; zaman damgasına çevrilmiştir.", {})]}], 18)
    kaynak(s, "src/s1_veri_hazirlama.py → standardize()   |   src/textproc.py → add_entities(), preprocess()")
    notlar(s, "Soldaki tablo ham veriyi, sağdaki tablo temizlenmiş veriyi göstermektedir. Sarı renkli sütunlar dönüştürülmüş, "
              "kırmızı olan kaldırılmış, yeşil olanlar ise yeni eklenmiştir. target sütunu 0 ve 4 yerine 0 ve 1 değerlerini alacak "
              "şekilde label olarak yeniden adlandırılmıştır. Metin hâlindeki tarih gerçek bir zaman damgasına çevrilmiştir. "
              "Hashtag ve kullanıcı etiketleri, metin temizlenmeden önce ayrı sütunlara alınmıştır; böylece silinseler bile kaybolmazlar.")

    s = sn.slayt()
    baslik(s, "Hangi Satırlar Çıkarıldı ve Neden?")
    huni = [(bin_ayrac(s2["girdi_satir"]), "ham tweet", KART, "FFFFFF"),
            (f"− {bin_ayrac(s2['celiskili_cikarilan_satir'])}", "çelişkili etiketli satır", KART3, KIRMIZI),
            (f"− {bin_ayrac(s2['bos_kalan_tweet'])}", "temizlik sonrası boş kalan", KART3, KIRMIZI),
            (bin_ayrac(s2["cikti_satir"]), "temiz tweet", KART, YESIL)]
    for i, (sayi, et, dolgu, renk) in enumerate(huni):
        w = 6.4 - i * 0.5
        kutu(s, 1.1 + i * 0.25, 2.1 + i * 1.95, w, 1.7, dolgu, [sayi, et], 26 if i in (0, 3) else 22, renk)
    cel = v["celiskili"].head(2)
    yazi(s, 8.2, 2.0, 10.2, 4.3, [
        {"text": f"1) Çelişkili etiketler — {bin_ayrac(s2['celiskili_etiketli_id'])} tweet", "kalin": True, "renk": TURUNCU, "boyut": 21},
        {"text": "Bu tweetler veride iki kez yer alır. Metin birebir aynıdır, fakat bir kopyası pozitif, diğeri negatif etiketlidir. "
                 "Tweet hem :) hem :( içerdiği için iki gruba da girmiştir. Hangi etiketin doğru olduğu bilinemeyeceği için iki kopya da çıkarılmıştır."},
        {"text": f"Örnek (id {cel.iloc[0].id}, etiket 0 ve 1):", "renk": SOLUK, "boyut": 16, "aralik": 2},
        {"text": "\"" + str(cel.iloc[0].text).strip()[:95] + "…\"", "font": KOD_FONT, "renk": CAMGOBEGI, "boyut": 15}], 18)
    bos = [str(t).strip() for t in v["bos"]["text"]]
    yazi(s, 8.2, 6.5, 10.2, 3.7, [
        {"text": f"2) Boş kalan tweetler — {bin_ayrac(s2['bos_kalan_tweet'])} tweet", "kalin": True, "renk": TURUNCU, "boyut": 21},
        {"text": "Yalnızca @kullanıcı, bağlantı veya \"where are you\" gibi yalnızca dolgu kelimelerinden (stopword) oluşan tweetler temizlikten sonra "
                 "tamamen boşalmıştır. Bu satırlar hiçbir kelime taşımadığı için analizden çıkarılmıştır."},
        {"text": "Örnekler:  " + "   ".join(f"\"{b}\"" for b in [bos[0], bos[-1]]), "font": KOD_FONT, "renk": CAMGOBEGI, "boyut": 15}], 18)
    kaynak(s, "src/s2_on_isleme.py → celiskili_idler()   |   SQL: SELECT id FROM tweets_ham GROUP BY id HAVING COUNT(DISTINCT label) = 2")
    notlar(s, "Temizlik sırasında iki tür satır çıkarılmıştır. Birincisi çelişkili etiketli tweetlerdir: 1.685 tweet veride iki kez "
              "geçmektedir ve bir kopyası pozitif, diğeri negatif etiketlidir. Bu tweetler hem gülen hem üzgün yüz içerdiği için iki "
              "kez toplanmıştır. Hangi etiketin doğru olduğunu bilemediğimiz için her iki kopya da silinmiştir; toplam 3.370 satır. "
              "İkincisi, temizlikten sonra hiç kelimesi kalmayan tweetlerdir; bunlar yalnızca kullanıcı adı veya bağlantıdan oluşur.")

    s = sn.slayt()
    baslik(s, "Temizleme Adımları ve Gerekçeleri", "Tüm adımlar Spark'ın yerleşik fonksiyonlarıyla yazılmıştır; işlem 12 çekirdekte paralel yürür")
    adim = [("HTML kodlarını çöz", "&amp; → &   (Twitter bazı karakterleri kodlu kaydeder)"),
            ("Küçük harfe çevir", "Happy, HAPPY, happy → tek kelime sayılsın"),
            ("Bağlantıları sil", "http://… adresleri duygu taşımaz"),
            ("@kullanıcıları sil", "kişi adları duygu taşımaz (ayrı sütuna alındı)"),
            ("# işaretini sil", "#happy → happy: kelime korunur"),
            ("Uzatılmış harfleri kısalt", "sooooo → soo, yeahhh → yeahh"),
            ("Noktalama ve sayıları sil", "!!!, ..., 420 gibi işaretler atılır"),
            ("Kelimelere böl", "RegexTokenizer: boşluklardan böler, tek harfleri atar"),
            ("Dolgu kelimelerini (stopword) sil", "StopWordsRemover: the, is, and… (not, no, don't, can't korunur)")]
    satirlar = [["#", "Adım", "Neden?"]] + [[str(i), a, b] for i, (a, b) in enumerate(adim, 1)]
    tablo(s, 1.1, 2.2, 17.2, satirlar, [0.7, 5.2, 11.3], satir_h=0.72, boyut=18)
    kaynak(s, "src/textproc.py → clean_text() (1–7. adımlar), build_token_stages() (8–9. adımlar), preprocess()")
    notlar(s, "Temizleme dokuz adımda yapılmıştır. Her adımın bir gerekçesi vardır: büyük-küçük harf farkı aynı kelimenin farklı "
              "sayılmasına yol açar, bağlantılar ve kullanıcı adları duygu taşımaz, noktalama işaretleri kelime sayımını bozar. "
              "Kelimelere bölme ve dolgu kelimelerini (stopword) silme işlemleri için Spark ML kütüphanesinin hazır bileşenleri kullanılmıştır. "
              "Önemli bir tasarım kararı olarak not, no ve never gibi olumsuzluk kelimeleri silinmemiştir.")

    s = sn.slayt()
    a = v["adim"]
    baslik(s, "Bir Tweetin Adım Adım Temizlenmesi", f"Veri setinden gerçek bir tweet (id {a['id']}, pozitif etiketli)")
    kutu(s, 1.1, 2.15, 17.2, 0.85, KART, a["ham"], 16, "FFFFFF", KOD_FONT, False, PP_ALIGN.LEFT)
    satirlar = [["Adım", "Sonuç"]]
    onceki = a["ham"]
    for ad, sonuc in a["adimlar"]:
        satirlar.append([ad, sonuc.strip() if sonuc != onceki else "(bu tweette değişiklik yok)"])
        onceki = sonuc
    satirlar.append(["Kelimelere bölünür", ", ".join(a["kelimelere_bolunmus"])])
    satirlar.append(["Dolgu kelimeleri (stopword) silinir", ", ".join(a["stopword_sonrasi"])])
    renk = {(len(satirlar) - 1, 1): YESIL} | {(i, 1): SOLUK for i, r in enumerate(satirlar) if r[1].startswith("(bu")}
    tablo(s, 1.1, 3.2, 17.2, satirlar, [5.0, 12.2], satir_h=0.66, boyut=15, renkler=renk, fontlar={1: KOD_FONT})
    yazi(s, 1.1, 9.85, 17.2, 0.5, f"Ayrı sütunlara alınanlar → hashtags: {a['hashtags']}   mentions: {a['mentions']}", 16, CAMGOBEGI, KOD_FONT)
    kaynak(s, "src/s2_adim_adim_ornek.py (her adımın ara sonucunu kaydeder)   |   reports/s2_adim_adim_ornek.json")
    notlar(s, "Bu tabloda veri setinden alınmış gerçek bir tweetin her temizlik adımından sonraki hâli gösterilmektedir. "
              "Önce harfler küçültülür, ardından bağlantı ve kullanıcı adı silinir. Hashtag işareti kaldırılır ama kelime korunur. "
              "yeahhh kelimesi yeahh olarak kısaltılır, noktalama işaretleri atılır. Son olarak metin kelimelere bölünür ve it, is, "
              "the gibi konu ve duygu taşımayan dolgu kelimeleri (stopword) silinir. En alttaki satır, modelin ve SQL sorgularının kullandığı kelime listesidir.")

    s = sn.slayt()
    baslik(s, "Aynı Kelimenin Farklı Yazımları", "Temizlik, aynı anlamdaki farklı yazımları tek bir kelimede birleştirir")
    hp = [["Tweette yazılan", "Temizlik sonrası"]] + [[t, ", ".join(k)] for t, k in a["happy_ornekleri"]]
    tablo(s, 1.1, 2.3, 7.4, hp, [3.7, 3.7], satir_h=0.72, boyut=19, fontlar={0: KOD_FONT, 1: KOD_FONT},
          renkler={(i, 1): YESIL for i in range(1, 5)} | {(i, 1): ALTIN for i in range(5, 7)})
    yazi(s, 9.0, 2.2, 9.3, 5.4, [
        {"text": "Nasıl birleşiyor?", "kalin": True, "renk": TURUNCU, "boyut": 22},
        {"text": [("Happy / HAPPY → happy: ", {"kalin": True}), ("küçük harfe çevirme sayesinde.", {})], "madde": True},
        {"text": [("happy!! / HAPPY :) → happy: ", {"kalin": True}), ("noktalama ve işaretler silindiği için.", {})], "madde": True},
        {"text": [("#happy → happy: ", {"kalin": True}), ("# işareti silinip kelime korunduğu için.", {})], "madde": True},
        {"text": [("happyyyy / happyyyyyyy → happyy: ", {"kalin": True}),
                  ("3 ve daha fazla tekrar eden harf 2'ye indirilir. Uzatılmış yazımlar birbiriyle birleşir; "
                   "vurgu bilgisi tamamen kaybolmasın diye happy'den ayrı tutulur.", {})], "madde": True}], 19)
    rakam(s, 9.0, 7.7, 4.4, bin_ayrac(s2["sozluk_boyutu"]["ham_bosluk_bolmeli"]), "farklı kelime (önce)", KIRMIZI)
    rakam(s, 13.9, 7.7, 4.4, bin_ayrac(s2["sozluk_boyutu"]["temiz_token"]), "farklı kelime (sonra)", YESIL)
    kod(s, 1.1, 7.7, 7.4, 2.3, """# src/textproc.py -> clean_text()
c = F.lower(col)
c = F.regexp_replace(c, r"(\\w)\\1{2,}", "$1$1")
c = F.regexp_replace(c, r"[^a-z' ]", " ")""", 15)
    kaynak(s, "src/s2_adim_adim_ornek.py → happy_ornekleri   |   reports/s2_on_isleme.json → sozluk_boyutu")
    notlar(s, "Temizlemenin en önemli etkisi, aynı kelimenin farklı yazımlarını birleştirmesidir. Büyük harfli HAPPY, ünlemli happy "
              "ve hashtagli happy temizlikten sonra aynı kelime olur. Harf uzatmaları ise iki harfe indirilir; bu sayede happyyyy ve "
              "happyyyyyyy aynı kelimede birleşir. Bunun sonucunda farklı kelime sayısı yaklaşık 1,19 milyondan 257 bine, yani yüzde "
              "78 oranında azalmıştır. Daha küçük bir kelime dağarcığı hem sayımları anlamlı kılar hem de modeli hızlandırır.")

    s = sn.slayt()
    st, stt = v["stop"], v["stop_tablo"]
    baslik(s, "Dolgu Kelimeleri (Stopword) Nasıl Belirlendi?", "Liste veriden türetilmemiştir; Spark'ın hazır listesi kullanılmış ve kararlar veriyle sınanmıştır")
    kutu(s, 1.1, 2.3, 7.6, 0.8, KART, "Listenin kaynağı", 20, ALTIN)
    yazi(s, 1.2, 3.25, 7.4, 3.2, [
        {"text": f"Spark'ın içinde gelen İngilizce liste: {st['spark_liste_boyutu']} kelime (Snowball / PostgreSQL listesi, NLTK ile genişletilmiş).", "madde": True},
        {"text": "Bu kelimeler cümleyi dilbilgisi olarak kuran zamir, edat, bağlaç ve yardımcı fiillerdir: i, the, of, and, is…", "madde": True},
        {"text": "\"Anlamsız\" değil, konuyu taşımayan dolgu kelimeleridir.", "madde": True}], 18)
    kutu(s, 1.1, 6.55, 7.6, 0.8, KART, "Listeye yapılan değişiklikler", 20, ALTIN)
    yazi(s, 1.2, 7.5, 7.4, 2.7, [
        {"text": [(f"{len(st['listeden_cikarilan_olumsuzluklar'])} olumsuzluk listeden çıkarıldı: ", {"kalin": True, "renk": YESIL}),
                  ("not, no, don't, can't, isn't… (duyguyu tersine çevirirler)", {})], "madde": True},
        {"text": [(f"{len(st['eklenen_kelimeler'])} kelime eklendi: ", {"kalin": True, "renk": ALTIN}),
                  (", ".join(st["eklenen_kelimeler"]) + " (HTML kalıntısı ve argo)", {})], "madde": True},
        {"text": f"Kullanılan liste: {st['son_liste_boyutu']} kelime.", "madde": True}], 18)
    satirlar = [["Kelime", "Geçtiği tweet", "Pozitif oranı", "Yorum"]]
    yorum = {"the": "nötr → silmek doğru", "a": "nötr → silmek doğru", "and": "nötr → silmek doğru", "of": "nötr → silmek doğru",
             "i": "hafif negatif", "my": "hafif negatif", "you": "pozitif eğilimli",
             "not": "güçlü negatif → korundu", "no": "güçlü negatif → korundu", "sad": "karşılaştırma", "love": "karşılaştırma"}
    renk = {}
    for i, r in enumerate(stt.itertuples(), 1):
        satirlar.append([r.kelime, f"%{r.tweet_yuzdesi:.1f}".replace(".", ","), f"{r.pozitif_orani:.2f}".replace(".", ","), yorum.get(r.kelime, "")])
        renk[(i, 2)] = YESIL if r.pozitif_orani >= 0.6 else (KIRMIZI if r.pozitif_orani <= 0.42 else "FFFFFF")
        if r.grup != "stopword":
            renk[(i, 0)] = SOLUK if r.grup == "karsilastirma" else CAMGOBEGI
    tablo(s, 9.2, 2.3, 9.1, satirlar, [1.5, 2.1, 2.1, 3.4], satir_h=0.6, boyut=16, renkler=renk, fontlar={0: KOD_FONT})
    yazi(s, 9.2, 9.6, 9.1, 0.7, f"Verinin genel pozitif oranı {st['genel_pozitif_orani']:.2f}".replace(".", ",") +
         ". 0,50'ye yakın değer, kelimenin duygu taşımadığını gösterir.", 15, SOLUK)
    kaynak(s, "src/s2_stopword_kontrol.py   |   src/textproc.py → NEGATIONS, build_token_stages()   |   reports/tables/s2_stopword_kontrol.csv")
    notlar(s, "Dolgu kelimesi listesi veriden çıkarılmamıştır; Spark'ın içinde hazır gelen, Snowball ve NLTK kaynaklı 181 kelimelik "
              "İngilizce liste kullanılmıştır. Bu kelimeler cümleyi dilbilgisi olarak kurar ama konu taşımaz. Liste üzerinde iki "
              "değişiklik yapılmıştır: olumsuzluk kelimeleri listeden çıkarılmış, Twitter'a özgü HTML kalıntıları eklenmiştir. "
              "Kararlar veriyle sınanmıştır: 'the', 'a', 'and' gibi kelimeleri içeren tweetlerin pozitif oranı 0,50 civarındadır; "
              "yani bu kelimeler duygu taşımaz. 'not' ve 'no' ise belirgin biçimde negatiftir; bu nedenle korunmuştur. "
              "Öte yandan 'i', 'my' ve 'you' tam nötr değildir: insanlar kendilerinden bahsederken daha çok şikâyet etmekte, "
              "karşısındakine yazarken daha olumlu olmaktadır. Hazır liste genel amaçlı olduğu için bu kelimeleri de siler; "
              "duygu analizi açısından bu küçük bir bilgi kaybıdır ve geliştirilebilecek bir noktadır.")

    # ================= 3. BÖLÜM
    bolum(sn, 3, "Spark SQL ile Aggregation", f"Öğrenci 3 — {ISIMLER[2].rsplit(' ', 1)[0]}",
          "Bu bölümde temizlenmiş veriden Spark SQL ile kelime, hashtag, zaman ve kullanıcı bazlı özet tabloların nasıl çıkarıldığı anlatılacaktır.")

    s = sn.slayt()
    baslik(s, "Spark SQL ile Kelime Sayımı", "EXPLODE her tweetin kelime listesini satırlara açar, GROUP BY ise aynı kelimeleri toplar")
    kutu(s, 1.1, 2.5, 4.0, 0.8, KART, "tweets tablosu", 18, ALTIN)
    kutu(s, 1.1, 3.4, 4.0, 1.6, KART2, "label | tokens\n1 | [love, day]\n0 | [hate, day]", 16, "FFFFFF", KOD_FONT, False)
    kutu(s, 5.4, 2.5, 3.8, 0.8, KART, "EXPLODE sonrası", 18, ALTIN)
    kutu(s, 5.4, 3.4, 3.8, 2.4, KART2, "label | kelime\n1 | love\n1 | day\n0 | hate\n0 | day", 16, "FFFFFF", KOD_FONT, False)
    kutu(s, 1.1, 6.1, 8.1, 0.8, KART, "GROUP BY kelime sonrası", 18, ALTIN)
    kutu(s, 1.1, 7.0, 8.1, 1.8, KART2, "kelime | frekans | pozitif | negatif\nday    | 2       | 1       | 1\nlove   | 1       | 1       | 0", 16, "FFFFFF", KOD_FONT, False)
    kod(s, 9.6, 2.5, 8.7, 6.3, """-- sorgular/04_en_sik_kelimeler.sql
SELECT kelime,
       COUNT(*)              AS frekans,
       SUM(label)            AS pozitif,
       COUNT(*) - SUM(label) AS negatif
FROM (SELECT label,
             EXPLODE(tokens) AS kelime
      FROM tweets)
GROUP BY kelime
ORDER BY frekans DESC
LIMIT 25""", 18)
    yazi(s, 1.1, 9.0, 17.2, 1.2, "label 1 = pozitif, 0 = negatif olduğundan SUM(label) pozitif tweet sayısını, AVG(label) ise pozitif oranını verir. "
         "Projedeki diğer tüm analizler de aynı kalıpla yazılmıştır.", 18, SOLUK)
    kaynak(s, "sorgular/04_en_sik_kelimeler.sql   |   src/s3_aggregation.py → SORGULAR listesi   |   src/sql_calistir.py")
    notlar(s, "Spark SQL'de kelime saymanın yolu EXPLODE fonksiyonudur. tokens sütunu her tweet için bir kelime dizisidir; EXPLODE "
              "bu diziyi her kelime ayrı bir satır olacak şekilde açar. Ardından GROUP BY ile aynı kelimeler bir araya getirilip sayılır. "
              "GROUP BY bir geniş dönüşümdür (wide transformation): aynı kelimeler aynı makinede toplanmak için ağ üzerinden taşınır, "
              "buna shuffle denir.")

    s = sn.slayt()
    baslik(s, "Hangi Kelimeler Hangi Duyguyu Taşıyor?")
    resim(s, "grafik_en_sik_kelimeler.png", 1.1, 2.0, h=7.9, aciklama="En sık 25 kelime")
    resim(s, "grafik_pozitif_negatif_kelimeler.png", 9.3, 2.0, w=9.2, aciklama="En pozitif ve en negatif kelimeler")
    yazi(s, 9.4, 6.4, 9.0, 3.8, [{"text": "Grafiklerin okunması", "kalin": True, "renk": TURUNCU, "boyut": 20},
        {"text": "Sol: yeşil kısım kelimenin pozitif tweetlerde, kırmızı kısım negatif tweetlerde geçme sayısıdır.", "madde": True},
        {"text": "Sağ: en az 500 kez geçen kelimeler arasında, o kelimeyi içeren tweetlerin hangi oranda pozitif / negatif olduğu.", "madde": True},
        {"text": "En sık kelime \"not\" ve çoğunlukla negatif tweetlerde geçiyor; olumsuzlukların korunması bu yüzden önemlidir.", "madde": True}], 18)
    kaynak(s, "grafik_en_sik_kelimeler(), grafik_pozitif_negatif_kelimeler()  ←  sorgular/04_, 05_, 06_ .sql")
    notlar(s, "Soldaki grafik en sık geçen 25 kelimeyi göstermektedir. Sağdaki grafiklerde en az 500 kez geçen kelimeler arasından "
              "en pozitif ve en negatif olanlar yer almaktadır. 500 sınırı, birkaç kez geçen nadir kelimelerin yanıltıcı biçimde yüzde "
              "100 çıkmasını önlemek için konmuştur. Negatif listedeki 'farrah' kelimesi, Farrah Fawcett'in 25 Haziran 2009'daki "
              "ölümünden kaynaklanmaktadır; bu, toplumsal bir olayın veriye doğrudan yansımasıdır.")

    s = sn.slayt()
    baslik(s, "Hashtagler ve Anlamları")
    resim(s, "grafik_en_sik_hashtagler.png", 1.1, 2.0, h=7.6, aciklama="En popüler 15 hashtag")
    anlam = {"followfriday": "Cuma günü takip önerisi geleneği", "fb": "Tweet'in Facebook'a da gönderilmesi işareti",
             "ff": "followfriday kısaltması", "squarespace": "Squarespace şirketinin iPhone hediye kampanyası",
             "iranelection": "Haziran 2009 İran seçimi protestoları", "seb": "#seb-day: YouTuber Seb Lefebvre'in doğum günü",
             "musicmonday": "Pazartesi müzik önerisi", "fail": "Başarısızlık / hayal kırıklığı tepkisi"}
    h = v["07_en_sik_hashtagler"].head(8)
    satir = [x for _, r in h.iterrows() for x in (
        {"text": [("#" + r.hashtag, {"kalin": True, "renk": ALTIN}),
                  (f"   {bin_ayrac(int(r.frekans))} kez · %{r.pozitif_orani * 100:.0f} pozitif", {"renk": SOLUK, "boyut": 15})], "aralik": 0},
        {"text": anlam.get(r.hashtag, "—"), "aralik": 8})]
    yazi(s, 11.5, 2.0, 6.9, 8.2, satir, 18)
    kaynak(s, "grafik_en_sik_hashtagler() ← 07_en_sik_hashtagler.sql   |   anlamlar: 90_hashtag_detay.sql, 91_hashtag_ile_gecen_kelimeler.sql")
    notlar(s, "Grafikte en çok kullanılan 15 hashtag yer almaktadır; yeşil çubuklar çoğunlukla pozitif, kırmızı çubuklar çoğunlukla "
              "negatif tweetlerde kullanılanlardır. Sağdaki anlamlar, her hashtagin tweetleri ve birlikte geçtiği kelimeler SQL ile "
              "incelenerek belirlenmiştir. Örneğin #squarespace ile en sık 'iphone' ve 'win' kelimeleri geçmektedir; bu bir iPhone "
              "hediye kampanyasıdır. #iranelection yalnızca yüzde 15 pozitiftir; dönemin siyasi olaylarına verilen tepkiyi yansıtır.")

    s = sn.slayt()
    baslik(s, "Bir Grubun İçeriğinin İncelenmesi", "Grafikteki her çubuk bir GROUP BY grubudur; içeriği WHERE ile filtrelenerek görülür")
    kod(s, 1.1, 2.4, 8.6, 3.4, """-- sorgular/90_hashtag_detay.sql
SELECT user, created_at, text
FROM tweets
WHERE ARRAY_CONTAINS(hashtags, :hashtag)
LIMIT 20
-- python src\\sql_calistir.py
--     90_hashtag_detay hashtag=fb""", 16)
    kod(s, 1.1, 6.1, 8.6, 3.9, """-- sorgular/91_hashtag_ile_gecen_kelimeler.sql
SELECT kelime, COUNT(*) AS adet
FROM (SELECT EXPLODE(tokens) AS kelime
      FROM tweets
      WHERE ARRAY_CONTAINS(hashtags, :hashtag))
WHERE kelime <> :hashtag
GROUP BY kelime
ORDER BY adet DESC LIMIT 15""", 16)
    yazi(s, 10.2, 2.4, 8.1, 7.6, [{"text": "Yöntem", "kalin": True, "renk": TURUNCU, "boyut": 22},
        {"text": "hashtags sütunu bir dizi olduğu için ARRAY_CONTAINS ile filtrelenir.", "madde": True},
        {"text": "90 numaralı sorgu, seçilen hashtagi içeren tweetleri listeler.", "madde": True},
        {"text": "91 numaralı sorgu, o hashtagle birlikte en sık geçen kelimeleri verir; hashtagin anlamı buradan anlaşılır.", "madde": True},
        {"text": "Aynı yöntem kelimeler (92_kelime_detay) ve kullanıcılar (93_kullanici_detay) için de hazırlanmıştır.", "madde": True},
        {"text": ":hashtag bir parametredir; değer komut satırından verilir, sorgu dosyası değişmez.", "madde": True}], 19)
    kaynak(s, "src/sql_calistir.py → sorgu_calistir()   |   sorgular/90_ … 93_ .sql")
    notlar(s, "Grafikteki bir çubuğun hangi tweetlerden oluştuğunu görmek için aynı tablo WHERE koşuluyla o gruba göre filtrelenir. "
              "Hashtagler dizi olarak saklandığından ARRAY_CONTAINS fonksiyonu kullanılmıştır. :hashtag ifadesi Spark'ın parametreli "
              "sorgu özelliğidir; böylece aynı sorgu farklı hashtagler için tekrar yazılmadan çalıştırılabilir.")

    s = sn.slayt()
    baslik(s, "Zaman ve Kullanıcı Analizi")
    resim(s, "grafik_saat_ve_gun.png", 1.1, 2.0, w=10.4, aciklama="Saate ve haftanın gününe göre tweet sayısı")
    resim(s, "grafik_kullanici_gruplari.png", 1.1, 5.9, w=10.4, aciklama="Kullanıcı grupları")
    yk = v["12_gunun_yukselen_kelimesi"].sort_values("lift", ascending=False).head(6)
    satir = [{"text": "Günün yükselen kelimesi", "kalin": True, "renk": TURUNCU, "boyut": 20, "aralik": 4},
             {"text": "lift = kelimenin o günkü payı ÷ tüm verideki payı", "renk": SOLUK, "boyut": 14, "aralik": 10}]
    satir += [{"text": [(str(r.gun)[5:], {"renk": SOLUK}), (f"  {r.kelime}", {"kalin": True, "renk": ALTIN}), (f"  ×{r.lift:.0f}", {})], "aralik": 6}
              for _, r in yk.iterrows()]
    satir += [{"text": "carradine, mcmahon ve fawcett, o günlerde hayatını kaybeden ünlülerin adlarıdır.", "renk": SOLUK, "boyut": 15}]
    kutu(s, 12.0, 2.0, 6.3, 8.0, KART2, "", 1)
    yazi(s, 12.2, 2.15, 6.0, 7.8, satir, 18)
    kaynak(s, "grafik_saat_ve_gun() ← 09_, 10_ .sql   |   grafik_kullanici_gruplari() ← 14_ .sql   |   12_gunun_yukselen_kelimesi.sql")
    notlar(s, "Saatler UTC cinsindendir; tweetlerin çoğu ABD'den atıldığı için yoğunluk orada akşam saatlerine denk gelmektedir. "
              "Kullanıcıların büyük çoğunluğu veri setinde yalnızca bir tweet ile yer almaktadır. Sağdaki tablo, her gün normale göre "
              "en çok artan kelimeyi göstermektedir. Örneğin lift değeri 57 olan bir kelime o gün normalin 57 katı kullanılmıştır. "
              "Bu basit ölçüt, ünlü ölümleri gibi toplumsal olayları otomatik olarak yakalamaktadır.")

    # ================= 4. BÖLÜM
    bolum(sn, 4, "Duygu Sınıflandırma Modeli", f"Öğrenci 4 — {ISIMLER[3].rsplit(' ', 1)[0]}",
          "Bu bölümde bir tweetin pozitif mi negatif mi olduğunu metninden tahmin eden modelin nasıl kurulduğu ve ne kadar başarılı olduğu anlatılacaktır.")

    s = sn.slayt()
    baslik(s, "Modelin Yapısı", "Spark ML Pipeline: dört aşama arka arkaya çalışır")
    asama = [("tokens", "[love, sunny, day]"), ("HashingTF", "kelimeleri sayıya çevirir\n→ 262.144 sütunlu vektör"),
             ("IDF", "her yerde geçen kelimenin\nağırlığını düşürür"), ("Sınıflandırıcı", "Lojistik Regresyon\nveya Naive Bayes")]
    for i, (b, a) in enumerate(asama):
        x = 1.1 + i * 4.35
        kutu(s, x, 2.5, 3.9, 0.9, ALTIN, b, 20, ZEMIN)
        kutu(s, x, 3.5, 3.9, 1.6, KART, a, 17, "FFFFFF", METIN_FONT, False)
        if i < 3:
            ok = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 3.95), Inches(2.75), Inches(0.35), Inches(0.4))
            ok.fill.solid(); ok.fill.fore_color.rgb = rgb(SOLUK); ok.line.fill.background()
    kod(s, 1.1, 5.6, 9.4, 4.4, """# src/s4_model.py  ->  model_hattlari()
Pipeline(stages=[
  HashingTF(inputCol="tokens", outputCol="tf",
            numFeatures=2 ** 18),
  IDF(inputCol="tf", outputCol="features"),
  LogisticRegression(maxIter=30, regParam=0.01)])

egitim, test = veri.randomSplit([0.8, 0.2], seed=42)
model = hat.fit(egitim)""", 16)
    yazi(s, 10.9, 5.6, 7.4, 4.6, [{"text": "Değerlendirme yöntemi", "kalin": True, "renk": TURUNCU, "boyut": 20},
        {"text": f"Veri %80 eğitim ({bin_ayrac(v['s4']['egitim_tweet'])}) ve %20 test ({bin_ayrac(v['s4']['test_tweet'])}) olarak ayrılmıştır.", "madde": True},
        {"text": "Model, test tweetlerini eğitim sırasında hiç görmemiştir.", "madde": True},
        {"text": "Ek olarak insanların etiketlediği 359 tweetle de sınanmıştır.", "madde": True},
        {"text": "Ölçüt: doğruluk = doğru tahmin ÷ toplam tahmin.", "madde": True}], 18)
    kaynak(s, "src/s4_model.py → model_hattlari(), dogruluk(), elle_etiketli_test()")
    notlar(s, "Model dört aşamalı bir Spark ML Pipeline olarak kurulmuştur. Bilgisayar kelimelerle doğrudan hesap yapamadığı için "
              "HashingTF her kelimeyi bir sütun numarasına çevirir ve tweetteki kelimeleri sayar. IDF, 'day' gibi neredeyse her tweette "
              "geçen kelimelerin ağırlığını düşürür ve ayırt edici kelimeleri öne çıkarır. Son aşamada sınıflandırıcı pozitif ya da "
              "negatif kararı verir. Veri yüzde 80 eğitim, yüzde 20 test olarak ayrılmıştır.")

    s = sn.slayt()
    baslik(s, "Model Sonuçları")
    resim(s, "grafik_model_karsilastirma.png", 1.1, 2.0, w=9.6, aciklama="Model doğrulukları")
    cm = v["20_model_dogrulugu"].iloc[0]
    rakam(s, 11.2, 2.0, 3.4, f"%{lr['test_dogruluk'] * 100:.1f}".replace(".", ","), "Lojistik Regresyon, test", YESIL)
    rakam(s, 14.9, 2.0, 3.4, f"%{lr['elle_etiketli_dogruluk'] * 100:.1f}".replace(".", ","), "elle etiketli 359 tweet", YESIL)
    kutu(s, 11.2, 4.3, 7.1, 0.7, KART, "Karışıklık matrisi (SQL ile hesaplanmıştır)", 17, ALTIN)
    for i, (et, val, renk) in enumerate([("doğru pozitif", cm.dogru_pozitif, YESIL), ("yanlış negatif", cm.yanlis_negatif, KIRMIZI),
                                         ("yanlış pozitif", cm.yanlis_pozitif, KIRMIZI), ("doğru negatif", cm.dogru_negatif, YESIL)]):
        x = 11.2 + (i % 2) * 3.6; y = 5.1 + (i // 2) * 1.25
        kutu(s, x, y, 3.5, 1.15, KART2, f"{bin_ayrac(int(val))}\n{et}", 17, renk)
    yazi(s, 1.1, 7.3, 9.6, 2.9, [
        {"text": f"Lojistik Regresyon en yüksek doğruluğu vermiştir. Naive Bayes biraz geride kalmış, ancak {nb['egitim_suresi_sn']:.0f} saniyede eğitilmiştir (LR: {lr['egitim_suresi_sn']:.0f} sn).", "madde": True},
        {"text": "İnsanların etiketlediği tweetlerde de başarı benzerdir: emojiyle etiketlenmiş veriden öğrenmek işe yaramaktadır.", "madde": True},
        {"text": f"Yanlış pozitif ({bin_ayrac(int(cm.yanlis_pozitif))}) sayısı yanlış negatiften ({bin_ayrac(int(cm.yanlis_negatif))}) biraz fazladır.", "madde": True}], 18)
    kaynak(s, "grafik_model_karsilastirma() ← reports/s4_model.json   |   karışıklık matrisi: sorgular/20_model_dogrulugu.sql")
    notlar(s, "Lojistik Regresyon modeli test kümesinde yaklaşık yüzde 78, insanların etiketlediği tweetlerde ise yaklaşık yüzde 82 "
              "doğruluk elde etmiştir. Karışıklık matrisi, modelin hangi tür hatayı daha çok yaptığını gösterir: gerçekte negatif olup "
              "pozitif tahmin edilen tweetler, tersinden biraz daha fazladır. Bu matris 'tahminler' tablosu üzerinde SQL ile, "
              "gerçek etiket ile tahminin karşılaştırılmasıyla hesaplanmıştır.")

    # ================= 5. BÖLÜM
    bolum(sn, 5, "Görselleştirme ve Ölçeklenebilirlik", f"Öğrenci 5 — {ISIMLER[4].rsplit(' ', 1)[0]}",
          "Bu bölümde eğilimlerin zamana göre değişimi ve veri büyüklüğünün işlem süresine etkisi incelenecektir.")

    s = sn.slayt()
    baslik(s, "Duygunun Zamana Göre Değişimi")
    resim(s, "grafik_gunluk_trend.png", 1.1, 1.9, w=17.2, aciklama="Günlük tweet hacmi ve pozitif oranı")
    yazi(s, 1.1, 8.25, 17.2, 2.0, [
        {"text": "Sütunlar günlük tweet sayısını (sol eksen), yeşil çizgi o günün pozitif oranını (sağ eksen) gösterir. Verinin toplanmadığı günler boştur.", "madde": True, "aralik": 4},
        {"text": [("Dikkat: ", {"kalin": True, "renk": KIRMIZI}),
                  ("17 Haziran'dan sonra tüm etiketler negatiftir. Bu gerçek bir duygu düşüşü değildir; veri seti hazırlanırken bu günlerde "
                   "yalnızca :( içeren tweetler toplanmıştır.", {})], "madde": True}], 18)
    kaynak(s, "grafik_gunluk_trend()  ←  08_gunluk_trend.sql")
    notlar(s, "Grafikte her günün tweet sayısı ve pozitif oranı görülmektedir. Pozitif oranı Haziran ortasına kadar yüzde 55–65 "
              "civarındadır. 17 Haziran'dan sonra oran sıfıra düşmektedir. SQL ile yapılan kontrolde bu günlerde hiç pozitif etiketli "
              "tweet olmadığı görülmüştür. Bu durum veri toplama yönteminden kaynaklanmaktadır ve eğilim yorumlanırken dikkate alınmalıdır.")

    s = sn.slayt()
    baslik(s, "Modelin Gözünden Eğilim")
    resim(s, "grafik_etiket_vs_model.png", 1.1, 1.9, w=17.2, aciklama="Etiket ve model tahminine göre günlük pozitif oranı")
    yazi(s, 1.1, 8.25, 17.2, 2.0, [
        {"text": "Model, eğitimde görmediği test tweetlerine uygulanmıştır. 16 Haziran'a kadar sarı (model) ve yeşil (etiket) çizgi neredeyse "
                 "üst üstedir: model, etiketi olmayan yeni tweetlerde de eğilimi doğru izleyebilmektedir.", "madde": True, "aralik": 4},
        {"text": "17 Haziran sonrasında etiket %0, model %22 pozitif bulmuştur: bu günlerin tweetleri gerçekten çoğunlukla olumsuzdur, ancak "
                 "hepsi değil. Sonuç: eğilim çıkarmak için örneklemin de dengeli olması gerekir.", "madde": True}], 17)
    kaynak(s, "grafik_etiket_vs_model()  ←  21_gunluk_tahmin_trendi.sql (tablo: tahminler)")
    notlar(s, "Yeşil çizgi veri setinin etiketini, sarı çizgi modelin tahminini göstermektedir. İki çizginin Haziran ortasına kadar "
              "örtüşmesi, modelin etiketsiz yeni tweetlere uygulanarak eğilim çıkarmakta kullanılabileceğini göstermektedir. "
              "Araştırma sorusunun cevabı da buradadır: milyonlarca metinden eğilim çıkarmak için metinden duyguyu tahmin eden bir "
              "model, dengeli bir örneklem ve zamana göre izleme birlikte kullanılmalıdır.")

    s = sn.slayt()
    baslik(s, "Hashtaglerin Günlük Seyri")
    resim(s, "grafik_hashtag_gunluk.png", 1.1, 1.9, w=17.2, aciklama="Popüler hashtaglerin günlük kullanımı")
    yazi(s, 1.1, 8.25, 17.2, 2.0, [
        {"text": "#followfriday her Cuma zirve yapmaktadır; bu haftalık bir döngüdür.", "madde": True},
        {"text": "#iranelection, 12 Haziran seçiminin ardından aniden ortaya çıkmaktadır: toplumsal olaylar sosyal medyaya anında yansır.", "madde": True}], 18)
    kaynak(s, "grafik_hashtag_gunluk()  ←  11_hashtag_gunluk.sql")
    notlar(s, "Bu grafikte en popüler altı hashtagin günlük kullanımı görülmektedir. SQL sorgusunda önce WITH ile en popüler altı "
              "hashtag bulunmuş, ardından JOIN ile yalnızca bu hashtaglerin günlük sayıları alınmıştır. followfriday her Cuma "
              "yükselmektedir; iranelection ise İran'daki seçimin hemen ardından gündeme girmiştir.")

    s = sn.slayt()
    baslik(s, "Veri Büyüklüğünün İşlem Süresine Etkisi")
    resim(s, "grafik_veri_boyutu_sure.png", 1.1, 1.9, w=10.0, aciklama="Veri büyüklüğü ve süre")
    tablo_satir = [["Satır sayısı", "Süre (sn)"]] + [[f"{r.satir / 1e6:.2f} M".replace(".", ","),
                                                    f"{r.on_isleme_sn + r.aggregation_sn:.1f}".replace(".", ",")] for _, r in boyut.iterrows()]
    tablo(s, 11.6, 1.9, 6.7, tablo_satir, [3.35, 3.35], satir_h=0.56, boyut=17, fontlar={0: KOD_FONT, 1: KOD_FONT})
    yazi(s, 11.6, 6.6, 6.7, 3.6, [
        {"text": "Süre (ön işleme + aggregation), veri miktarıyla yaklaşık doğrusal artmaktadır.", "madde": True},
        {"text": "Küçük veride Spark'ın sabit başlatma maliyeti baskındır.", "madde": True},
        {"text": "3,2M ve 6,4M satır, gerçek verinin kopyalanmasıyla oluşturulmuştur; yalnızca süre ölçümünde kullanılmıştır.", "madde": True}], 17)
    kaynak(s, "src/s5_olceklenebilirlik.py → size_experiment(), scaled()   |   grafik_veri_boyutu_sure()")
    notlar(s, "Veri yüzde 5'ten başlanarak dört katına kadar büyütülmüş ve her boyutta ön işleme, SQL aggregation ve model eğitimi "
              "süreleri ölçülmüştür. 1,6 milyondan büyük boyutlar, gerçek verinin kendisiyle birleştirilmesiyle elde edilmiştir; "
              "yeni veri üretilmemiştir. Süre, veri miktarıyla yaklaşık doğrusal artmaktadır; bu Spark'ın veriyi parçalara bölerek "
              "işlemesinin beklenen sonucudur.")

    s = sn.slayt()
    baslik(s, "Çekirdek Sayısının Etkisi")
    resim(s, "grafik_cekirdek_hizlanma.png", 1.1, 1.9, w=9.0, aciklama="Çekirdek sayısı ve hızlanma")
    en = cekirdek.iloc[-1]
    rakam(s, 10.8, 1.9, 3.6, f"{en.hizlanma:.1f}×".replace(".", ","), f"{int(en.cekirdek)} çekirdekte hızlanma", YESIL)
    rakam(s, 14.7, 1.9, 3.6, f"{cekirdek.iloc[0].toplam_sn:.0f} → {en.toplam_sn:.0f} sn", "1,6M tweet, toplam süre")
    yazi(s, 10.8, 4.3, 7.5, 5.9, [
        {"text": "İdeal hızlanmaya neden ulaşılamaz?", "kalin": True, "renk": TURUNCU, "boyut": 20},
        {"text": "Shuffle: GROUP BY sırasında veri çekirdekler arasında taşınır.", "madde": True},
        {"text": "Tek bilgisayarda çekirdekler aynı belleği ve diski paylaşır.", "madde": True},
        {"text": "İşlemcide (AMD Ryzen 5 7640HS) 6 fiziksel çekirdek vardır; 12 mantıksal çekirdeğin yarısı SMT ile sağlanır. Bu nedenle 6 çekirdekten sonra kazanç azalır.", "madde": True},
        {"text": "Gerçek bir kümede her makinenin kendi kaynakları olduğundan ölçeklenme daha iyidir.", "madde": True}], 18)
    kaynak(s, "src/s5_olceklenebilirlik.py → core_experiment()   |   grafik_cekirdek_hizlanma()")
    notlar(s, "Aynı iş 1, 2, 4, 8 ve 12 çekirdekle çalıştırılmıştır. Hızlanma, tek çekirdekteki sürenin n çekirdekteki süreye "
              "bölünmesiyle hesaplanır. Kesikli çizgi ideal durumu gösterir. 12 çekirdekte yaklaşık 4,8 kat hızlanma elde edilmiştir; "
              "aradaki fark shuffle maliyetinden ve kaynakların paylaşılmasından kaynaklanmaktadır.")

    # Sonuç
    s = sn.slayt()
    baslik(s, "Sonuç :")
    madde = [("Veri", "1,6 milyon gerçek tweet Spark ile okunmuş; ham sütunlar incelenmiş, bilgi taşımayan flag sütunu kaldırılmıştır."),
             ("Temizlik", f"Çelişkili ve boş satırlar çıkarılmış ({bin_ayrac(s2['cikti_satir'])} tweet kalmıştır); kelime çeşidi %{s2['sozluk_boyutu']['azalma_orani'] * 100:.0f} azalmıştır."),
             ("SQL", "Her analiz ayrı ve okunabilir bir Spark SQL sorgusudur; temel kalıp EXPLODE + GROUP BY'dır."),
             ("Model", f"Lojistik Regresyon %{lr['test_dogruluk'] * 100:.0f} doğruluk, elle etiketli tweetlerde %{lr['elle_etiketli_dogruluk'] * 100:.0f} başarı sağlamıştır."),
             ("Eğilim", "Model tahmini etiketlerle örtüşmektedir; etiketsiz yeni tweetlerde de eğilim izlenebilir."),
             ("Ölçek", "İşlem süresi veriyle doğrusal artmakta, çekirdek eklemek işi hızlandırmaktadır.")]
    for i, (b, a) in enumerate(madde):
        y = 2.0 + i * 1.3
        kutu(s, 1.1, y, 3.0, 1.05, ALTIN, b, 20, ZEMIN)
        kutu(s, 4.3, y, 14.0, 1.05, KART2, a, 19, "FFFFFF", METIN_FONT, False, PP_ALIGN.LEFT)
    yazi(s, 1.1, 9.9, 17.2, 0.8, [{"text": [("Araştırma sorusunun cevabı: ", {"kalin": True, "renk": TURUNCU}),
        ("dağıtık temizleme + SQL ile özetleme + metinden duygu tahmin eden model + zamana göre izleme.", {})]}], 19)
    notlar(s, "Sonuç olarak, milyonlarca metinden eğilim çıkarmak için önce metinler paralel olarak temizlenmeli, ardından SQL ile "
              "kelime, hashtag, zaman ve kullanıcı bazında özetlenmeli, duygu metinden tahmin eden bir modelle belirlenmeli ve sonuçlar "
              "zaman içinde izlenmelidir. Spark, bu işlemlerin tek bir platformda ve ölçeklenebilir biçimde yapılmasını sağlamıştır.")

    # Sorular
    sorular = [
        ("Ham veri setindeki flag sütunu neden kaldırılmıştır?", ["Eksik değer içerdiği için", "Tüm satırlarda aynı değeri (NO_QUERY) taşıdığı için",
          "Kişisel bilgi içerdiği için", "Spark bu sütunu okuyamadığı için", "Etiketle aynı bilgiyi taşıdığı için"], "B",
         "Her satırda aynı olan bir sütun satırları birbirinden ayırmaz, analize bilgi katmaz."),
        ("Spark projeye nasıl kurulmuştur?", ["Spark'ın sitesinden kaynak kodu indirilip derlenmiştir", "pip install pyspark ile; Spark jar dosyaları paketin içinde gelir",
          "Hadoop kurulumuyla birlikte gelmiştir", "Docker imajı kullanılmıştır", "Spark kurulmamış, pandas kullanılmıştır"], "B",
         "PyPI'daki pyspark paketi Spark motorunu içerir; ayrıca Java 17 gereklidir."),
        ("Bir tweetin kelime listesini satırlara açan Spark SQL fonksiyonu hangisidir?", ["SPLIT", "GROUP BY", "EXPLODE", "ARRAY_CONTAINS", "COLLECT_LIST"], "C",
         "EXPLODE bir diziyi her eleman ayrı satır olacak şekilde açar; ardından GROUP BY ile sayılır."),
        ("Temizlik sırasında 'not' ve 'never' kelimeleri neden silinmemiştir?", ["Çok kısa oldukları için", "Spark silmeye izin vermediği için",
          "Cümlenin duygusunu tersine çevirdikleri için", "Hashtag oldukları için", "Veri setinde geçmedikleri için"], "C",
         "'not happy' ile 'happy' zıt anlamlıdır; olumsuzluk silinirse model yanılır."),
        ("17 Haziran sonrasında pozitif oranının sıfır görünmesinin nedeni nedir?", ["İnsanların gerçekten mutsuz olması", "Modelin hatası",
          "Veri toplanırken o günlerde sadece :( içeren tweetlerin çekilmesi", "Spark'ın tarih hatası", "Temizlikte pozitiflerin silinmesi"], "C",
         "Etiketler emoji sorgusuyla toplanmıştır; o günler için yalnızca :( sorgusu yapılmıştır."),
        ("12 çekirdekte hızlanmanın ideal 12 kata ulaşmamasının temel nedeni nedir?", ["Shuffle ve ortak bellek/disk kullanımı",
          "Python'un yavaş olması", "Verinin az olması", "Lojistik regresyonun paralel çalışamaması", "SQL sorgularının hatalı olması"], "A",
         "GROUP BY sırasında veri çekirdekler arasında taşınır ve tek bilgisayarda kaynaklar paylaşılır."),
    ]
    onceki = None
    for i, (soru, secenek, cevap, aciklama) in enumerate(sorular, 1):
        s = sn.slayt()
        yazi(s, 3.7, 0.7, 12.6, 0.9, "SORULAR", 45, ALTIN, BASLIK_FONT, True, PP_ALIGN.CENTER)
        y = 1.9
        if onceki:
            yazi(s, 1.3, y, 17.3, 1.2, [{"text": f"{onceki[0]}. Soru: {onceki[1]}", "kalin": True, "renk": YESIL, "boyut": 22, "aralik": 2},
                                        {"text": onceki[2], "renk": YESIL, "boyut": 18}])
            y = 3.5
        yazi(s, 1.3, y, 17.3, 1.0, f"{i}. {soru}", 26, "FFFFFF", BASLIK_FONT, True)
        yazi(s, 1.6, y + 1.2, 16.5, 5.0, [{"text": f"{'ABCDE'[j]}) {sec}", "aralik": 12} for j, sec in enumerate(secenek)], 22)
        onceki = (i, cevap, aciklama)
    s = sn.slayt("kapanis")
    yazi(s, 3.7, 0.7, 12.6, 0.9, "SORULAR", 45, ALTIN, BASLIK_FONT, True, PP_ALIGN.CENTER)
    yazi(s, 1.3, 1.8, 17.3, 1.2, [{"text": f"{onceki[0]}. Soru: {onceki[1]}", "kalin": True, "renk": YESIL, "boyut": 22, "aralik": 2},
                                  {"text": onceki[2], "renk": YESIL, "boyut": 18}])
    yazi(s, 3.8, 4.2, 12.4, 2.3, "TEŞEKKÜRLER", 110, "FFFFFF", BASLIK_FONT, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

    sn.kaydet(CIKTI)
    print("kaydedildi:", CIKTI)


if __name__ == "__main__":
    if len(sys.argv) < 2 or not Path(sys.argv[1]).exists():
        sys.exit("Kullanım: python sunum\\sunum_olustur.py <şablon.pptx>\n"
                 "Şablon, grubun önceki sunumudur (repoda yer almaz). Hazır sunum: sunum/Proje7_Sosyal_Medya_Analizi.pptx")
    olustur(sys.argv[1])
