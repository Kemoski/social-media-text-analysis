-- SORU-CEVAP: "Ham veride boş değer var mıydı? Sütunların min / max / ortalama değerleri neydi?"
-- Tablo: csv_ham = indirilen CSV dosyasının hiç dokunulmamış hâli (tüm sütunlar metin)
--   target = duygu etiketi, id = tweet no, date_str = tarih, query = flag, user = kullanıcı, text = tweet
SELECT
  COUNT(*)                                                             AS satir,
  -- boş (NULL) ya da boş / yalnızca boşluk metin sayıları
  SUM(CASE WHEN target   IS NULL OR TRIM(target)   = '' THEN 1 ELSE 0 END) AS target_bos,
  SUM(CASE WHEN id       IS NULL OR TRIM(id)       = '' THEN 1 ELSE 0 END) AS id_bos,
  SUM(CASE WHEN date_str IS NULL OR TRIM(date_str) = '' THEN 1 ELSE 0 END) AS date_bos,
  SUM(CASE WHEN query    IS NULL OR TRIM(query)    = '' THEN 1 ELSE 0 END) AS flag_bos,
  SUM(CASE WHEN user     IS NULL OR TRIM(user)     = '' THEN 1 ELSE 0 END) AS user_bos,
  SUM(CASE WHEN text     IS NULL OR TRIM(text)     = '' THEN 1 ELSE 0 END) AS text_bos,
  -- min / max / ortalama
  MIN(CAST(target AS INT)) AS target_min, MAX(CAST(target AS INT)) AS target_max, AVG(CAST(target AS INT)) AS target_ort,
  MIN(CAST(id AS LONG))    AS id_min,     MAX(CAST(id AS LONG))    AS id_max,
  COUNT(DISTINCT query)    AS flag_farkli_deger,
  MIN(LENGTH(text))        AS text_min_karakter, MAX(LENGTH(text)) AS text_max_karakter,
  ROUND(AVG(LENGTH(text)), 1) AS text_ort_karakter,
  -- tekrarlar
  COUNT(*) - COUNT(DISTINCT id)   AS tekrar_eden_id,
  COUNT(*) - COUNT(DISTINCT text) AS tekrar_eden_metin
FROM csv_ham
