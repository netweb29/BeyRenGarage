# BeyRenGarage • FET445

**Araç ve ilan özelliklerinden ikinci el bir aracın ilan fiyatını ne kadar doğru tahmin edebiliriz?** Eylül 2020 ABD CarGurus envanterindeki fiyatlar USD cinsinden ilan fiyatlarıdır. Birincil ölçüt MAE. Başarı hedefi, eğitim verisindeki ortalama fiyatı kullanan referans modele göre en az %20 daha düşük MAE.

| Deney | Seçilen yöntem | Beş kat MAE ± ss | İlk test MAE |
|---|---|---:|---:|
| İlk ortak deney | CART • 31 alan | 2.533,45 ± 64,89 | 2.602,27 |
| Eğitimde takip • Beytullah | RF • 30 alan | 2.009,97 ± 60,99 | — |
| Eğitimde takip • Eren | RF • 31 alan | 1.999,19 ± 65,91 | — |

İlk CART’ın test MAE’si referans modele göre %75,07 daha düşüktü. İlk test tamamlandıktan sonra RF ve ET araması yalnız eğitim katlarında genişletildi. Yeni adaylar bağımsız testten geçirilmedi. [İlk plan](docs/nihai_plan.json) ve [toplu sonuç](docs/nihai_sonuc.json) sabittir.

## Rapor ve sunum

[Proje raporu, PDF](docs/BeytullahDaldaban_23040101030_BeyRenGarage_FET445_ProjectReport.pdf) · [Proje önerisi, PDF](docs/BeytullahDaldaban_23040101030_BeyRenGarage_FET445_ProjectOutline.pdf) · [Sunum videosu, MP4](BeytullahDaldaban_23040101030_BeyRenGarage_FET445_Presentation.mp4) · [Deney tablosu](docs/ekip-v2.md) · [İki üyenin sorumlulukları](docs/katki.md)

İlk Ridge için α seçimi ve hata hesabında aynı beş kat kullanıldı. Bu durum doğrulama hatasında iyimserliğe yol açabilir. Aday havuzu ilk profilden etkilendi. Kat içindeki yüzde 50 eksiklik denetimi kalan 35 aday için geçerlidir. İlk test sonrasındaki keşifsel analizi raporun 9.1.2 bölümünde ayrı değerlendirdik.

## Çalışma dosyaları

- [Beytullah Daldaban • Pearson seçimi ve Ridge hatası](notebooks/BeytullahDaldaban_23040101030_BeyRenGarage_FET445_1.ipynb)
- [Nevzat Eren Tuğ • Ağaç önemi ve seçim kararlılığı](notebooks/NevzatErenTug_23040101022_BeyRenGarage_FET445_2.ipynb)
- [Bulgular ve sınırlar](docs/rapor-notlari.md) · [Şekil 7 için altı fiyat grubu](docs/cart-artik.json)
- [Kaynak ve akademik kullanım](docs/kaynak.md) · [66 alanın sözlüğü](docs/degiskenler-66.md) · [Ortak ayrım](docs/bolme.json)
- [Defter kılavuzu](notebooks/KILAVUZ.md) · [Doğrulama kapsamı](docs/dogrulama-v2.md)

## Defterleri nasıl çalıştırırım?

İki defter de tek başına çalışır. İlk kod hücresindeki `EGITIMI_YENIDEN_CALISTIR = False` ayarıyla Kaggle’dan veri indirmeniz gerekmez. Hücreler rapordaki hata toplamlarını okur, MAE, RMSE ve R² değerlerini hesaplar ve grafikleri çizer. İlk test puanlarını [kayıtlı özetten](docs/nihai_sonuc.json) gösteririz.

| Defterdeki bölüm | Nereden bakabilirim? |
|---|---|
| 2–3 | Fiyat, kullanım mesafesi, kasa tipi ve eksik değerler |
| 4 | Her üyenin kendi `AlanSecimi` sınıfı, modelleri ve Ridge araması |
| 5.1 | 12.000 eğitim ve 3.000 doğrulama ilanıyla RF ve ET için sekizer ayar |
| 5.2–5.3 | Beş dış katta eğitim, aday seçimi ve eski sonuçlarla karşılaştırma |
| 5.4–6 | Kayıtlı hata toplamlarından puan hesabı ve iç arama sonuçları |
| 7–8 | Beytullah’ın sütun ve hata karşılaştırması, Eren’in seçim kararlılığı ve artık analizi |
| 9 | İlk deney ve takip deneyinin sonuçları, süreler ve kısa yorum |

### 1. Kayıtlı sonuçları kontrol etme

Windows’ta PowerShell’i proje klasöründe açın. Python 3.11 kullandık. İlk iki komut kurulumu yapar. Defterleri tarayıcıda açmak için [Jupyter kılavuzunu](notebooks/KILAVUZ.md) izleyebilirsiniz.

