-- SUNUM: "Dil özellikleri" slaytı (Öğrenci 1)
-- Ortalama uzunluk ve mention / hashtag / URL / ünlem içeren tweet yüzdesi
SELECT
    ROUND(AVG(LENGTH(text)), 1)                                         AS ort_karakter,
    ROUND(AVG(SIZE(SPLIT(TRIM(text), ' +'))), 1)                        AS ort_kelime,
    ROUND(100 * AVG(CASE WHEN text RLIKE '@[A-Za-z0-9_]' THEN 1 ELSE 0 END), 1) AS mention_yuzde,
    ROUND(100 * AVG(CASE WHEN text RLIKE '#[A-Za-z0-9_]' THEN 1 ELSE 0 END), 1) AS hashtag_yuzde,
    ROUND(100 * AVG(CASE WHEN text RLIKE 'http|www[.]'   THEN 1 ELSE 0 END), 1) AS url_yuzde,
    ROUND(100 * AVG(CASE WHEN text LIKE '%!%'            THEN 1 ELSE 0 END), 1) AS unlem_yuzde
FROM tweets_ham
