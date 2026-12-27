# Veri sözlüğü

Her satır bir ABD araç ilanını temsil eder. `price` hedefi, USD cinsinden ilan fiyatıdır. Örneklem, `is_new` alanı ikinci el olarak işaretlenen ilanlardan seçilir.

| Tür | Girdiler | Hazırlık |
| --- | --- | --- |
| Sayısal (8) | `mileage`, `year`, `engine_displacement`, `city_fuel_economy`, `highway_fuel_economy`, `horsepower`, `owner_count`, `seller_rating` | Mil, model yılı, motor hacmi, MPG, beygir gücü, sahip sayısı ve satıcı puanı sayıya çevrilir. |
| Birimli sayısal (9) | `back_legroom`, `front_legroom`, `fuel_tank_volume`, `height`, `length`, `width`, `wheelbase`, `maximum_seating`, `torque` | Ölçüler inç, depo galon, koltuk adet ve tork lb-ft olarak ayrıştırılır. |
| Kategorik (11) | `make_name`, `model_name`, `body_type`, `fuel_type`, `wheel_system`, `transmission`, `engine_cylinders`, `city`, `listing_color`, `interior_color`, `trim_name` | Yazım boşlukları ve büyük/küçük harf farkı düzeltilir. Nadir değerlerin grubu her eğitim katında öğrenilir. |
| İkili (7) | `fleet`, `frame_damaged`, `has_accidents`, `isCab`, `salvage`, `theft_title`, `franchise_dealer` | Doğru, yanlış ve eksik durumları korunur. |

| Çıkarılan alanlar | Gerekçe |
| --- | --- |
| `vin`, `listing_id`, `sp_id`, `sp_name`, `trimId` | Kimlik alanları. VIN gruplamada, ilan kimliği tekrar kontrolünde kullanılır. |
| `savings_amount`, `daysonmarket`, `listed_date` | İndirim ilan fiyatını açığa çıkarabilir. Tarih ve ilanda kalma süresi, envanterin toplandığı döneme ilişkin bilgi taşır. |
| `description`, `main_picture_url`, `major_options` | Serbest metin ve bağlantılar. Açıklama fiyat içerebilir. |
| `bed`, `bed_height`, `bed_length`, `cabin`, `combine_fuel_economy`, `is_certified`, `vehicle_damage_category`, `is_cpo`, `is_oemcpo` | Ön profilde ikinci el kayıtlarının çoğunda ya da tamamında eksik. |
| `engine_type`, `exterior_color`, `power`, `transmission_display`, `wheel_system_display` | Benzer bilgiyi taşıyan motor, renk ve aktarma alanlarının standart biçimleri kullanılır. |
| `dealer_zip`, `latitude`, `longitude`, `franchise_make` | Konum şehirle, bayi statüsü bayilik göstergesiyle temsil edilir. |
| `is_new`, `price` | İkinci el filtresi ve hedef değişken. |

Bu kuralların ardından eksik oranına göre seçim, değer doldurma, kodlama ve ölçekleme her katın eğitim bölümünde ayrı öğrenilir.

## 66 sütundan 35 girdiye geçiş

| Eleme veya tutma kararı | Sütun sayısı |
| --- | ---: |
| Ham CSV | 66 |
| Kimlik alanları | −5 |
| İndirim, kayıt süresi ve ilan tarihi | −3 |
| Serbest metin ve bağlantılar | −3 |
| Çoğunlukla veya tamamen eksik alanlar | −9 |
| Aynı veya benzer bilgiyi taşıyan alanlar | −5 |
| İlave konum ve bayi alanları | −4 |
| İkinci el filtresi ve hedef fiyat | −2 |
| Nihai model girdileri | **35** |

Nihai 35 girdi 17 sayısal, 11 kategorik ve 7 ikili alandan oluşur. Kategoriler kodlandığında oluşan matris sütunları bu sayıya dahil değildir. 35 girdi beş eğitim katının tamamında %50 eksik oranı sınırını karşıladı.

İlk konuşulan çalışma büyüklüğü yaklaşık 200.000 ilandı. Teslim edilen öneri 100.000–200.000 aralığını açık bıraktı. Uygulamada 150.000 kayıt, bu aralıkta kalırken 120.000 eğitim ve 30.000 test kaydı sağlayan bir çalışma büyüklüğü olarak seçildi. Kasa tipi kotaları, önceki 180.000 kayıt ayrıldıktan sonra kalan 1.348.979 benzersiz ikinci el ilandan hesaplandı. 200.000 satırın model performansı ayrıca ölçülmedi.

`listed_date` ham veride ilan açılış tarihidir. İlk incelemede bu tarihle `daysonmarket` toplamının çoğunlukla aynı Eylül 2020 toplama günlerine yaklaştığı görüldü. Tarih bu veri setinde ilanda kalma süresine ve toplama dönemine vekil olabildiği için çıkarıldı. Önerideki tarih girdisinin yerine sayısal tork ve araç geçmişi alanlarıyla toplam 35 aday tutuldu.
