# BeyRenGarage • Nihai rapor için bulgular

**Araştırma sorusu** — Eylül 2020'de ABD’deki ikinci el araçların ilan fiyatı, araç ve ilan özelliklerinden ne kadar doğru tahmin edilebilir?

İlk deneyde ekip, doğrulama MAE’siyle seçtiği CART ile 30.000 ilanda ortalama 2.602,27 USD mutlak hata elde etti. Eğitim ortalamasını kullanan kukla modelin hatası 10.437,01 USD idi. Göreli azalma %75,07 ile önerideki %20 hedefini karşıladı. Bulgular ilan fiyatlarını kapsar. Gerçekleşmiş satış bedeli ve farklı yıllara ilişkin genelleme ölçülmedi.

## 1. Deneylerin sırası

1. İlk profilde 66 alan incelendi. Kapsam 3.000.040 ilandan 1.529.003 ikinci el ilana indi. 24 yinelenen ilan çıkarıldı. Pilot kapsamındaki 150.000 ilan ve önceki ayrımdaki 30.000 kayıt dışlandı. Kalan 1.348.979 kayıttan kasa tipi kotalarıyla 150.000 araç seçildi. Örneklem tohumu 445, ortak ayrım ve beş kat tohumu 42.
2. İlk ortak deneyde 120.000 eğitim ilanı kullanıldı. Tam Ridge ve kukla ortak referanslar olduğundan kişisel seçim havuzuna girmedi. Beytullah’ın adayı Pearson ile Ridge, Eren’in adayı ağaç önemiyle CART idi. Ekip CART’ı MAE ile belirledi. Bu üç test yapısı kukla, seçilmiş Ridge ve CART’tır. Tam Ridge’in bağımsız test ölçümü yok.
3. Ortak test **ilk deneyin sonunda** bir defa ölçüldü. Plan ve sonuçlar [ilk karar](nihai_plan.json) ve [toplu kayıt](nihai_sonuc.json) dosyalarında tutulur. İlk testte CART en düşük MAE’yi verdi. Ridge ise daha düşük RMSE ve daha yüksek R² verdi. Tercih sırası test sonrasında değişmedi.
4. Bu sonuç bilindikten sonra iki kişisel yol üzerinde RF ve ET araması genişletildi. Yalnız eğitim verisi kullanıldı. Her 96.000 satırlık dış eğitim parçasından 15.000 ilan seçildi. Tek iç ayrım 12.000 eğitim ve 3.000 doğrulama ilanından oluştu. Sekiz ayar iki ailede ayrı ayrı karşılaştırıldı. Beş dış katın 24.000’er ilanı aramadan ayrıydı. Toplam 160 iç aday uyumu ve 70 dış model değerlendirmesi vardır. Tam eğitimdeki son aramalar ayrıdır.
5. Rapor hazırlığında mevcut tahminlerden hata toplamları çıkartıldı. Defterler bunlardan kat bazında MAE, RMSE ve R² hesaplar. Yeni eğitim veya test skoru üretilmedi.

## 2. Karşılaştırma ve yorum

[Zorunlu ekip tablosu](ekip-v2.md) iki dönemi aynı yapıda gösterir. MAE ve RMSE için USD, süreler için saniye/kat kullanıldı. Yıldızlar yuvarlama öncesi sonuçlara göre atanır. Dış katlarda örnek standart sapma kullanılır. Birleşik ölçü, tüm kat dışı tahminleri bir defada değerlendirir ve beş oranın aritmetik ortalamasından farklı olabilir.

| Model ve kapsam | Kat MAE ortalaması ± ss | Kat RMSE ortalaması ± ss | Kat R² ortalaması ± ss | Birleşik R² | İlk test MAE |
|---|---:|---:|---:|---:|---:|
| İlk CART | 2.533,45 ± 64,89 | 8.740,71 ± 3.972,09 | 0,7508 ± 0,1602 | 0,7165 | 2.602,27 |
| Takip RF · Beytullah | 2.009,97 ± 60,99 | 7.994,12 ± 4.314,03 | 0,7862 ± 0,1727 | 0,7491 | — |
| Takip RF · Eren | 1.999,19 ± 65,91 | 7.995,16 ± 4.285,52 | 0,7864 ± 0,1714 | 0,7497 | — |

İlk CART’ın test R²’si 0,4673’tür. Eğitim katlarında görülen uç hatalar, test düşüşünün nedenini tek başına kanıtlamaz. Yeni ormanların testte daha iyi olduğunu söyleyemeyiz.

Eren’in RF modeli beş katın dördünde daha düşük MAE verdi. Beytullah eksi Eren farkı 10,79 USD. Kat farkları 10,61, −2,19, 18,51, 10,32 ve 16,69 USD. Beytullah’ın ortalama RMSE’si 1,04 USD daha düşük. Yöntemle birlikte 30/31 alan sayısı ve seçilen ayarlar da değişiyor. İstatistiksel üstünlük çıkarılamaz.

## 3. İşe yaramayan denemeler

