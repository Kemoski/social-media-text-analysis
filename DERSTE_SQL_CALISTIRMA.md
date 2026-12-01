# Derste Spark SQL Nasıl Çalıştırılır?

## 1. Konsolu açma (10–15 saniye sürer)

**En kolay yol:** proje klasöründeki **`SQL_KONSOL.bat`** dosyasına çift tıklayın.

**PowerShell ile:** proje klasöründe şu iki komutu çalıştırın:
```powershell
cd <proje klasörü>      # ör. cd C:\projeler\social-media-text-analysis
```
```powershell
C:\dev\venvs\sma311\Scripts\python.exe src\sql_calistir.py konsol
```

Açılınca şunu görürsünüz:
```
Spark SQL konsolu hazır. Tablolar: tweets_ham, tweets, tahminler
SQL yazıp ; ile bitirin  |  dosya adı: 07_en_sik_hashtagler  |  .tablolar  .sorgular  cikis
Spark arayüzü: http://localhost:4040

SQL>
```
Açılış sırasında çıkan `WARN ... winutils.exe` gibi satırlar **normaldir**, hata değildir.

## 2. Konsolda neler yazılır?

| Ne yazarsınız | Ne olur |
|---|---|
| `SELECT COUNT(*) FROM tweets;` | SQL çalışır, sonuç tablo olarak gelir. **Sonuna `;` koymayı unutmayın.** |
| Birden çok satıra SQL | `;` yazana kadar `...>` ile devam eder, sonra çalışır. |
| `07_en_sik_hashtagler` | `sorgular/07_en_sik_hashtagler.sql` dosyasının SQL'ini ekrana yazar ve çalıştırır. |
| `90_hashtag_detay hashtag=fb` | Parametreli sorgu: `:hashtag` yerine `fb` konur. |
| `.tablolar` | Tüm tabloları ve sütunlarını (tipleriyle) gösterir. |
| `.sorgular` | Hazır sorgu dosyalarını listeler. |
| `cikis` | Konsolu kapatır. |

SQL'i yanlış yazarsanız konsol kapanmaz; `HATA: [PARSE_SYNTAX_ERROR] ...` yazar, düzeltip tekrar yazarsınız.

**Spark arayüzü:** Konsol açıkken tarayıcıda **http://localhost:4040** açılırsa, çalıştırdığınız her sorgunun Job, Stage ve Task'ları ve SQL sekmesinde yürütme planı görülür. Bu ekran mimari sorularında çok işe yarar.

### Tabloları ve sütunları görme

| Komut | Ne gösterir |
|---|---|
| `.tablolar` | Tüm tablolar; her birinin açıklaması, sütunları, tipleri ve **her sütunun ne işe yaradığı** (tek ekranda) |
| `SHOW TABLES;` | Tablo adlarının listesi (standart Spark SQL komutu) |
| `DESCRIBE tweets;` | Bir tablonun sütunları: `col_name` (ad), `data_type` (tip), `comment` (ne işe yaradığı) |
| `DESCRIBE csv_ham;` | Ham dosyanın sütunları ve belgelerdeki karşılıkları (ids, date, flag…) |
| `SELECT * FROM tweets LIMIT 5;` | Tablonun ilk 5 satırı (verinin nasıl göründüğü) |

Açıklamalar kodda `src/sql_calistir.py` dosyasındaki `SUTUN_ACIKLAMALARI` sözlüğünde yazılıdır. Tablolar kaydedilirken Spark'a sütun yorumu (comment) olarak eklenir; bu yüzden standart `DESCRIBE` komutu da onları gösterir.

### Tablolar

| Tablo | İçerik | Sütunlar |
|---|---|---|
| `csv_ham` | İndirilen CSV dosyasının hiç dokunulmamış hâli (1.600.000) | target, id, date_str, query (flag), user, text (hepsi metin) |
| `tweets_ham` | Öğrenci 1'in hazırladığı ham veri (1.600.000) | id, created_at, user, text, label |
| `tweets` | Öğrenci 2'nin temizlediği veri (1.588.691) | + clean_text, tokens, hashtags, mentions, n_urls, n_mentions, n_hashtags, n_exclaim, n_tokens |
| `tahminler` | Öğrenci 4'ün modelinin %20 test tahminleri | id, created_at, label, prediction |

