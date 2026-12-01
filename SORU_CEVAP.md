# Hoca Soruları İçin Hazırlık Rehberi

Bu dosya, sunumda gelebilecek sorulara **hangi dosyayı açıp ne göstereceğinizi** anlatır.
Kural basit: **dosya adı = CSV adı = grafik adı**.

```
sorgular/07_en_sik_hashtagler.sql   →   reports/tables/07_en_sik_hashtagler.csv   →   grafik_en_sik_hashtagler()  →  reports/figures/grafik_en_sik_hashtagler.png
   (SQL sorgusu)                            (sorgunun sonucu)                           (s5_gorsellestirme.py)            (sunumdaki resim)
```

**Derste canlı SQL çalıştırmanın adım adım anlatımı:** [DERSTE_SQL_CALISTIRMA.md](DERSTE_SQL_CALISTIRMA.md). En kolayı `SQL_KONSOL.bat`'a çift tıklamaktır.

Sınıfta canlı çalıştırmak için (proje klasöründe PowerShell):

```powershell
C:\dev\venvs\sma311\Scripts\python.exe src\sql_calistir.py
```
Parametresiz çalışınca tüm sorgu adlarını listeler. Bir sorguyu çalıştırmak için adını yazın:
```powershell
C:\dev\venvs\sma311\Scripts\python.exe src\sql_calistir.py 07_en_sik_hashtagler
```
Önce sorgunun SQL metnini, sonra sonucunu ekrana basar. Kendi SQL'inizi de yazabilirsiniz:
```powershell
C:\dev\venvs\sma311\Scripts\python.exe src\sql_calistir.py "SELECT COUNT(*) FROM tweets WHERE label = 1"
```

---

## 0. Ham veri seti: sütunlar, kaldırılanlar, veri gerçek mi?

### Ham sütunlar (CSV'de başlık satırı yok; adlar veri setinin belgelerinden)

| Belgedeki ad | Koddaki ad | Anlamı | Örnek | Ne yapıldı? | Neden? |
|---|---|---|---|---|---|
| target | target | Duygu etiketi: 0 = negatif, 4 = pozitif | `0` | `label` sütununa çevrildi (0/1) | 0/1 olunca `AVG(label)` doğrudan pozitif oranını verir |
| ids | id | Tweet'in Twitter kimlik numarası | `1467810369` | Tutuldu | Tekrarları bulmak ve tabloları birleştirmek için gerekli |
| date | date_str | Tarih-saat, metin olarak | `Mon Apr 06 22:19:45 PDT 2009` | `created_at` zaman damgasına çevrildi (UTC) | Metin hâlindeki tarih sıralanamaz, güne/saate göre gruplanamaz |
| flag | query | Tweet'i bulmak için kullanılan arama sorgusu | `NO_QUERY` | **Kaldırıldı** | 1.600.000 satırın hepsinde aynı değer → hiçbir bilgi taşımıyor |
| user | user | Kullanıcı adı | `_TheSpecialOne_` | Tutuldu | Kullanıcı bazlı analiz için |
| text | text | Tweet metni | `@switchfoot http://… Awww, that's a bummer…` | Tutuldu + temizlendi | Analizin ana girdisi |

`flag` sütununun tek değerli olduğunu gösteren SQL:
```sql
SELECT query, COUNT(*) FROM csv_ham GROUP BY query;   -- tek satır: NO_QUERY | 1600000
```

### Soru: "Her sütunun min / max / ortalaması neydi, boş değer var mıydı, neleri sildiniz?"

Kaynak: `src/s1_sutun_profili.py` → `reports/tables/s1_sutun_profili.csv`. Konsolda tek komut: `16_ham_sutun_profili`.
Tablo `csv_ham`, indirilen dosyanın **hiç dokunulmamış** hâlidir. Dosya Latin-1 kodlamalıdır ve başlık satırı yoktur.

