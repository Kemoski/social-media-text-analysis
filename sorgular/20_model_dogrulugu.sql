-- SUNUM: "Model sonuçları" slaytı (Öğrenci 4)
-- Tablo: tahminler (s4_model.py en iyi modelin %20 test tahminlerini kaydeder)
-- Doğruluk = doğru tahmin / toplam ; karışıklık matrisi = gerçek x tahmin sayıları
SELECT ROUND(AVG(CASE WHEN label = prediction THEN 1 ELSE 0 END), 4) AS dogruluk,
       SUM(CASE WHEN label = 1 AND prediction = 1 THEN 1 ELSE 0 END)  AS dogru_pozitif,
       SUM(CASE WHEN label = 0 AND prediction = 0 THEN 1 ELSE 0 END)  AS dogru_negatif,
       SUM(CASE WHEN label = 0 AND prediction = 1 THEN 1 ELSE 0 END)  AS yanlis_pozitif,
       SUM(CASE WHEN label = 1 AND prediction = 0 THEN 1 ELSE 0 END)  AS yanlis_negatif,
       COUNT(*)                                                       AS test_tweet
FROM tahminler
