-- SUNUM: "Veri seti" slaytındaki sayılar (Öğrenci 1)
-- Tablo: tweets_ham  (ham veri, temizlenmeden önce; 1.600.000 satır)
SELECT
    COUNT(*)                                   AS toplam_tweet,
    COUNT(DISTINCT user)                       AS farkli_kullanici,
    COUNT(*) - COUNT(DISTINCT id)              AS tekrar_eden_id,
    COUNT(*) - COUNT(DISTINCT text)            AS tekrar_eden_metin,
    MIN(created_at)                            AS ilk_tarih,
    MAX(created_at)                            AS son_tarih,
    SUM(CASE WHEN label = 1 THEN 1 ELSE 0 END) AS pozitif_tweet,
    SUM(CASE WHEN label = 0 THEN 1 ELSE 0 END) AS negatif_tweet
FROM tweets_ham