| Sütun | Anlamı | Boş / eksik | Farklı değer | Min | Max | Ortalama | Not |
|---|---|---|---|---|---|---|---|
| target | Duygu etiketi | 0 | 2 | 0 | 4 | 2,0 | 800.000 tane 0 (negatif), 800.000 tane 4 (pozitif) → `label` 0/1, ort. 0,50 |
| ids | Tweet kimlik no | 0 | 1.598.315 | 1467810369 | 2329205794 | — | 1.685 id iki kez geçiyor (etiketleri çelişkili) |
| date | Tarih-saat (metin, PDT) | 0 | 774.363 | 2009-04-07 05:19 UTC | 2009-06-25 17:28 UTC | — | Tümü tarihe çevrilebildi; 80 günlük aralıkta yalnızca 41 günde veri var |
| flag | Arama sorgusu | 0 | **1** | — | — | — | Hepsi `NO_QUERY` → **kaldırıldı** |
| user | Kullanıcı adı | 0 | 659.775 | 1 tweet | 549 tweet | 2,43 tweet | Kullanıcı başına; medyan 1, en aktif `lost_dog` |
| text | Tweet metni | 0 | 1.581.466 | 6 karakter | 374 karakter | 74,1 karakter | Medyan 69; kelime: min 1, max 64, ort. 13,2; 18.534 metin tekrarı |