`label`: 1 = pozitif, 0 = negatif. `tokens`, `hashtags` ve `mentions` dizi (array) tipindedir; içinde arama yapmak için `ARRAY_CONTAINS`, satırlara açmak için `EXPLODE` kullanılır.

## 3. Derste sorulabilecek sorular için hazır SQL'ler (kopyala-yapıştır)

**Kaç tweet, kaç kullanıcı var?**
```sql
SELECT COUNT(*) AS tweet, COUNT(DISTINCT user) AS kullanici FROM tweets_ham;
```

**Ham CSV dosyasındaki sütunları göster / flag sütunu neden kaldırıldı?** CSV dosyası doğrudan sorgulanabilir; başlık satırı olmadığı için sütunlar `_c0 … _c5` adını alır:
```sql
SELECT _c0 AS target, _c1 AS ids, _c2 AS date, _c3 AS flag, _c4 AS user FROM csv.`data/raw/training.1600000.processed.noemoticon.csv` LIMIT 3;
```
```sql
SELECT _c3 AS flag, COUNT(*) AS adet FROM csv.`data/raw/training.1600000.processed.noemoticon.csv` GROUP BY _c3;
```
→ Tek satır döner: `NO_QUERY | 1600000`. Her satırda aynı değer olduğu için sütun bilgi taşımaz.

**Her sütunun boş değer sayısı, min / max / ortalaması (ham dosya):**
```
16_ham_sutun_profili
```
→ Tüm sütunlarda boş değer 0. `text` uzunluğu min 6, max 374, ortalama 74,1 karakter.

**Etiket dağılımı:**
```sql
SELECT label, COUNT(*) AS adet FROM tweets_ham GROUP BY label;
```

**Çelişkili etiketli tweetler (temizlikte neden 3.370 satır silindi?):**
```sql
SELECT id, COUNT(*) AS kopya, COUNT(DISTINCT label) AS etiket_cesidi FROM tweets_ham GROUP BY id HAVING COUNT(DISTINCT label) = 2 LIMIT 5;
```
```sql
SELECT id, label, text FROM tweets_ham WHERE id = 1468310350;
```

**Temizlik öncesi ve sonrası aynı tweet:**
```sql
SELECT text, clean_text, tokens FROM tweets WHERE id = 1964396930;
```

**En sık kelimeler / hashtagler:**
```
04_en_sik_kelimeler
07_en_sik_hashtagler
```

**Bir hashtagin içinde ne var?** Derste `fb` veya `followfriday` ile gösterin. `iranelection` sonuçlarında müstehcen bir spam tweet var; ekrana yansıtmayın.
```
90_hashtag_detay hashtag=fb
91_hashtag_ile_gecen_kelimeler hashtag=squarespace
```

**Bir kelime hangi günlerde geçiyor?**
```
92_kelime_detay kelime=farrah
```
→ En çok 25 Haziran 2009'da (495 tweet, %0 pozitif): Farrah Fawcett'in öldüğü gün. Örnek tweet sütununda bir satırda küfür geçiyor; ekrana yansıtırken dikkat edin. Bu sorgu gerçek tweetleri olduğu gibi gösterir.

**Belirli bir gündeki tweet sayısı ve pozitif oranı:**
```sql
SELECT COUNT(*) AS tweet, ROUND(AVG(label), 3) AS pozitif_orani FROM tweets WHERE TO_DATE(created_at) = '2009-06-15';
```

**"not" kelimesi geçen tweetlerin yüzde kaçı negatif?**
```sql
SELECT ROUND(1 - AVG(label), 3) AS negatif_orani, COUNT(*) AS adet FROM tweets WHERE ARRAY_CONTAINS(tokens, 'not');
```

**Model doğruluğu ve karışıklık matrisi:**
```
20_model_dogrulugu
```
veya elle:
```sql
SELECT label, prediction, COUNT(*) AS adet FROM tahminler GROUP BY label, prediction ORDER BY label, prediction;
```

