# Uzaylılar Çay Bahçesinde

UPBGE 0.50 ve Python ile geliştirilen dosya tabanlı kule savunma oyunu.

## Oyunu çalıştırma

1. UPBGE 0.50 ile `ogrenci_paketi/oyun_bonus.blend` dosyasını açın.
2. `veri_klasoru.txt` içine çalıştırmak istediğiniz veri klasörünü yazın. Örnek: `veri_2`.
3. Oyunu UPBGE Player ile başlatın.
4. `1`, `2` ve `3` tuşlarıyla sırasıyla simit, çaydanlık ve lokum kulesini seçin. Boş yuvaya sol tıklayarak kule kurun; dolu yuvaya tıklayarak kuleyi seçin.

Sahne ve oyun betikleri `oyun_bonus.blend` dosyasına gömülüdür. Ses efektleri `ogrenci_paketi/assets` klasöründe bulunmalıdır.

## Testler

Proje klasöründe:

```powershell
python -m unittest -v test_bonuslar
python test_calistir.py paket_ornek
```

## Proje yapısı

- `ogrenci_paketi/kurallar.py`: Motor bağımsız oyun kuralları ve simülasyon.
- `ogrenci_paketi/oyun_bge.py`: UPBGE girişleri, sahne eşlemesi, HUD, ses ve rekor kaydı.
- `ogrenci_paketi/sahne_olustur.py`: Oyun sahnesi ve nesne havuzlarının üretimi.
- `ogrenci_paketi/deneme_verileri/`: Senaryo veri kümeleri.
- `ogrenci_paketi/paket_ornek/`: Sağlanan regresyon testleri.