- Pearson filtresi kodlanan sütun sayısını yaklaşık %41 azalttı. Aynı α ile tam Ridge, seçilmiş Ridge’den beş katta da daha düşük MAE verdi. MAE farkı 24,36 USD. Ağaç seçimiyle Ridge de tam Ridge’den 21,95 USD daha fazla hata yaptı.
- Ridge’de α değerini 1’den 10’a çıkarınca ortalama MAE Beytullah’ta 11,98 USD, Eren’de 8,97 USD arttı. Ortalama RMSE sırasıyla 101,18 ve 127,60 USD düştü. Ortalama R² ise 0,00606 ve 0,00754 yükseldi. [Farkları](ekip-v2.md) her katta yuvarlama öncesinde hesapladık. Birincil ölçüt MAE olduğu için α = 1’i seçtik.
- Şehir ile salvage yer değiştirirken Eren’in 31 alanı 1.141–1.944 sütuna karşılık geldi. Şehir, sütun örneklemesinde etkili olabilecek yüksek kategorili bir alandır.
- Takipte kategorik alanlarda null, na, nan, #n/a ve <na> ifadelerini de eksik kabul ettik. Ortak referans puanları aynı kaldı.
- İç aramalarda yalnız A6 ve A8 kazandı. İkisi de denenen en yüksek sütun oranını kullanıyor. Örnek büyüklüğü ve arama uzayı sınırlı. Kazanç tek bir hiperparametreye yüklenemez. Dış ortalama, ayar seçiminin kat içinde yinelendiği süreci ölçüyor.
- ET’de doğrulama eksi eğitim MAE farkı Beytullah için 1.310,58 USD ve Eren için 1.316,23 USD. RF’de farklar 674,71 ve 802,38 USD. ET’nin düşük eğitim hatası aynı ölçüde doğrulamaya yansımadı.

## 4. Önemler ve hata grupları

| Kaynak alan | İlk CART | RF · Beytullah | RF · Eren |
|---|---:|---:|---:|
| Model yılı | %44,70 | %28,37 | %23,31 |
| Motor gücü | %32,61 | %12,31 | %17,61 |
| Kullanım mesafesi | %9,63 | %18,50 | %18,70 |

CART önemleri önceki denetimde ilk planın tarifiyle yalnız eğitimde yeniden kurulan ve aynı 31 alanı seçen ağacın kaydından alındı. RF önemleri imzası eşleşen iki kayıtlı eğitim modelinden alındı. Kaynak alana ait kodlanmış sütunların log hedefteki safsızlık azalması payları toplandı. İlk iki alan CART’ta %77,31 pay taşıyor. Bu değerler nedensel etkiyi ölçmez.

| Kat dışı tahmin | Mil eksik MAE • 1.226 ilan | Mil biliniyor MAE • 118.774 ilan | 50.000 USD üzeri mutlak hata | Kareli hata payı |
|---|---:|---:|---:|---:|
| CART | 8.369,16 | 2.473,22 | 230 | %83,08 |
| Beytullah RF | 7.457,51 | 1.953,74 | 155 | %87,27 |
| Eren RF | 7.216,37 | 1.945,33 | 150 | %87,53 |

Bu grupların araç bileşimi farklı olabilir. İkinci kat ilanların %20’sini içeriyor. RF’nin toplam kareli hatasının Beytullah’ta %55,77’si, Eren’de %55,76’sı bu katta. Eren’in beş kat RMSE’sinin ortalaması 7.995,16 USD. Tüm katların kareli hatalarını toplayıp 120.000’e böldükten sonra karekök aldığımızda birleşik RMSE 8.866,52 USD oluyor. Ortalama parasal hatayı yorumlamak için MAE, uç hatalar için RMSE ve değişimi açıklama düzeyi için R² birlikte kullanıldı.

## 5. Sızıntı ve kapsam

Kimlikler, fiyat avantajı, açıklama ve ilanda kalma süresi girdi yapılmadı. Ön profil 35 adayın belirlenmesinde etkili oldu. Geçmişteki bu kararın ardından dokuz yüksek eksikli alan beş dış eğitim parçasında tekrar incelendi. [Ön eleme kanıtı](on-eleme.json) bu aşamadaki en küçük ve en büyük oranları verir. En düşük oran %88,05, eşik %50. Bu kontrol geriye dönüktür. 66 alanın tümünün kat içinde seçildiği söylenemez.

Önceki eğitim denetiminde satıcısı bilinen 119.993 ilanın 113.501’inde (%94,59) aynı satıcı ilgili eğitim katında da bulunuyordu. Bu örtüşme, yeni satıcıya genellemenin ayrıca sınanması gerektiğini gösterir. Ön eleme ve satıcı sayımları önceki denetim kaydından derlendi. Ham kaynak tekrar taranmadı.

## 6. Seçimlerin yorumu

Öneride CART derinliğini doğrulamada seçmeyi planlamıştık. Ortak deneyde en çok 24 düzey ve yaprakta en az 10 örnek kullandık. Bu sınırların en iyi değerler olduğunu gösteren bir arama yapmadık.

Referans model dışındaki modelleri log(1 + fiyat) ile eğittik ve tahminleri düzeltme yapmadan dolara çevirdik. Bu tahminler ortalamadan çok medyana yakın olabilir. Ortalama fiyatı düşük tahmin etme riski RMSE ve R² değerlerini etkileyebilir.

İlk Ridge’de α seçimi ve seçilen ayarı değerlendirme aynı katlarda yapıldı. Bu durum doğrulama hatasını iyimser gösterebilir. 30 ve 31 kaynak alan, en az 30 aday hedefiyle uyumlu tasarım tercihleridir. Alt küme boyutunu optimize etmedik. Ağaç önemine göre seçimde derinlik 14, yaprak alt sınırı 12, sütun oranı 0,035, ağaç sayısı 16 ve tohum 42 idi. Bu seçici, fiyat tahmini için ayarlanan ET’den ayrıdır.

Beytullah’ın tam eğitimdeki son RF aramasında A6 ve A8’in iç MAE değerleri 2.484,1521 ve 2.484,1581 USD oldu. Bir sentten küçük fark tek bölmede güçlü bir üstünlük göstermez. Eren’in defterinde [CART grupları](cart-artik.json) kullanılarak fiyat yükseldikçe orta %50’nin genişlediği gösterildi.
