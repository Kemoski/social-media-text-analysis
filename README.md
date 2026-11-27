# Social Media Text Analysis — Büyük Ölçekli Sosyal Medya Metin Analizi

Apache Spark (PySpark 3.5) ile 1,6 milyon gerçek tweet üzerinde temizleme, Spark SQL ile aggregation, duygu sınıflandırma ve zaman eğilimi analizi.
*Large-scale sentiment and trend analysis of 1.6M tweets (Sentiment140) with PySpark, Spark SQL and Spark MLlib.*

**Problem:** Çok büyük miktardaki kullanıcı paylaşımından eğilim ve duygu çıkarımı.
**Araştırma sorusu:** Milyonlarca metinden toplumsal/e-ticari eğilim nasıl çıkarılır?

| | |
|---|---|
| Sunum | [`sunum/Proje7_Sosyal_Medya_Analizi.pptx`](sunum/Proje7_Sosyal_Medya_Analizi.pptx) |
| Sonuç özeti | [`reports/SONUCLAR.md`](reports/SONUCLAR.md) |
| Soru-cevap rehberi | [`SORU_CEVAP.md`](SORU_CEVAP.md) |
| Canlı SQL rehberi | [`DERSTE_SQL_CALISTIRMA.md`](DERSTE_SQL_CALISTIRMA.md) |

## Hızlı başlangıç (Windows)

1. **Java 17** kurun (Spark, Java üzerinde çalışır) ve yeni bir terminal açın:
   ```powershell
   winget install EclipseAdoptium.Temurin.17.JDK
   ```
2. Repoyu indirin ve **`KURULUM.bat`** dosyasına çift tıklayın. Bu dosya şunları yapar:
   - Python 3.11 sanal ortamını `C:\dev\venvs\sma311` klasörüne kurar.
   - Paketleri kurar.
   - Veri setini indirir.
3. **`CALISTIR.bat`** ile tüm analizi çalıştırın (~10 dk; ölçek deneyi dahil olsun isterseniz `CALISTIR.bat tam`, ~35 dk).
4. **`SQL_KONSOL.bat`** ile Spark SQL konsolunu açıp sorgu yazın. Ayrıntılar [`DERSTE_SQL_CALISTIRMA.md`](DERSTE_SQL_CALISTIRMA.md) dosyasında.

Gereksinimler: Windows 10/11, Java 17, Python 3.11 (`uv` veya `py` launcher), ~6 GB boş RAM, ~2 GB disk.

> **Windows notları**
> - Sanal ortam bilerek proje klasörünün dışına, ASCII karakterli bir yola kurulur. Spark'ın `.cmd` betikleri "Masaüstü" gibi Türkçe karakterli yollarda çalışmaz.
> - Python 3.12 ile PySpark 3.5.3'ün Python işçileri çökmektedir; bu yüzden Python 3.11 kullanılır.
> - Farklı bir yol için kurulum öncesi `set SMA_VENV=D:\venvs\sma` tanımlayın.
> - Spark'ın parquet yazıcısı Windows'ta `winutils.exe` ister. Bunun yerine `common.write_parquet` veriyi pyarrow ile yazar; Linux'ta doğrudan `df.write.parquet` kullanılır.

Linux/macOS'ta (yalnızca Windows'ta denendi): `python3.11 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python src/veri_indir.py && .venv/bin/python src/run_all.py --olcek-atla`

## Veri seti — Sentiment140

| Özellik | Değer |
|---|---|
| Kaynak | Go, Bhayani & Huang (2009), Stanford — <http://help.sentiment140.com> |
| İndirme | `src/veri_indir.py` → `https://cs.stanford.edu/people/alecmgo/trainingandtestdata.zip` (81 MB zip, 239 MB CSV) |
| Boyut | 1.600.000 gerçek İngilizce tweet + 498 elle etiketlenmiş test tweeti |
| Ham sütunlar | `target` (0 = negatif, 4 = pozitif), `ids`, `date`, `flag` (hep `NO_QUERY` → kaldırıldı), `user`, `text` |
| Zaman aralığı | 7 Nisan – 25 Haziran 2009 |
| Etiketleme | Emojiden otomatik (distant supervision); emojiler metinden silinmiştir |

