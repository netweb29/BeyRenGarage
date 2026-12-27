# BeyRenGarage için doğrulama notları

## Teslim defterleri

İki defteri eğitim kapalıyken sırasıyla boş çıktılardan başlattık. Her biri ayrı çekirdekte 21 kod hücresi çalıştırdı ve 39 çıktı üretti. Beytullah’ın defterinde altı, Eren’in defterinde yedi grafik var. Yeni iki panelli grafikte en çok eksik değeri olan alanlar ve kasa tipi sayıları görülebilir.

Rapor kontrolü 70 model-kat kaydındaki 210 ölçüyü hata toplamlarından hesaplıyor. Her RF ve ET aramasında en düşük iç MAE’nin seçildiğini ve son tabloların kayıtlarla uyumunu denetliyor. Ayrıca kat toplamlarından birleşik RMSE’yi hesaplıyor. Kasa tipine ve mil bilgisinin bulunup bulunmamasına göre gruplandırılmış hataların ağırlıklı ortalamalarını genel MAE ile ayrı ayrı karşılaştırıyor. Satır düzeyindeki tahminler dağıtılmadığı için bu kontrol toplu kayıtlarla sınırlı.

## İsteğe bağlı çalışma

İlk kod hücresindeki eğitim seçeneği kapalı gelir. Jupyter’da açıldığında yalnız eğitim ilanlarıyla çalışır. Ridge’in ilk araması ve takip deneyinin beş dış katı ayrı adımlardır. Öğrenilen modelleri ve tahminleri defterden dosyaya yazmıyoruz. Yeni ölçüler ve kayıtlı değerlerden farkları 5.3’te yer alır. Eğitim açıksa son tablo yeni hesaplanan yedi satırı “Bu çalıştırma” adıyla gösterir. İlk planın altı satırı her iki durumda da kayıtlı değerlerden gelir.

Bu sürümde eğitim tekrarlanmadı. Model tanımları ve arama parametreleri özgün kodla karşılaştırıldı. İç ayrımın boyutları ve indeksleri örnek kasa tipi etiketleriyle kontrol edildi. Tam eğitim ve ham CSV’den yeni ayrım bu kontrolün kapsamı dışındadır.

## Önceki çalışmanın kayıtları

18 Aralık 2026 tarihli kontrolde özgün yerel tahminlerle 210 ölçü karşılaştırılmıştı. Aşağıdaki süreler ve satır düzeyindeki doğrulamalar o çalışmaya aittir. Önemler, ön eleme ve satıcı örtüşmesi önceki kaynaklardan alınmıştır. [Kapsam ve yöntem](rapor-notlari.md).

## Özgün deneyin çalışma ortamı

Windows, Python 3.11.9 ve requirements.txt içindeki sürümler. Her defter boş çıktılarla ayrı Jupyter çekirdeğinde çalıştı. 6 fiziksel çekirdek, 12 mantıksal işlemci ve yaklaşık 16 GB RAM. Her ormanda en fazla 6 iş parçacığı. Süreler başka işlerin yükünden etkilenebilir.

## Önceki eğitim sırasında yapılan kontroller

- Her üye 5 dış kat × 2 aile × 8 aday ile 80 iç uyum gerçekleştirdi. 35 dış model değerlendirmesi yapıldı. Son orman kurulumu için üye başına 16 ek iç uyum ve bir tam eğitim var.
- Dış doğrulama tahminleri her model için 120.000 satırı bir defa kapsadı. İç ve dış doğrulama ayrılığı ve iki üyenin aynı iç alt örneği kullandığı doğrulandı.
- Kat dışı MAE, RMSE ve R²’nin 210 değeri tekrar hesaplandı. İç seçimler, dosya imzaları ve ortak referanslar karşılaştırıldı.
- %50 üzerinde eksiklik durumunda kalan 34 alanla tam referans ve 30/31 kişisel seçimler çalıştı. Yalnız 30 alan kaldığında 31 isteyen seçici açıklayıcı hata verdi.
- İlk planı kuran betik, geçmiş kat eğitim kayıtlarından başlayarak toplu test sonucu ve plan bulunmayan bir dizinde sınandı. İlk adaylar yeniden üretildi. Ridge ve CART dosya özetleri değişti, her ikisinin 120.000 eğitim satırındaki tahmin farkı sıfırdı.
- Sürüm denetimi için geçici Git indeksinden satır sonu dönüşümü açık ve kapalı kopyalar çıkarıldı. Python, notebook ve JSON dosyaları iki durumda da bayt düzeyinde eşleşti.

