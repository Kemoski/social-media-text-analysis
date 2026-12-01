"""Tüm adımları sırayla çalıştırır.

Kullanım:
    python src/run_all.py                 tam çalışma (ölçeklenebilirlik deneyi dahil, ~35 dk)
    python src/run_all.py --olcek-atla    ölçek deneyi atlanır; hazır sonuçları (reports/tables/s5_olcek_*.csv) kullanılır (~10 dk)
"""
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent
ADIMLAR = [
    "s1_veri_hazirlama.py",       # Öğrenci 1
    "s1_sutun_profili.py",        #   ham sütunların boş değer / min / max / ortalama profili
    "s2_on_isleme.py",            # Öğrenci 2
    "s2_adim_adim_ornek.py",      #   sunumdaki adım adım temizlik örneği
    "s2_stopword_kontrol.py",     #   stopword listesinin veriyle kontrolü
    "s3_aggregation.py",          # Öğrenci 3 (sorgular/*.sql)
    "s4_model.py",                # Öğrenci 4
    "s5_olceklenebilirlik.py",    # Öğrenci 5 — süre ölçümü
    "s5_gorsellestirme.py",       # Öğrenci 5 — grafikler
]

for adim in ADIMLAR:
    if adim == "s5_olceklenebilirlik.py" and "--olcek-atla" in sys.argv:
        print(f"\n===== {adim} atlandı (hazır sonuçlar kullanılıyor) =====")
        continue
    print(f"\n===== {adim} =====", flush=True)
    kod = subprocess.call([sys.executable, str(SRC / adim)], cwd=SRC)
    if kod != 0:
        sys.exit(f"{adim} başarısız (kod {kod})")
print("\nTüm adımlar tamamlandı. Sonuçlar: reports/")
