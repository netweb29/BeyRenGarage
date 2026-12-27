# Jupyter’da iki defteri açma

ZIP’i tamamen çıkarın. `notebooks`, `docs` ve Python dosyaları aynı proje klasöründe kalsın. İki defteri istediğiniz sırada açabilirsiniz.

## Kurulum

[README](../README.md) içindeki Python 3.11 ortamını kurduktan sonra proje klasöründe şu komutları çalıştırın.

```powershell
.\.venv-beyren\Scripts\python.exe -m pip install notebook
.\.venv-beyren\Scripts\python.exe -m ipykernel install --sys-prefix --name beyrengarage --display-name "BeyRenGarage (Python 3.11)"
.\.venv-beyren\Scripts\python.exe -m notebook
```

`notebooks` klasöründe Beytullah için `_1.ipynb`, Eren için `_2.ipynb` dosyasını açın. Çekirdek olarak **BeyRenGarage (Python 3.11)** seçin.

## İki çalışma biçimi

**Raporu incelemek için** ilk kod hücresini `False` bırakın. Çekirdeği yeniden başlatıp bütün hücreleri çalıştırın. İndirme gerekmez. Her defterde 21 kod hücresi ve 39 çıktı vardır. Birinci defter altı, ikinci defter yedi grafik üretir. İkisi de 13 satırlık bir karşılaştırma ve dört cümlelik yorumla biter.

**Modelleri yeniden eğitmek için** [README’nin 2. bölümündeki](../README.md) iki eğitim dosyasını hazırlayın. İlk kod hücresinde `EGITIMI_YENIDEN_CALISTIR = True` yapın. Çekirdeği yeniden başlatıp tüm hücreleri çalıştırın. Bu seçenek uzun sürer. Tarayıcı defterin çıktılarını otomatik kaydedebileceğinden ayrı bir çalışma kopyası kullanın.

## Kodun sırası

Metin hücrelerini de sayarak numaralandırdık.

| Hücre | Ne yapıyor? |
|---|---|
| 2–3 | Çalışma biçimini belirler. Eğitim açıksa ortak katları yükler. |
| 6, 10 | Fiyat, mil, eksik değer ve kasa tipi grafiklerini çizer. |
| 15 | Beytullah’ta mutlak Pearson katsayısına göre 30, Eren’de ağaç önemine göre 31 alan seçen sınıfı tanımlar. |
| 17, 19 | Modelleri tanımlar. Eğitim açıksa ilk deneyin Ridge aramasını yapar. |
| 21, 23 | RF ve ET için sekizer ayarı karşılaştıran ve beş dış katta eğitim yapan fonksiyonları tanımlar. |
| 25 | Eğitim açıksa fonksiyonları çağırır. Yeni ölçüleri ve eski kayıtlardan farklarını gösterir. |
| 27 | Hata toplamlarından MAE, RMSE ve R² hesaplar. Ridge için iki α değerini aynı katlarda karşılaştırır. |
| 32 | İlk defterde sütun sayısıyla Ridge hatasını, ikinci defterde şehir bilgisinin seçime etkisini karşılaştırır. |
| 37, 39 | RF’nin kareli hatasının katlara dağılımını ve hata gruplarını gösterir. İlk defterde A6 ile A8 farkını, ikincide CART artıklarını inceler. |
| 41 | RF ve ET’nin MAE değerlerini aynı dış katlarda karşılaştırır. |
| 43 | Takip deneyi ile ilk planı tek tabloda gösterir ve sonuçları yorumlar. |

Örneğin iki ilanın hataları −100 ve +300 USD ise mutlak hataların toplamı 400 USD, MAE ise 200 USD olur. Hücre 27’de aynı hesabı her doğrulama katındaki 24.000 ilan için yapıyoruz.

Yeni model ve kat tahminleri çekirdek kapandığında silinir. 27–41. hücreler iki çalışma biçiminde de rapor kayıtlarını kullanır. Eğitim açıksa 43. hücrenin ilk yedi satırında “Bu çalıştırma” başlığı altında yeni ölçüler yer alır. Son altı satırda ilk planın kayıtlı değerleri korunur. Takip modellerinin test puanı yoktur.

[İş bölümü](../docs/katki.md) · [Deney sırası](../docs/rapor-notlari.md) · [Sonuç tablosu](../docs/ekip-v2.md)