**Sorgunun Spark'taki yürütme planı (DAG / shuffle sorusu gelirse):**
```sql
EXPLAIN SELECT hashtag, COUNT(*) FROM (SELECT EXPLODE(hashtags) AS hashtag FROM tweets) GROUP BY hashtag;
```
Çıktı (plan **aşağıdan yukarıya** okunur):
```
+- HashAggregate(keys=[hashtag], functions=[count(1)])            4) parçalar birleşir, son sayım
   +- Exchange hashpartitioning(hashtag, 24)                       3) SHUFFLE: aynı hashtagler aynı parçaya taşınır (24 parça)
      +- HashAggregate(keys=[hashtag], functions=[partial_count])  2) her parçada önce kısmi sayım
         +- Generate explode(hashtags)                             1b) EXPLODE: dizi satırlara açılır
            +- Filter (size(hashtags) > 0)                         1a) hashtagi olmayan tweetler baştan elenir
               +- FileScan parquet [hashtags]                      0) dosyadan SADECE hashtags sütunu okunur
```
- **Exchange** satırı shuffle'dır, yani wide transformation.
- Spark'ın optimizer'ı (Catalyst) iki iyileştirmeyi kendisi yapmıştır: yalnızca gerekli sütunu okur (`ReadSchema: hashtags`) ve filtreyi en başa alır. Bu, lazy evaluation'ın faydasıdır.
- 24 sayısı `spark.sql.shuffle.partitions` ayarından gelir (`src/common.py`).

## 4. Konsol açmadan tek sorgu çalıştırma

```powershell
C:\dev\venvs\sma311\Scripts\python.exe src\sql_calistir.py 07_en_sik_hashtagler
```
```powershell
C:\dev\venvs\sma311\Scripts\python.exe src\sql_calistir.py "SELECT COUNT(*) FROM tweets"
```
Her komut Spark'ı yeniden başlattığı için birkaç sorgu çalıştıracaksanız konsol daha hızlıdır.

## 5. "Bu nasıl çalışıyor?" sorusu gelirse (kod: `src/sql_calistir.py`)

1. **Spark başlatılır:** `get_spark()` → `SparkSession` (`local[*]`, 12 çekirdek).
2. **Dosyalar tablo olarak tanıtılır:** `tablolari_kaydet()`, parquet dosyalarını okuyup `createOrReplaceTempView("tweets")` ile SQL'in tanıyacağı bir ad verir. Veri henüz okunmaz (lazy evaluation).
3. **SQL çalıştırılır:** `spark.sql(sql)` sorguyu Catalyst optimizer'a verir, plan çıkarılır. Sonuç bir **DataFrame**'dir.
4. **Sonuç gösterilir:** `.show()` bir **action**'dır; gerçek hesaplama bu anda başlar ve Executor'lar paralel çalışır.
5. **Parametreli sorgu:** `spark.sql(sql, args={"hashtag": "fb"})`; SQL içindeki `:hashtag` güvenli biçimde doldurulur.

```python
spark.read.parquet("data/interim/tweets_clean.parquet").createOrReplaceTempView("tweets")
spark.sql("SELECT COUNT(*) FROM tweets").show()
```

## 6. Sorun çıkarsa

| Belirti | Çözüm |
|---|---|
| `JAVA_GATEWAY_EXITED` / Java bulunamadı | `$env:JAVA_HOME="C:\Program Files\Eclipse Adoptium\jdk-17.0.20.101-hotspot"` yazıp tekrar deneyin. |
| `Python worker exited unexpectedly` | Python 3.12 kullanılıyordur. Mutlaka `C:\dev\venvs\sma311\Scripts\python.exe` ile çalıştırın. |
| `Table or view not found: tweets` | `data/interim/` boştur. Önce `python src\run_all.py` çalıştırılmalıdır (~15 dk). |
| `SUCCESS: The process with PID ... terminated` | Normaldir; Spark kapanırken Java süreçlerini kapatır. |
| Türkçe karakterler bozuk | `SQL_KONSOL.bat` kullanın (UTF-8'e geçer). |