## Takip deneyinin kayıtlı sonuçları

| Üye | Yöntem | İlk ÇD MAE | Yeni ÇD MAE ± ss | MAE azalması | Eğitim MAE | ÇD − eğitim |
|---|---|---:|---:|---:|---:|---:|
| Beytullah Daldaban | RF | 2.771,74 | 2.009,97 ± 60,99 | %27,48 | 1.335,27 | 674,71 |
| Beytullah Daldaban | ET | 3.993,98 | 2.069,96 ± 31,04 | %48,17 | 759,38 | 1.310,58 |
| Nevzat Eren Tuğ | RF | 2.761,51 | 1.999,19 ± 65,91 | %27,61 | 1.196,80 | 802,38 |
| Nevzat Eren Tuğ | ET | 4.072,45 | 2.063,58 ± 59,62 | %49,33 | 747,35 | 1.316,23 |

Hatalar USD cinsindendir. İlk ve yeni sonuçlar aynı dış katlarda ölçüldü. İlk deneye göre fark tek bir hiperparametreyle açıklanamaz. Hem arama hem de birden fazla ayar değişti. Ortak kukla, tam ve seçilmiş α=1 Ridge ile OLS veya CART dış ölçüleri ilk kayıtla eşleşti.

### Beytullah Daldaban

Özgün deneyin eğitim süresi yaklaşık 15 dk 35 sn. Tam eğitim için RF, A6 seçildi. Dış katlarda mutlak hatanın medyanı 1.212,73 USD, 90. yüzdeliği 3.848,98 USD. RF tahminleri ilanların %52,34 kadarında ET’den daha küçük mutlak hata verdi. MAE sıralaması her ilanda ya da her alt grupta üstünlük anlamına gelmez.

### Nevzat Eren Tuğ

Özgün deneyin eğitim süresi yaklaşık 16 dk 36 sn. Tam eğitim için RF, A8 seçildi. Dış katlarda mutlak hatanın medyanı 1.214,24 USD, 90. yüzdeliği 3.860,00 USD. RF tahminleri ilanların %51,81 kadarında ET’den daha küçük mutlak hata verdi. MAE sıralaması her ilanda ya da her alt grupta üstünlük anlamına gelmez.

## Sınırlar

İç aramada 15.000 ilan kullanılması hesaplama süresini sınırladı. Bu örnek, tüm dış eğitimin sıralamasını garanti etmez. Sekiz aday belirli bir arama alanını kapsıyor. Daha yüksek sütun oranları veya daha çok ağaç ayrıca sınanmadı. Özellikle Extra Trees için eğitim hatasının doğrulamadan çok daha küçük olması aşırı uyum riskini gösterir. Takip ortalamaları ile ilk test ölçümleri farklı değerlendirme kümelerine aittir. İlk testteki üç model dışında hiçbir yapıya test skoru atanmamıştır.


## Şekil 7 kontrolü

İkinci defter, [kayıtlı gruplardan](cart-artik.json) [grafiği](../artik_analizi.py) oluşturur. Yerel doğrulama, 120.000 eğitim ilanı için kaydedilmiş CART tahminleriyle aynı altı grubu yeniden hesaplar. Son gruptaki 3.834 ilanın 2.127’sinde tahmin ilan fiyatını aşar. Medyan artık −979 USD’dir.