Veri boyutu nedeniyle repoda yer almaz; `KURULUM.bat` otomatik indirir. Analizde sentetik veri yoktur. Ölçek testindeki 3,2M/6,4M satır, gerçek verinin kopyalarıdır ve yalnızca süre ölçümünde kullanılır.

## Görev dağılımı ve dosyalar

| Öğrenci | Görev | Kod | Çıktılar |
|---|---|---|---|
| 1 | Veri setini hazırlama, hacim ve dil özellikleri | `src/s1_veri_hazirlama.py` | `data/interim/tweets.parquet`, `reports/s1_veri_profili.json` |
| 2 | Temizleme, tokenization, ön işleme | `src/textproc.py`, `src/s2_on_isleme.py`, `src/s2_adim_adim_ornek.py`, `src/s2_stopword_kontrol.py` | `data/interim/tweets_clean.parquet`, `reports/s2_*.json` |
| 3 | Spark SQL ile kelime / hashtag / zaman / kullanıcı aggregation | `sorgular/*.sql`, `src/s3_aggregation.py`, `src/sql_calistir.py` | `reports/tables/<sorgu_adı>.csv` |
| 4 | Duygu sınıflandırma (Lojistik Regresyon, Naive Bayes) | `src/s4_model.py` | `reports/s4_model.json`, `data/interim/tahminler.parquet` |
| 5 | Zaman eğilimi grafikleri, veri büyüklüğü / süre ölçümü | `src/s5_gorsellestirme.py`, `src/s5_olceklenebilirlik.py` | `reports/figures/grafik_*.png`, `reports/tables/s5_olcek_*.csv` |

Kural: **SQL dosyası adı = sonuç CSV adı = grafik adı** (ör. `sorgular/07_en_sik_hashtagler.sql` → `reports/tables/07_en_sik_hashtagler.csv` → `grafik_en_sik_hashtagler()`).

## Akış

```
ham CSV (239 MB) ──► S1: şema, tip dönüşümü, profil ──► tweets.parquet          (SQL: tweets_ham)
  ──► S2: çelişkili/boş satırları çıkar, temizle, kelimelere böl ──► tweets_clean.parquet (SQL: tweets)
        ├─► S3: sorgular/*.sql (EXPLODE + GROUP BY) ──► reports/tables/*.csv
        ├─► S4: Spark ML Pipeline (HashingTF → IDF → LR / NB) ──► tahminler.parquet (SQL: tahminler)
        └─► S5: grafikler + %5…4× veri ve 1…12 çekirdek süre ölçümü
```

## Öne çıkan sonuçlar

- 1.600.000 → 1.588.691 temiz tweet (3.370 çelişkili etiketli + 7.939 boş kalan satır çıkarıldı); kelime çeşidi %78 azaldı.
- Lojistik Regresyon: %78,3 doğruluk (%20 test), elle etiketlenmiş tweetlerde %82,2.
- Model tahmini günlük eğilimde etiketlerle örtüşüyor; 17 Haziran sonrası veri toplama yanlılığı tespit edildi.
- 12 çekirdekte 4,75× hızlanma; süre veri miktarıyla yaklaşık doğrusal artıyor.

## Diğer

- Testler: `C:\dev\venvs\sma311\Scripts\python.exe -m pytest tests`
- Sunumu yeniden üretmek: `python sunum\sunum_olustur.py <şablon.pptx>`. Şablon grubun önceki sunumudur ve repoda yer almaz; hazır sunum `sunum/` klasöründedir.
- Veri seti lisansı: Sentiment140, araştırma ve eğitim amaçlı serbestçe kullanılabilir; veri bu repoda yeniden dağıtılmaz.
