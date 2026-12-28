# Ekip iş bölümü ve katkı beyanı

Projenin toplam iş yükünü eşit paylaştık. Beytullah proje dosyalarını ve teslim paketini hazırladı. Sunumda her birimiz kendi çalışmamızı anlatıyoruz.

| Üye | Pay | Teknik sorumluluk ve teslim kanıtı | Rapor, teknik teslim ve sunum |
|---|---:|---|---|
| Beytullah Daldaban | %50 | Veri hazırlığı ve sözlük, Pearson ile 30 alan, OLS ve Ridge karşılaştırması, filtre maliyeti, ilk defterin RF ve ET yorumları | Problem ve veri, EDA, hazırlık ve doğrusal modeller. Kaynakça kontrolü, proje dosyalarının düzenlenmesi ve teknik teslim için ZIP paketinin hazırlanması. Sunumun ilk bölümü |
| Nevzat Eren Tuğ | %50 | Ağaç önemi ile 31 alan, CART ve Ridge karşılaştırması, seçim kararlılığı, ikinci defterin RF ve ET yorumları, hata grupları | Deney protokolü, model karşılaştırması, hata analizi ve sınırlılıklar. Sonuç tablosunun kontrolü ve sunumun ikinci bölümü |

## Ortak sorumluluklar

Beytullah Daldaban veri hazırlığı, Pearson filtresi ve doğrusal modellerden sorumludur. Nevzat Eren Tuğ ağaç tabanlı seçim, regresyon ağacı ve hata incelemesinden sorumludur. İki üye ortak veri ayrımı, katlar, RF ve ET karşılaştırmaları ve sonuçların çapraz kontrolünde eşit sorumluluk paylaşır.

## Ortak çalışma ve araç desteği

Ortak veri işleme ve deney kodu iki defterde de kullanılır. Defterdeki üye adı, ortak kodun tamamının tek kişi tarafından yazıldığını göstermez.

Final dosyaları 27 Aralık 2026’da Beytullah’ın GitHub hesabından toplu yüklendi. Commit sayısı iş bölümünü göstermez.

## Defterlerdeki bireysel incelemeler

| Bölüm | Beytullah Daldaban · 1. defter | Nevzat Eren Tuğ · 2. defter |
|---|---|---|
| 7, hücre 32 | Aynı α ile Pearson sonrası sütun sayısı ve Ridge MAE maliyeti | Beş katın seçim kesişimi ve şehir alanının boyuta etkisi |
| 8, hücre 37 | Mil bilgisine göre Pearson tabanlı adayların hataları | CART ve ağaç seçimiyle kurulan ormanların hata grupları |
| 8, hücre 39 | Son RF iç aramasında A6 ve A8 farkı | CART artıklarının altı fiyat aralığında dağılımı |

Hücre numaraları metin hücreleri dahil dosya sırasını gösterir. Bu eşleştirme çalışmaların kapsamını belgeler. Her iki defterde de 15. hücre kişisel alan seçimini, 17. hücre model tanımlarını içerir.
