# Sonuçlar — Proje 7 (Sentiment140, 1,6M tweet)

Ortam: Windows 11, 12 mantıksal çekirdek, 16 GB RAM, Spark 3.5.3 `local[*]`, Python 3.11.
Her sayının kaynağı için bkz. `SORU_CEVAP.md`.

## Öğrenci 1 — Veri hacmi ve dil özellikleri (`01_`, `02_` .sql, `s1_veri_profili.json`)

| Ölçüt | Değer |
|---|---|
| Satır / boyut | 1.600.000 tweet / 238,8 MB CSV → 121,6 MB parquet |
| Kullanıcı | 659.775 (ortalama 2,43 tweet, medyan 1, en fazla 549) |
| Tarih | 7 Nisan – 25 Haziran 2009 (80 günlük aralıkta 41 günde veri var) |
| Etiket | 800.000 negatif / 800.000 pozitif |
| Kalite | eksik değer yok; 1.685 tekrar eden id, 18.534 tekrar eden metin |
| Metin | ort. 74 karakter, 13,2 kelime; %46 mention, %30 ünlem, %4,8 URL, %2,2 hashtag |
| Dil (5.000 örnek) | %93,7 İngilizce |

## Öğrenci 2 — Ön işleme (`s2_on_isleme.json`)

- 1.600.000 → **1.588.691** tweet: 3.370 çelişkili etiketli satır (1.685 id × 2) ve 7.939 boş kalan tweet çıkarıldı.
- Farklı kelime 1.194.206 → **257.233** (%78 azalma). Olumsuzluklar korundu. `flag` sütunu tek değerli (NO_QUERY) olduğu için kaldırıldı.

## Öğrenci 3 — Spark SQL aggregation (`sorgular/04_ … 15_`)

- En sık kelimeler: not, good, day, get, like. En pozitif: followfriday, congratulations, welcome. En negatif: farrah, bummed, sad.
- Hashtagler: #followfriday (%95 pozitif), #fb, #ff, #squarespace, #iranelection (%15 pozitif).
- Yükselen kelimeler olayları yakalıyor: carradine (4 Haziran), mcmahon (23 Haziran), fawcett (25 Haziran).
- Kullanıcıların 404.503'ü (%62) tek tweet atmış.

## Öğrenci 4 — Model (`s4_model.json`, `20_model_dogrulugu.sql`)

| Model | %20 test doğruluk | Elle etiketli (359) | Eğitim |
|---|---|---|---|
| Lojistik Regresyon (TF-IDF) | **0,783** | **0,822** | 43 sn |
| Naive Bayes (TF-IDF) | 0,761 | 0,772 | 21 sn |

## Öğrenci 5 — Eğilim ve ölçeklenebilirlik

- 17 Haziran sonrası etiketlerin tamamı negatif (veri toplama yönteminden). Model tahmini 16 Haziran'a kadar etiketle
  neredeyse aynı, sonrasında %22 pozitif → model etiketsiz veride de eğilimi izleyebiliyor; örneklem dengesi şart.
- Veri boyutu: ön işleme + aggregation 0,08M satırda 7 sn → 6,4M satırda 120 sn (yaklaşık doğrusal).
- Çekirdek: 1 → 12 çekirdekte 132 sn → 28 sn, **4,75× hızlanma** (verimlilik 12 çekirdekte 0,40).