**Boş değer var mıydı?** Hayır. Altı sütunun hiçbirinde NULL, boş metin (`''`) ya da yalnızca boşluktan oluşan değer yok. Bu yüzden eksik değer doldurma (imputation) gerekmedi. Tarih sütununda da tarihe çevrilemeyen satır yok.
- `text` için min 6 karakter, `" just "` gibi boşluklu kısa tweetlerdir.
- Max 374 karakter, Latin-1 olarak kaydedilmiş Tayca karakterli bir tweettir (2009'da Twitter sınırı 140 karakterdi; fark kodlamadan kaynaklanır).

**Temizlikte ne yapıldı? (sırasıyla)**

| # | İşlem | Etkilenen | Neden? | Kod |
|---|---|---|---|---|
| 1 | Boş değer kontrolü | 0 satır | Eksik değer olmadığı doğrulandı | `s1_sutun_profili.py`, `16_ham_sutun_profili.sql` |
| 2 | `flag` sütunu silindi | 1 sütun | Tek değerli (NO_QUERY), bilgi taşımıyor | `s1_veri_hazirlama.py → standardize()` |
| 3 | `target` → `label` (0/4 → 0/1) | tüm satırlar | `AVG(label)` doğrudan pozitif oranını versin | `standardize()` |
| 4 | `date` → `created_at` (metin → UTC zaman damgası) | tüm satırlar | Metin tarih sıralanamaz ve gruplanamaz | `standardize()` |
| 5 | Çelişkili etiketli tweetler silindi | **3.370 satır** (1.685 id × 2) | Aynı tweet hem pozitif hem negatif etiketli; doğru etiket bilinemez | `s2_on_isleme.py → celiskili_idler()` |
| 6 | Metin temizlendi | tüm satırlar | HTML kodu, büyük harf, link, @kişi, #, uzatılmış harf, noktalama | `textproc.py → clean_text()` |
| 7 | Kelimelere bölündü, stopword silindi | tüm satırlar | Olumsuzluklar korunarak dolgu kelimeleri çıkarıldı | `textproc.py → build_token_stages()` |
| 8 | Temizlik sonrası boş kalanlar silindi | **7.939 satır** | Yalnızca @kişi / link / dolgu kelimesinden oluşuyordu | `s2_on_isleme.py` |
| | **Toplam** | **1.600.000 → 1.588.691** (−11.309, %0,7) | | |

**Bilerek silinmeyenler (sorulursa):**
- **18.534 tekrar eden metin:** Çoğu farklı kişilerin yazdığı aynı kısa cümleler: "good morning" 114 farklı kullanıcı, "headache" 114 kullanıcı. Bunlar gerçek ve bağımsız paylaşımlar, silinmedi. Yalnızca etiketi çelişen tekrarlar (5. adım) silindi.
- **Bot hesapları:** Örneğin `lost_dog` (549 tweet, hepsi "I am lost. Please help me find a good home."), `tweetpet` ("Clean Me!"), `wowlew` (210 kez "isPlayer Has Died! Sorry"). Bunlar silinmedi. Toplam etkileri küçüktür (yaklaşık 1.400 satır, verinin %0,1'i), ama dürüst bir sınırlılık ve geliştirilebilecek bir noktadır.
- **İngilizce olmayan tweetler** (5.000 örnekte yaklaşık %6): Çoğu kısa argo tweetlerin yanlış dil tespitidir, silinmedi.

Konsolda kontrol:
```
16_ham_sutun_profili
```
```sql
SELECT user, COUNT(*) AS tweet, ROUND(AVG(label), 2) AS pozitif, FIRST(text) AS ornek FROM tweets_ham GROUP BY user ORDER BY tweet DESC LIMIT 5;
```

### Temizlikten sonra eklenen sütunlar
`clean_text` (temiz metin), `tokens` (kelime listesi), `hashtags`, `mentions` (metin temizlenmeden önce ayrı sütuna alındı), `n_urls, n_mentions, n_hashtags, n_exclaim, n_tokens` (sayımlar). Ham tablo 6 sütun → temiz tablo 14 sütun.

### Hangi satırlar çıkarıldı?

| Adım | Satır | Neden? |
|---|---|---|
| Ham veri | 1.600.000 | |
| Çelişkili etiketli | −3.370 | 1.685 tweet iki kez var: metin aynı, bir kopya pozitif, bir kopya negatif. Tweet hem :) hem :( içerdiği için iki sorguya da girmiş. Doğru etiket bilinemediği için **iki kopya da** silindi. |
| Temizlik sonrası boş | −7.939 | Sadece `@kullanıcı`, link veya "where are you" gibi stopword'lerden oluşan tweetler; geriye kelime kalmıyor. |
| **Temiz veri** | **1.588.691** | |

Çelişkili tweetleri bulan SQL (kodda `s2_on_isleme.py → celiskili_idler()`):
```sql
SELECT id FROM tweets_ham GROUP BY id HAVING COUNT(DISTINCT label) = 2;   -- 1.685 id
```

### Veri gerçek mi, sentetik veri var mı?
- **Tüm 1,6 milyon tweet gerçektir.** 2009'da Twitter arama API'si ile toplanmış gerçek paylaşımlar (Go, Bhayani & Huang, 2009, Stanford). Analizde sentetik (yapay üretilmiş) satır yoktur.
- **Etiketler insan eliyle verilmemiştir:** :) içeren tweet pozitif, :( içeren negatif kabul edilmiştir (distant supervision). Ardından emojiler metinden silinmiştir (dosya adındaki `noemoticon`), yoksa model cevabı emojiden okurdu.
- **Ölçek testi:** 3,2M ve 6,4M satırlık veriler, gerçek verinin kendisiyle birleştirilmesiyle (kopyalanarak) elde edildi. Yeni tweet üretilmedi; bu kopyalar sadece süre ölçümünde kullanıldı, analiz sonuçlarına girmedi (`s5_olceklenebilirlik.py → scaled()`).
- Elle etiketlenmiş 498 tweetlik test dosyası da gerçektir; nötr 139 tweet çıkarılınca 359 kalır.

### Temizlik nasıl yapıldı? (ör. "Happy", "HAPPY!!" neden aynı kelime oldu?)
Gerçek bir tweetin her adımdaki hâli `src/s2_adim_adim_ornek.py` ile üretildi (`reports/s2_adim_adim_ornek.json`):

| Yazılan | Sonuç | Hangi adım birleştirdi? |
|---|---|---|
| `Happy`, `HAPPY :)` | `happy` | küçük harfe çevirme (`F.lower`) + işaret silme |
| `happy!!` | `happy` | noktalama silme (`[^a-z' ]` → boşluk) |
| `#happy` | `happy` | `#` işareti silinir, kelime kalır |
| `happyyyy`, `happyyyyyyy` | `happyy` | 3+ tekrar eden harf 2'ye indirilir (`(\w)\1{2,}` → `$1$1`) |

Sonuç: farklı kelime sayısı 1.194.206 → 257.233 (%78 azalma).

### "Silinen kelimelerin anlamsız olduğuna neye göre karar verdiniz?"
"Anlamsız" yerine doğru terim **dolgu kelimesi (stopword)**: cümleyi dilbilgisi olarak kuran ama konu taşımayan kelimeler (i, the, of, and, is…).

- **Liste veriden türetilmedi.** Spark'ın içinde gelen İngilizce liste kullanıldı: `StopWordsRemover.loadDefaultStopWords("english")`, 181 kelime. Spark'ın açıklamasına göre kaynağı PostgreSQL'in **Snowball** listesidir, **NLTK** ile genişletilmiştir.
- **İki değişiklik yapıldı** (`textproc.py → NEGATIONS, build_token_stages()`): 14 olumsuzluk (not, no, nor, don't, can't, isn't…) listeden çıkarıldı; 6 kelime (amp, quot, lt, gt, im, u) eklendi. Kullanılan liste: 177 kelime.
- **Karar veriyle sınandı** (`src/s2_stopword_kontrol.py`): her kelimeyi içeren tweetlerin pozitif oranı (veri geneli 0,50):

| Kelime | Tweet % | Pozitif oranı | Yorum |
|---|---|---|---|
| the / a / and / of | 27 / 21 / 17 / 11 | 0,51 / 0,52 / 0,49 / 0,49 | nötr → silmek bilgi kaybettirmez |
| i / my | 36 / 18 | 0,40 / 0,40 | hafif negatif |
| you | 14 | 0,65 | pozitif eğilimli |
| not / no | 6,6 / 4,6 | 0,31 / 0,29 | güçlü negatif → **korundu** |

- **Dürüst sınırlılık:** "i", "my", "you" tam nötr değil (insanlar kendinden bahsederken daha çok şikâyet ediyor, karşısındakine yazarken daha olumlu). Hazır liste genel amaçlı olduğu için bunları da siliyor; duygu analizi için küçük bir bilgi kaybı, geliştirilebilecek bir nokta.

SQL ile kontrol (konsolda):
```sql
SELECT kelime, COUNT(*) AS tweet, ROUND(AVG(label), 2) AS pozitif_orani
FROM (SELECT label, EXPLODE(ARRAY_DISTINCT(SPLIT(clean_text, ' '))) AS kelime FROM tweets)
WHERE kelime IN ('the', 'and', 'i', 'you', 'not', 'no')
GROUP BY kelime ORDER BY tweet DESC;
```

---

## 1. Spark'ı nasıl kurdunuz, nereden indirdiniz?

| Soru | Cevap |
|---|---|
| Spark'ı nereden indirdiniz? | Ayrı indirmedik. `pip install pyspark==3.5.3` komutu **PyPI**'dan (Python paket deposu) PySpark paketini indirir. Bu paketin içinde Spark 3.5.3'ün tüm jar dosyaları (~317 MB) gelir. Spark'ın sitesindeki tar dosyasıyla aynı motor. |
| Başka ne gerekti? | **Java 17** (Eclipse Temurin JDK). Spark Scala ile yazılmıştır ve JVM'de çalışır. `JAVA_HOME` ortam değişkeni JDK klasörünü gösteriyor. |
| Python sürümü? | **Python 3.11**. 3.12.16 ile Spark'ın Python worker'ı "crashed" hatası verdi, 3.11'e geçince düzeldi. |
| Nerede kurulu? | `C:\dev\venvs\sma311` sanal ortamı. Spark'ın Windows betikleri Türkçe karakterli yolda ("Masaüstü") çalışmadığı için ortamı `C:\dev` altına kurduk. |
| Hangi modda çalışıyor? | `local[*]`: Driver ve Executor aynı bilgisayarda, aynı JVM içinde. `*` = tüm çekirdekler (bizde 12 mantıksal çekirdek). Kod: `src/common.py → get_spark()`. |
| Kümeye nasıl taşınır? | Sadece `.master("local[*]")` yerine küme adresi yazılır (ör. `spark://master:7077` veya YARN). Kodun geri kalanı aynı kalır. |
| Parquet'i neden pandas ile yazdınız? | Windows'ta Spark'ın dosya yazıcısı `winutils.exe` ister. Onu indirmek yerine veriyi Arrow ile pandas'a alıp pyarrow ile yazdık (`common.write_parquet`). Linux'ta doğrudan `df.write.parquet()` kullanılır; kodda bu ayrım var. |
| Spark arayüzü (Web UI)? | Bir betik çalışırken tarayıcıda `http://localhost:4040` açılırsa Job/Stage/Task'lar görülür. |
| Ayarlar neler? | `spark.driver.memory=6g` (bellek), `spark.sql.shuffle.partitions=24` (GROUP BY sonrası parça sayısı = 2 × çekirdek), `spark.sql.session.timeZone=UTC`. |

---

## 2. "Bu sayıyı nasıl buldunuz? SQL'de yazın" — slayt → sorgu eşleşmesi

| Slayt | Sayı | Sorgu dosyası | SQL'in özü |
|---|---|---|---|
| Veri Seti | 1.600.000 tweet | `01_veri_hacmi.sql` | `SELECT COUNT(*) FROM tweets_ham` |
| Veri Seti | 659.775 kullanıcı | `01_veri_hacmi.sql` | `COUNT(DISTINCT user)` |
| Veri Seti | 7 Nisan – 25 Haziran | `01_veri_hacmi.sql` | `MIN(created_at), MAX(created_at)` |
| Veri Seti | 800.000 / 800.000 | `01_veri_hacmi.sql` | `SUM(CASE WHEN label = 1 THEN 1 ELSE 0 END)` |
| Dil Özellikleri | 74 karakter | `02_metin_ozellikleri.sql` | `AVG(LENGTH(text))` |
| Dil Özellikleri | %46 mention | `02_metin_ozellikleri.sql` | `100 * AVG(CASE WHEN text RLIKE '@[A-Za-z0-9_]' THEN 1 ELSE 0 END)` |
| Dil Özellikleri | %94 İngilizce | (SQL değil) `s1_veri_hazirlama.py → detect_language_sample()` | 5.000 örnek tweet `langdetect` ile |
| Ön İşleme | 1.588.691 tweet | `reports/s2_on_isleme.json` | `SELECT COUNT(*) FROM tweets` |
| Ön İşleme | 257.233 kelime | `reports/s2_on_isleme.json` | `SELECT COUNT(DISTINCT kelime) FROM (SELECT EXPLODE(tokens) AS kelime FROM tweets)` |
| Model | %78,3 doğruluk | `20_model_dogrulugu.sql` | `AVG(CASE WHEN label = prediction THEN 1 ELSE 0 END) FROM tahminler` |
| Model | karışıklık matrisi | `20_model_dogrulugu.sql` | `SUM(CASE WHEN label = 1 AND prediction = 1 ...)` |
| Ölçek | 132 → 28 sn | `reports/tables/s5_olcek_cekirdek.csv` | `s5_olceklenebilirlik.py → core_experiment()` |

**Tablolar:** `tweets_ham` = ham veri (Öğrenci 1), `tweets` = temiz veri (Öğrenci 2), `tahminler` = model tahminleri (Öğrenci 4).
**Sütunlar (tweets):** `id, created_at, user, label (1 pozitif / 0 negatif), text, clean_text, tokens (kelime dizisi), hashtags (dizi), mentions (dizi), n_tokens ...`

---

## 3. "Bu grafiğin kodunu gösterin"

Hepsi `src/s5_gorsellestirme.py` içinde. Her fonksiyon önce `tablo("...")` ile CSV'yi okur, sonra matplotlib ile çizer.

| Sunumdaki grafik | Fonksiyon | Okuduğu CSV ← SQL |
|---|---|---|
| En sık 25 kelime | `grafik_en_sik_kelimeler()` | `04_en_sik_kelimeler` |
| En pozitif / negatif kelimeler | `grafik_pozitif_negatif_kelimeler()` | `05_…`, `06_…` |
| En popüler 15 hashtag | `grafik_en_sik_hashtagler()` | `07_en_sik_hashtagler` |
| Saate / güne göre | `grafik_saat_ve_gun()` | `09_saatlik`, `10_haftanin_gunu` |
| Kullanıcı grupları | `grafik_kullanici_gruplari()` | `14_kullanici_gruplari` |
| Model doğruluğu | `grafik_model_karsilastirma()` | `reports/s4_model.json` |
| Günlük hacim ve pozitif oranı | `grafik_gunluk_trend()` | `08_gunluk_trend` |
| Etiket vs model | `grafik_etiket_vs_model()` | `21_gunluk_tahmin_trendi` |
| Hashtaglerin günlük seyri | `grafik_hashtag_gunluk()` | `11_hashtag_gunluk` |
| Veri büyüklüğü – süre | `grafik_veri_boyutu_sure()` | `s5_olcek_boyut` |
| Çekirdek – hızlanma | `grafik_cekirdek_hizlanma()` | `s5_olcek_cekirdek` |

### Grafik okuma soruları

| Soru | Cevap |
|---|---|
| (En sık kelimeler) Yeşil ve kırmızı ne? | Aynı kelimenin pozitif tweetlerde (yeşil) ve negatif tweetlerde (kırmızı) kaç kez geçtiği. Çubuğun tamamı toplam frekans. SQL'de `SUM(label)` = pozitif, `COUNT(*) - SUM(label)` = negatif. |
| (Pozitif kelimeler) 0,94 ne demek? | O kelimeyi içeren tweetlerin %94'ü pozitif etiketli. `AVG(label)`. En az 500 kez geçen kelimeler (`HAVING COUNT(*) >= 500`), yoksa 1 kez geçen kelimeler %100 çıkardı. |
| (Hashtag) Renkler? | Pozitif oranı ≥ 0,5 ise yeşil, değilse kırmızı. Kod: `renk = [YESIL if o >= 0.5 else KIRMIZI ...]`. |
| (Günlük trend) İki eksen neden? | Sol eksen tweet sayısı (sütun), sağ eksen 0–1 arası oran (çizgi). `ax.twinx()` ile ikinci eksen. Kesikli çizgi 0,5. |
| (Günlük trend) Neden bazı günler boş? | Veri seti her gün toplanmamış; o günlerde tweet yok. SQL ile kontrol: `08_gunluk_trend.sql` sonucu 80 günlük aralıkta sadece 41 gün içerir. |
| (Günlük trend) 17 Haziran sonrası neden 0? | O günlerde sadece :( ile toplanan tweetler var, yani pozitif etiket yok. Kontrol: `SELECT TO_DATE(created_at), AVG(label) FROM tweets WHERE created_at >= '2009-06-17' GROUP BY 1`. |
| (Etiket vs model) Sarı çizgi ne? | Modelin %20 test tweetleri için tahmin ettiği pozitif oranı. Eğitimde görmediği veride etiketle neredeyse aynı → model etiketsiz yeni veride de eğilimi izleyebilir. |
| (Saat) Saat neden UTC? | Spark oturum saat dilimi UTC (`spark.sql.session.timeZone`). Ham veride saat PDT (ABD Batı) idi; 7 saat eklenmiş halidir. |
| (Hızlanma) Kesikli çizgi? | İdeal hızlanma: n çekirdek → n kat. Ölçülen 12 çekirdekte 4,75 kat. Sebep: shuffle, ortak bellek/disk; ayrıca 12 mantıksal çekirdeğin bir kısmı hyper-threading. |
| (Veri boyutu) 4 kat veride model neden yok? | Süreyi kısa tutmak için model eğitimi 3,2M satıra kadar ölçüldü (`model_max=2`). Ön işleme ve aggregation tüm boyutlarda ölçüldü. |
| (Veri boyutu) 4 kat veriyi nasıl ürettiniz? | Veriyi kendisiyle `unionByName` ile birleştirdik, id'leri kaydırdık (`scaled()` fonksiyonu). |

---

## 4. "Bu çubuk nedir, içinde hangi tweetler var? SQL'de bulun"

Grafikteki her çubuk bir `GROUP BY` grubudur. İçini görmek için aynı tabloyu `WHERE` ile o gruba filtreleyin.

```powershell
C:\dev\venvs\sma311\Scripts\python.exe src\sql_calistir.py 90_hashtag_detay hashtag=fb
```
```powershell
C:\dev\venvs\sma311\Scripts\python.exe src\sql_calistir.py 91_hashtag_ile_gecen_kelimeler hashtag=squarespace
```
```powershell
C:\dev\venvs\sma311\Scripts\python.exe src\sql_calistir.py 92_kelime_detay kelime=farrah
```
```powershell
C:\dev\venvs\sma311\Scripts\python.exe src\sql_calistir.py 93_kullanici_detay kullanici=lost_dog
```

Elle yazmak isterseniz:
```sql
-- #fb hashtagini içeren tweetler
SELECT user, text FROM tweets WHERE ARRAY_CONTAINS(hashtags, 'fb') LIMIT 20;

-- "not" kelimesi geçen tweetlerin pozitif oranı
SELECT AVG(label) FROM tweets WHERE ARRAY_CONTAINS(tokens, 'not');

-- 15 Haziran'da atılan tweet sayısı
SELECT COUNT(*) FROM tweets WHERE TO_DATE(created_at) = '2009-06-15';
```

### Hashtaglerin anlamları (sorgu 91 ile doğrulandı)

| Hashtag | Kullanım | Pozitif | Anlamı | Birlikte en sık geçen kelimeler |
|---|---|---|---|---|
| #followfriday | 2.636 | %95 | Cuma günü "şu kişileri takip edin" önerisi geleneği | thanks, love, follow, great |
| #fb | 1.780 | %41 | Tweet'in Facebook durumuna da gönderilmesi için işaret | day, today, work, time |
| #ff | 985 | %89 | followfriday kısaltması | thanks, follow, followfriday |
| #squarespace | 939 | %30 | Squarespace şirketinin iPhone hediye kampanyası | iphone, win, today |
| #iranelection | 516 | %15 | Haziran 2009 İran seçimi protestoları | iran, people, tehran, green, sad |
| #seb | 499 | %86 | Aslında `#seb-day`: YouTuber Seb Lefebvre'in doğum günü. Kodumuz `#(\w+)` ile tireden önceki kısmı alıyor. | happy, day, love |
| #musicmonday | 420 | %91 | Pazartesi müzik önerisi | song, listening, music |
| #fail | 363 | %10 | Başarısızlık / sinir tepkisi | not, work, iphone |

### En çok mention edilen hesaplar (`15_en_cok_anilan_hesaplar.sql`)
mileycyrus (4.519), tommcfly (3.861), ddlovato (3.457), jonasbrothers (2.369), davidarchie (1.378) — 2009'un ünlü şarkıcıları.

### Günün yükselen kelimeleri (`12_gunun_yukselen_kelimesi.sql`)
`lift` = kelimenin o günkü payı ÷ tüm verideki payı. Örnek: 25 Haziran **fawcett** (Farrah Fawcett'in ölümü), 23 Haziran **mcmahon** (Ed McMahon'un ölümü), 4 Haziran **carradine** (David Carradine'in ölümü), 14 Mayıs **whyitweet**.

---

## 5. Kavram soruları — kodda nerede?

| Soru | Cevap ve kodda yeri |
|---|---|
| EXPLODE ne yapar? | Bir diziyi (array) her eleman ayrı satır olacak şekilde açar. 1 tweet × 5 kelime → 5 satır. `04_en_sik_kelimeler.sql`. |
| GROUP BY neden pahalı? | Aynı anahtarlı satırlar aynı makinede toplanmalı → **shuffle** (wide transformation). `spark.sql.shuffle.partitions=24`. |
| Lazy evaluation kodda nerede? | `preprocess(df)` sadece plan kurar; `.count()` veya `.toPandas()` (action) çağrılınca çalışır. Bkz. `s2_on_isleme.py`: `out = preprocess(df).cache()` sonra `out.count()`. |
| cache() neden kullandınız? | Aynı DataFrame'i birden çok action'da kullanıyoruz; her seferinde CSV'yi yeniden okuyup temizlememek için bellekte tutuyoruz. |
| Neden parquet? | Sütun bazlı, sıkıştırılmış (239 MB CSV → 122 MB) ve şemalı. Spark sadece gereken sütunları okur. |
| Temizlikte Python döngüsü var mı? | Yok. Hepsi `F.regexp_replace`, `F.lower` gibi Spark fonksiyonları → JVM'de paralel. `src/textproc.py → clean_text()`. |
| Tokenization nasıl? | Spark ML `RegexTokenizer` (boşluktan böler, 2 harften kısa kelimeleri atar) + `StopWordsRemover` (Spark'ın hazır 181 kelimelik listesi; not, no, don't, can't gibi 14 olumsuzluk listeden çıkarılıp korunur). `textproc.py → build_token_stages()`. |
| HashingTF nedir? | Her kelimeyi hash fonksiyonuyla 0–262.143 arası bir sütun numarasına çevirir ve sayar. Sözlük tutmaya gerek kalmaz. |
| IDF nedir? | Çok tweette geçen kelimenin (day, get) ağırlığını düşürür, nadir ve ayırt edici kelimeninkini artırır. |
| Neden Lojistik Regresyon? | Metin sınıflandırmada hızlı ve güçlü temel model; katsayıları yorumlanabilir (`reports/tables/s4_belirleyici_kelimeler.csv`). |
| Eğitim/test nasıl ayrıldı? | `veri.randomSplit([0.8, 0.2], seed=42)` → 1.270.217 eğitim, 318.474 test. seed sabit → her çalıştırmada aynı bölme. |
| Doğruluk nasıl hesaplandı? | Doğru tahmin ÷ toplam. SQL: `AVG(CASE WHEN label = prediction THEN 1 ELSE 0 END)` (`20_model_dogrulugu.sql`). Spark'ta `MulticlassClassificationEvaluator(metricName="accuracy")`. |
| 359 tweet nedir? | Stanford'un elle etiketlediği test dosyası (`testdata.manual.2009.06.14.csv`), 498 tweet; nötr olan 139'u çıkarınca 359. |
| Tekrar eden id'ler? | 1.685 id iki kez geçiyor ve iki kopyanın etiketi çelişkili (biri pozitif, biri negatif). İki kopya da silindi: `s2_on_isleme.py → celiskili_idler()` + `left_anti` join. |
| Etiket 0/4 neden 0/1 oldu? | `standardize()`: `(target == 4).cast("int")`. Böylece `AVG(label)` doğrudan pozitif oranını verir. |
| Tarih nasıl çözüldü? | `"Mon Apr 06 22:19:45 PDT 2009"` → `to_timestamp(..., "EEE MMM dd HH:mm:ss zzz yyyy")`; bu biçim için `spark.sql.legacy.timeParserPolicy=LEGACY`. |

---

## 6. Dosya haritası

```
sosyal_medya_analiz/
├─ src/
│  ├─ common.py               Spark oturumu, dosya yolları
│  ├─ s1_veri_hazirlama.py    Öğrenci 1: CSV oku, tipleri düzelt, profil çıkar
│  ├─ textproc.py             Öğrenci 2: temizlik fonksiyonları
│  ├─ s2_on_isleme.py         Öğrenci 2: çelişkili/boş satırları çıkar, temizliği uygula
│  ├─ s2_adim_adim_ornek.py   Öğrenci 2: bir tweetin adım adım temizlenmesi (sunum örneği)
│  ├─ s3_aggregation.py       Öğrenci 3: sorgular/ klasöründeki SQL'leri çalıştır
│  ├─ sql_calistir.py         Tek sorgu çalıştırma aracı (sınıfta kullanmak için)
│  ├─ s4_model.py             Öğrenci 4: model
│  ├─ s5_olceklenebilirlik.py Öğrenci 5: süre ölçümü
│  ├─ s5_gorsellestirme.py    Öğrenci 5: tüm grafikler
│  └─ run_all.py              Hepsini sırayla çalıştır
├─ sorgular/                  Tüm Spark SQL sorguları (01_ … 21_, soru-cevap: 90_ … 93_)
├─ reports/tables/            Sorgu sonuçları (CSV)
├─ reports/figures/           Grafikler (PNG)
├─ sunum/                     Sunum + sunumu üreten betik
└─ data/raw/                  İndirilen veri (git'e eklenmez)
```
