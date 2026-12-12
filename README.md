# Uzaylılar Çay Bahçesinde

UPBGE 0.50 ve Python ile geliştirilen dosya tabanlı kule savunma oyunu.

## Oyunu çalıştırma

1. UPBGE 0.50 ile `oyun.blend` dosyasını açın.
2. `veri_klasoru.txt` içine çalıştırmak istediğiniz veri klasörünü yazın. Örnek: `veri_1`.
3. Oyunu UPBGE Player ile başlatın.
4. `1`, `2` ve `3` tuşlarıyla sırasıyla simit, çaydanlık ve lokum kulesini seçin. Boş yuvaya sol tıklayarak kule kurun; dolu yuvaya tıklayarak kuleyi seçin.

Sahne ve oyun betikleri `oyun.blend` dosyasına gömülüdür. Ses efektleri `assets` klasöründe bulunmalıdır.

## Testler

Proje klasöründe:

```powershell
python -m unittest -v test_bonuslar
python test_calistir.py paket_ornek
```

## Proje yapısı

- `kurallar.py`: Motor bağımsız oyun kuralları ve simülasyon.
- `oyun_bge.py`: UPBGE girişleri, sahne eşlemesi, HUD, ses ve rekor kaydı.
- `sahne_olustur.py`: Oyun sahnesi ve nesne havuzlarının üretimi.
- `deneme_verileri/`: Senaryo veri kümeleri.
- `paket_ornek/`: Sağlanan regresyon testleri.
