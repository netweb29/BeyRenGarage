# 66 değişkenin veri sözlüğü

Eylül 2020’de CarGurus’tan derlenen ABD araç ilanlarında her satır bir ilanı gösterir [1]. 3.000.040 ham ilanın 1.529.003’ü ikinci el. Aşağıdaki oranlar sadece ortak katmanlı ayrımın 120.000 eğitim ilanında, doldurma ve birim dönüşümünden önce ölçüldü. İlan fiyatının aralığı 250–2.175.000 USD ve medyanı 19.495 USD. Fiyat gerçekleşmiş satışı göstermez.

Tür sütununda ölçümlerin birimler ayrıştırıldıktan sonraki anlamı verildi. Boş alanlar ile `--`, `none`, `unknown`, `n/a`, `null`, `na`, `nan`, `#n/a`, `<na>` eksik sayıldı. Bir alanın eksiksiz olması onu model girdisi yapmaz. İndirim ve açıklama fiyatı açığa çıkarabilir. İki kimlik alanı yalnızca veri ayrımı ve tekrar denetiminde saklanır.

| Alan | Açıklama | Tür | Birim veya kategori örneği | Eksik (%) | Rol ve gerekçe |
|---|---|---|---|---:|---|
| `vin` | Araç şasi numarası | Kategorik | VIN kodu | 0,000 | Kimlik, yalnız gruplama |
| `back_legroom` | Arka diz mesafesi | Sayısal | inç | 6,909 | Öznitelik |
| `bed` | Pikap yük kasası türü | Kategorik | kasa türü | 98,845 | Dışarıda · Yüksek eksiklik |
| `bed_height` | Yük kasası yüksekliği | Sayısal | inç | 100,000 | Dışarıda · Tamamen boş |
| `bed_length` | Yük kasası uzunluğu | Sayısal | inç | 88,168 | Dışarıda · Yüksek eksiklik |
| `body_type` | Kasa tipi | Kategorik | Sedan, Coupe, SUV / Crossover vb. | 0,113 | Öznitelik |
| `cabin` | Pikap kabin düzeni | Kategorik | kabin tipi | 97,482 | Dışarıda · Yüksek eksiklik |
| `city` | Satıcının şehri | Kategorik | şehir adı | 0,000 | Öznitelik |
| `city_fuel_economy` | Şehir içi yakıt ekonomisi | Sayısal | mil/galon | 15,746 | Öznitelik |
| `combine_fuel_economy` | Karma yakıt ekonomisi | Sayısal | mil/galon | 100,000 | Dışarıda · Tamamen boş |
| `daysonmarket` | İlanın yayında kaldığı süre | Sayısal | gün | 0,000 | Dışarıda · İlan başlangıcında bilinmez |
| `dealer_zip` | Satıcı posta kodu | Kategorik | ABD posta kodu | 0,000 | Dışarıda · Konum için şehir tutuldu |
| `description` | Serbest ilan açıklaması | Metin | metin | 1,845 | Dışarıda · Sızıntı riski, fiyat yazabilir |
| `engine_cylinders` | Silindir sayısı ve düzeni | Kategorik | I4, V6, V8 vb. | 2,522 | Öznitelik |
| `engine_displacement` | Motor hacmi | Sayısal | cm³ | 3,948 | Öznitelik |
| `engine_type` | Motor tanımı | Kategorik | motor tipi | 2,522 | Dışarıda · Silindir bilgisiyle örtüşür |
| `exterior_color` | Dış rengin ayrıntılı adı | Kategorik | renk adı | 2,340 | Dışarıda · Standart renk tutuldu |
| `fleet` | Filo kullanımı | İkili | True / False | 0,143 | Öznitelik |
| `frame_damaged` | Şasi hasarı bildirimi | İkili | True / False | 0,143 | Öznitelik |
| `franchise_dealer` | Marka bayisi | İkili | True / False | 0,000 | Öznitelik |
| `franchise_make` | Bayinin markası | Kategorik | marka adı | 37,222 | Dışarıda · Bayi göstergesi kullanıldı |
| `front_legroom` | Ön diz mesafesi | Sayısal | inç | 4,838 | Öznitelik |
| `fuel_tank_volume` | Yakıt deposu kapasitesi | Sayısal | ABD galonu | 4,247 | Öznitelik |
| `fuel_type` | Yakıt türü | Kategorik | benzin, dizel, elektrik vb. | 2,081 | Öznitelik |
| `has_accidents` | Kaza kaydı | İkili | True / False | 0,143 | Öznitelik |
| `height` | Yükseklik | Sayısal | inç | 4,192 | Öznitelik |
| `highway_fuel_economy` | Otoyol yakıt ekonomisi | Sayısal | mil/galon | 15,746 | Öznitelik |
| `horsepower` | Motor gücü | Sayısal | hp | 3,948 | Öznitelik |
| `interior_color` | İç renk | Kategorik | renk adı | 15,809 | Öznitelik |
| `isCab` | Taksi olarak kullanım | İkili | True / False | 0,143 | Öznitelik |
| `is_certified` | Sertifika bilgisi | İkili | True / False | 100,000 | Dışarıda · Tamamen boş |
| `is_cpo` | Sertifikalı ikinci el statüsü | İkili | True / False | 88,078 | Dışarıda · Yüksek eksiklik |
| `is_new` | Yeni araç göstergesi | İkili | True / False | 0,000 | Dışarıda · Sadece ikinci el filtresi |
| `is_oemcpo` | Üretici onaylı ikinci el | İkili | True / False | 91,169 | Dışarıda · Yüksek eksiklik |
| `latitude` | Satıcı enlemi | Sayısal | derece | 0,000 | Dışarıda · Konum için şehir tutuldu |
| `length` | Uzunluk | Sayısal | inç | 4,190 | Öznitelik |
| `listed_date` | İlanın yayın tarihi | Tarih | yıl-ay-gün | 0,000 | Dışarıda · Toplama dönemine özgü |
| `listing_color` | Standart dış renk | Kategorik | BLACK, WHITE vb. | 10,902 | Öznitelik |
| `listing_id` | İlan numarası | Kategorik | ilan kodu | 0,000 | Kimlik, tekrar denetimi |
| `longitude` | Satıcı boylamı | Sayısal | derece | 0,000 | Dışarıda · Konum için şehir tutuldu |
| `main_picture_url` | Ana görselin adresi | Metin | URL | 8,453 | Dışarıda · Bağlantı |
| `major_options` | Öne çıkan donanım listesi | Metin | metin listesi | 4,394 | Dışarıda · Yapılandırılmamış liste |
| `make_name` | Araç markası | Kategorik | Ford, Toyota vb. | 0,000 | Öznitelik |
| `maximum_seating` | Koltuk kapasitesi | Sayısal | kişi | 4,192 | Öznitelik |
| `mileage` | Sayaçtaki kullanım mesafesi | Sayısal | mil | 1,022 | Öznitelik |
| `model_name` | Model adı | Kategorik | F-150, Corolla vb. | 0,000 | Öznitelik |
| `owner_count` | Sahip sayısı | Sayısal | adet | 3,154 | Öznitelik |
| `power` | Güç ve devir açıklaması | Metin | hp ve dev/dk | 10,279 | Dışarıda · Motor gücüyle örtüşür |
| `price` | İlan fiyatı | Sayısal | USD | 0,000 | Hedef |
| `salvage` | Ağır hasar tescili | İkili | True / False | 0,143 | Öznitelik |
| `savings_amount` | Platformun hesapladığı fiyat avantajı | Sayısal | USD | 0,000 | Dışarıda · Sızıntı riski, fiyat farkı |
| `seller_rating` | Satıcı puanı | Sayısal | puan | 1,751 | Öznitelik |
| `sp_id` | Satıcı numarası | Kategorik | satıcı kodu | 0,006 | Kimlik, kullanılmadı |
| `sp_name` | Satıcı adı | Metin | ad | 0,000 | Kimlik, kullanılmadı |
| `theft_title` | Hırsızlıkla ilişkili tescil | İkili | True / False | 0,143 | Öznitelik |
| `torque` | Motor torku | Sayısal | lb-ft | 12,020 | Öznitelik |
| `transmission` | Şanzıman kodu | Kategorik | A, M, CVT vb. | 1,704 | Öznitelik |
| `transmission_display` | Şanzıman açıklaması | Metin | vites metni | 1,704 | Dışarıda · Şanzıman koduyla örtüşür |
| `trimId` | Donanım paketi kimliği | Kategorik | paket kodu | 2,715 | Kimlik, kullanılmadı |
| `trim_name` | Donanım paketi | Kategorik | LE, XLT vb. | 2,742 | Öznitelik |
| `vehicle_damage_category` | Hasar kategorisi | Kategorik | hasar türü | 100,000 | Dışarıda · Tamamen boş |
| `wheel_system` | Çekiş kodu | Kategorik | FWD, AWD, RWD vb. | 3,161 | Öznitelik |
| `wheel_system_display` | Çekiş açıklaması | Metin | çekiş metni | 3,161 | Dışarıda · Çekiş koduyla örtüşür |
| `wheelbase` | Dingil mesafesi | Sayısal | inç | 4,190 | Öznitelik |
| `width` | Genişlik | Sayısal | inç | 4,192 | Öznitelik |
| `year` | Model yılı | Sayısal | yıl | 0,000 | Öznitelik |

[Ham sayımlar](train_schema.json) · [Dönüşüm kuralları](data-dictionary.md)

[1] A. Mital, “US Used Cars Dataset,” Kaggle, 2020. [Çevrimiçi]. Erişim: https://www.kaggle.com/datasets/ananaymital/us-used-cars-dataset. Lisans etiketi *Data files © Original Authors*. [Akademik kullanım açıklaması ve erişim bilgisi](kaynak.md).