```powershell
py -3.11 -m venv .venv-beyren
.\.venv-beyren\Scripts\python.exe -m pip install -r requirements.txt
.\.venv-beyren\Scripts\python.exe calistir.py
.\.venv-beyren\Scripts\python.exe ekip_v2.py
.\.venv-beyren\Scripts\python.exe dogrula_v2.py
```

[calistir.py](calistir.py) iki defteri ayrı çekirdeklerde çalıştırır ve çıktılarını kaydeder. Eğitim seçeneği açıksa durur. [ekip_v2.py](ekip_v2.py) ekip tablosunu yeniler. [dogrula_v2.py](dogrula_v2.py) kayıtlı 70 model-kat sonucundaki 210 ölçüyü, 20 iç seçimi ve iki son tabloyu kontrol eder. Bu işlemler modeli yeniden eğitmez. Rapor PDF’si ve deney kayıtları aynı kalır.

### 2. Eğitimi Jupyter’da tekrarlama

Bu bölüm isteğe bağlıdır. Teslim klasöründe ham veriyi ve satır tahminlerini paylaşmadık. Eğitim için `data/ortak/train.parquet` ve `data/ortak/split.json` gerekir.

1. Bu dosyalar zaten varsa doğrudan 3. adıma geçin. İlk kez hazırlıyorsanız ayrı bir proje kopyasında [Kaggle sürüm 1](https://www.kaggle.com/datasets/ananaymital/us-used-cars-dataset) CSV’sini indirin. Sıkıştırılmış dosyayı açın. CSV’yi sıralamayın veya Excel’de yeniden kaydetmeyin.
2. Aşağıdaki örnekte CSV yolunu kendi dosyanızın yoluyla değiştirin. [egitim_hazirla.py](egitim_hazirla.py) özgün örnekleme kurallarını kullanır. Yalnız 120.000 eğitim satırını ve ayrım özetini kaydeder. Mevcut `data/ortak` klasörünün üzerine yazmaz. Arşivdeki şemayı değiştirmeden içeriğini kontrol eder.
3. [Jupyter kılavuzundaki](notebooks/KILAVUZ.md) adımlarla istediğiniz defteri açın. İlk kod hücresini `EGITIMI_YENIDEN_CALISTIR = True` yapın, çekirdeği yeniden başlatıp tüm hücreleri çalıştırın.
4. Bölüm 4.2’de ilk Ridge aramasını, 5.3’te takip deneyinin yeni ortalamalarını, kayıtlı puanlarla farkları ve seçilen modeli görebilirsiniz. Bölüm 9’daki tabloda “Bu çalıştırma” yeni ölçüleri, “İlk plan” kayıtlı sonuçları gösterir. Yeni model ve kat tahminleri yalnız çekirdek belleğinde tutulur. Defteri teslim haline döndürmek için seçeneği kapatıp çekirdeği yeniden başlatın ve hücreleri tekrar çalıştırın.

```powershell
.\.venv-beyren\Scripts\python.exe egitim_hazirla.py "C:\veri\used_cars_data.csv"
```

Örneklem tohumu 445, ayrım ve beş dış kat tohumu 42. İç örneklemde 445 + kat, iç ayrımda 42 + kat kullanılır. Son adayın ayarı için kat numarası 0’dır. İlk deneydeki CART’ın derinliği 24, yaprak alt sınırı 10 olarak sabitti. Aynı beş katta seçilen Ridge α değeri için hata tahmini iyimser olabilir. İlk deneyde 35 alanlı Ridge, Beytullah’ın 30 alanlı Ridge’inden 24,36 USD daha düşük MAE verdi. Tam Ridge iki üyenin ortak referansıydı.

### 3. Deney betikleri

Aşağıdaki komutlar yalnız eğitim dosyaları hazır olan ayrı bir araştırma kopyası içindir. İlk üç satır ilk deneyin adaylarını, son satır ise takip deneyini yeniden eğitir. Defterdeki eğitimden farklı olarak yerel dosyalar oluştururlar. İlk deneyden kalan üye kayıtları varsa `run_member.py` aynı adları kullanacağı için bu komutları o klasörde çalıştırmayın.

```powershell
.\.venv-beyren\Scripts\python.exe run_member.py beytullah
.\.venv-beyren\Scripts\python.exe run_member.py eren
.\.venv-beyren\Scripts\python.exe ilk_egitim_plani.py
.\.venv-beyren\Scripts\python.exe egitimi_yinele.py --egit
```

Takip deneyini eski puanlara başvurmadan tekrarlamak için son komutun yerine `.\.venv-beyren\Scripts\python.exe egitimi_yinele.py --egit --bagimsiz` kullanabilirsiniz. Bu seçenek `data/ortak` içindeki iki eğitim dosyasını kullanır. Eğitim dosyasının ve katların imzalarını `docs/train_schema.json` ve `docs/bolme.json` ile denetler. Sonuçları `data/gelistirme_v2` altına yazar. İki seçenek de aynı çıktı klasörünü kullandığı için bir kopyada yalnız birini çalıştırın. Defterler, raporla karşılaştırma yapabilmek için kayıtlı puanlara ihtiyaç duyar.

- [modelleme.py](modelleme.py), [run_member.py](run_member.py) ve [cv_results.py](cv_results.py) ilk deneydeki çapraz doğrulama katlarını, Ridge için parametre aramasını ve Random Forest ile Extra Trees modellerinin ayarlarını içerir. [ilk_egitim_plani.py](ilk_egitim_plani.py) eğitim kararını `data/ilk_plan_provasi` altında tutar.
- [gelistirme.py](gelistirme.py) takip deneyini yürütür. [egitimi_yinele.py](egitimi_yinele.py) sonuçları `data/gelistirme_v2` altında tutar ve dış puanları arşivle karşılaştırır. Aynı dizin varsa işlemi başlatmaz.
- [experiment.py](experiment.py) ve [audit.py](audit.py) eski pilot çalışmaya aittir. Alan tanımlarını, dönüşümleri ve ölçü hesaplarını bu dosyalardan alıyoruz. Kendi komut satırı girişleri farklı bir veri ayrımına ve test işlemlerine aittir. Bu iki dosyayı doğrudan çalıştırmayın.
- [ortak_ayrim.py](ortak_ayrim.py) ilk ayrımı yapan özgün koddur. Yeni kopyada yalnız eğitim dosyalarını hazırlamak için 2. bölümdeki komutu kullanın.
- `dogrula_v2.py --sonuclar` yalnız özgün yerel eğitim kayıtlarıyla çalışan ek kontroldür. İlk üretimdeki zamanlar, tahminler ve model dosyalarının imzaları da karşılaştırılır. Yeni çalıştırmada sürelerin ve tüm dosya imzalarının birebir aynı olması beklenmez.

[Kaynak kodların ve verinin sürümlerini](docs/nihai_plan.json) kontrol ediyoruz. Eğitim dosyası imzası farklı çıkarsa CSV sırasını, Python sürümünü ve bağımlılıkları kontrol edin. Python’u `-O` ile çalıştırmayın. Yukarıdaki adımlarda ilk test puanları yeniden hesaplanmaz.

### 4. İlk testin kaynak kodu

İlk testin nasıl hesaplandığını incelemek için [planı sabitleyen kodu](docs/ilk_deney/nihai_sabitle.py), [kontrolleri](docs/ilk_deney/nihai_kontrol.py) ve [puan hesabını](docs/ilk_deney/nihai_degerlendirme.py) iki çalışma yedeğinden karşılaştırarak aldık. Üç dosya iki yedekte de aynı. İlk plan yedi eğitim betiğinin imzasını içeriyor. Bu üç dosyanın o günkü sürümünü ise plan üzerinden doğrulayamıyoruz.

Defterler bu kodu çağırmaz. Kayıtlı sonuçları incelemek için 1. bölüm yeterli. **Teslim kopyasında testi tekrarlamayın.** Özgün modeller, satır tahminleri ve ayrılmış satır indeksleri ZIP’te yok.

Bağımsız bir araştırma kopyasında eski klasör düzeni şöyle kurulur.

1. Boş bir klasöre plandaki yedi Python dosyasını, `ilk_egitim_plani.py` dosyasını ve `docs/ilk_deney` içindeki üç betiği yan yana koyun. Altına `docs/bolme.json` dosyasını aynı göreli yolla kopyalayın. İlk planı ve sonuçları taşımayın. 1. bölümdeki Python ortamını kullanın.
2. Bu kopyada özgün CSV ile `ortak_ayrim.py <CSV>` çalıştırılır. Bu betik ayrıca ayrılmış satırların indekslerini kaydeder. Ardından 3. bölümün ilk üç komutu çalıştırılır.
3. `data/ilk_plan_provasi` içindeki `secim.json`, `model_imzalari.json`, `kukla.joblib`, `beytullah/aday.joblib` ve `eren/aday.joblib` dosyalarını alt dizinleri koruyarak `data/ortak_sonuclar` içine kopyalayın. Mevcut dosyaların üzerine yazmayın.
4. `nihai_sabitle.py` seçimleri doğrular, yeni planı ve `data/nihai_hazirlik` dizinini oluşturur. `nihai_degerlendirme.py prova` eğitim kayıtlarını denetler. Bir kontrol başarısız olursa işlemi durdurun.

İlk deneyde ayrı onay gerektiren `nihai` adımı tek kullanımlık dizini oluşturduktan sonra ayrılmış ilanları okur ve puanları `data/ortak/nihai_tek_sefer/sonuc.json` içine yazar. Teslimdeki [toplu sonuç](docs/nihai_sonuc.json) ilk plana aittir. Aynı ayrımı tekrar kullanmak yeni bir bağımsız test sağlamaz.
