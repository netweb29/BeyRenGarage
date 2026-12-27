# BeyRenGarage • Ekip karşılaştırması

**İlk plan.** CART birincil ölçüt MAE ile önceden seçildi. Testte 2.602,27 USD ile kukla hatasını %75,07 azalttı. Ridge kareli hata ölçütlerinde daha iyi sonuç verdi.

**Takip deneyi.** En düşük ortalama dış MAE Eren’in RF modelinde. Aynı dış katlar yeniden kullanıldı. Bu modeller için yeni test skoru yok. Yıldızlar dönem içi ölçüt liderleridir.

| Deney | Üye | Model | Seçim | MAE ↓ | RMSE ↓ | R² ↑ | Eğitim MAE | Hazırlık | Uyum¹ | Arama | İlk test MAE / RMSE / R² |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| İlk plan | Beytullah Daldaban | Dummy | Yok (0) | 10.236,14 ± 121,40 | 17.592,69 ± 2.384,42 | -0,000050 ± 0,000059 | 10.235,99 | — | 0,001 | — | 10.437,01 / 23.302,84 / -0,000103 |
| İlk plan | Beytullah Daldaban | Tam Ridge | Tümü (35) | 2.679,69 ± 69,02 | 9.416,68 ± 3.813,26 | 0,7137 ± 0,1586 | 2.616,91 | — | 9,268 | — | — |
| İlk plan | Beytullah Daldaban | Ridge α=1 | Pearson (30) | 2.704,05 ± 69,21 | 9.378,07 ± 3.861,51 | 0,7157 ± 0,1613 | 2.663,05 | — | 9,457 | — | 2.757,00 / ★ 16.880,55 / ★ 0,475193 |
| İlk plan | Beytullah Daldaban | OLS | Pearson (30) | 2.704,52 ± 70,90 | 9.403,37 ± 3.866,89 | 0,7142 ± 0,1620 | 2.662,73 | — | 9,494 | — | — |
| İlk plan | Beytullah Daldaban | RF | Pearson (30) | 2.771,74 ± 106,47 | 9.939,39 ± 3.831,17 | 0,6826 ± 0,1576 | 2.589,68 | — | 18,101 | — | — |
| İlk plan | Beytullah Daldaban | ET | Pearson (30) | 3.993,98 ± 125,52 | 11.091,20 ± 3.523,88 | 0,6077 ± 0,1411 | 3.823,65 | — | 17,067 | — | — |
| İlk plan | Nevzat Eren Tuğ | Dummy | Yok (0) | 10.236,14 ± 121,40 | 17.592,69 ± 2.384,42 | -0,000050 ± 0,000059 | 10.235,99 | — | 0,001 | — | 10.437,01 / 23.302,84 / -0,000103 |
| İlk plan | Nevzat Eren Tuğ | Tam Ridge | Tümü (35) | 2.679,69 ± 69,02 | 9.416,68 ± 3.813,26 | 0,7137 ± 0,1586 | 2.616,91 | — | 9,157 | — | — |
| İlk plan | Nevzat Eren Tuğ | Ridge α=1 | Ağaç (31) | 2.701,64 ± 66,26 | 9.433,02 ± 3.811,80 | 0,7128 ± 0,1586 | 2.647,45 | — | 9,843 | — | — |
| İlk plan | Nevzat Eren Tuğ | CART | Ağaç (31) | ★ 2.533,45 ± 64,89 | ★ 8.740,71 ± 3.972,09 | ★ 0,7508 ± 0,1602 | 2.002,20 | — | 22,416 | — | ★ 2.602,27 / 17.006,99 / 0,467301 |
| İlk plan | Nevzat Eren Tuğ | RF | Ağaç (31) | 2.761,51 ± 67,50 | 9.990,65 ± 3.736,07 | 0,6797 ± 0,1520 | 2.571,50 | — | 18,908 | — | — |
| İlk plan | Nevzat Eren Tuğ | ET | Ağaç (31) | 4.072,45 ± 94,24 | 11.184,52 ± 3.442,36 | 0,6011 ± 0,1358 | 3.897,38 | — | 18,616 | — | — |
| Yeni ÇD | Beytullah Daldaban | Dummy | Yok (0) | 10.236,14 ± 121,40 | 17.592,69 ± 2.384,42 | -0,000050 ± 0,000059 | 10.235,99 | 0,000 | 0,001 | — | — |
| Yeni ÇD | Beytullah Daldaban | Tam Ridge | Tümü (35) | 2.679,69 ± 69,02 | 9.416,68 ± 3.813,26 | 0,7137 ± 0,1586 | 2.616,91 | 6,261 | 3,699 | — | — |
| Yeni ÇD | Beytullah Daldaban | Ridge α=1 | Pearson (30) | 2.704,05 ± 69,21 | 9.378,07 ± 3.861,51 | 0,7157 ± 0,1613 | 2.663,05 | 6,261 | 3,077 | — | — |
| Yeni ÇD | Beytullah Daldaban | Ridge α=10 | Pearson (30) | 2.716,02 ± 62,65 | 9.276,89 ± 3.831,34 | 0,7218 ± 0,1582 | 2.678,88 | 6,261 | 1,551 | — | — |
| Yeni ÇD | Beytullah Daldaban | OLS | Pearson (30) | 2.704,52 ± 70,90 | 9.403,37 ± 3.866,89 | 0,7142 ± 0,1620 | 2.662,73 | 6,261 | 3,154 | — | — |
| Yeni ÇD | Beytullah Daldaban | RF | Pearson (30) | 2.009,97 ± 60,99 | ★ 7.994,12 ± 4.314,03 | 0,7862 ± 0,1727 | 1.335,27 | 6,261 | 47,738 | 9,18 | — |
| Yeni ÇD | Beytullah Daldaban | ET | Pearson (30) | 2.069,96 ± 31,04 | 8.065,46 ± 4.166,68 | 0,7838 ± 0,1671 | 759,38 | 6,261 | 72,182 | 13,68 | — |
| Yeni ÇD | Nevzat Eren Tuğ | Dummy | Yok (0) | 10.236,14 ± 121,40 | 17.592,69 ± 2.384,42 | -0,000050 ± 0,000059 | 10.235,99 | 0,000 | 0,001 | — | — |
| Yeni ÇD | Nevzat Eren Tuğ | Tam Ridge | Tümü (35) | 2.679,69 ± 69,02 | 9.416,68 ± 3.813,26 | 0,7137 ± 0,1586 | 2.616,91 | 6,722 | 3,334 | — | — |
| Yeni ÇD | Nevzat Eren Tuğ | Ridge α=1 | Ağaç (31) | 2.701,64 ± 66,26 | 9.433,02 ± 3.811,80 | 0,7128 ± 0,1586 | 2.647,45 | 6,722 | 2,783 | — | — |
| Yeni ÇD | Nevzat Eren Tuğ | Ridge α=10 | Ağaç (31) | 2.710,60 ± 61,60 | 9.305,42 ± 3.797,57 | 0,7203 ± 0,1562 | 2.661,80 | 6,722 | 1,354 | — | — |
| Yeni ÇD | Nevzat Eren Tuğ | CART | Ağaç (31) | 2.533,45 ± 64,89 | 8.740,71 ± 3.972,09 | 0,7508 ± 0,1602 | 2.002,20 | 6,722 | 15,696 | — | — |
| Yeni ÇD | Nevzat Eren Tuğ | RF | Ağaç (31) | ★ 1.999,19 ± 65,91 | 7.995,16 ± 4.285,52 | ★ 0,7864 ± 0,1714 | 1.196,80 | 6,722 | 51,384 | 8,17 | — |
| Yeni ÇD | Nevzat Eren Tuğ | ET | Ağaç (31) | 2.063,58 ± 59,62 | 8.166,67 ± 4.122,16 | 0,7793 ± 0,1642 | 747,35 | 6,722 | 69,976 | 12,55 | — |

MAE ve RMSE USD cinsinden. Değerler beş dış katın ortalaması ± örnek standart sapma. Test skorları ilk ölçümün kayıtlı toplamları. Çizgi o ölçümün bulunmadığını gösterir.

¹ Süreler saniye/kat. İlk dönemde uyum sütunu hazırlığı ve model eğitimini kapsar. İlk Ridge aramasının süresi dahil değildir. Takipte uyum yalnız tahminciyi kapsar. Hazırlık paylaşılan dönüşüm ve kişisel seçimdir. Tam Ridge bu seçime ihtiyaç duymasa da ortak maliyet aynı satırda gösterilir. Arama iki ailede ortak iç ön işlemi içerir. Satırları toplamak gerçek süreyi vermez.

## Ridge’de α değerinin etkisi

Her dış katta α = 10 sonucundan α = 1 sonucunu çıkardık. Sonra beş farkı ortaladık. MAE ve RMSE için düşük, R² için yüksek değer daha iyi.

| Üye | Δ MAE (USD) | Δ RMSE (USD) | Δ R² | α = 1 ile MAE daha düşük |
|---|---:|---:|---:|---:|
| Beytullah Daldaban | 11,98 | -101,18 | 0,00606 | 5/5 |
| Nevzat Eren Tuğ | 8,97 | -127,60 | 0,00754 | 4/5 |

İki üyede de α = 10 ile ortalama RMSE düştü ve R² yükseldi. Birincil ölçütümüz MAE olduğu için daha düşük ortalama MAE veren α = 1’i seçtik.

## İç seçim ve hata grupları

### Beytullah Daldaban

- RF seçimleri A6, A6, A8, A6, A6. İlk ÇD ile fark 761,77 USD.
- ET seçimleri A8, A6, A8, A8, A8. İlk ÇD ile fark 1.924,03 USD.

Tam eğitim RF ayarı A6. Medyan mutlak hata 1.212,73 USD. Mil eksik 1226 ilanda MAE 7.457,51 USD, diğerlerinde 1.953,74 USD. 50.000 USD’yi aşan 155 mutlak hata, kareli hatanın %87,27 kadarını oluşturdu.

### Nevzat Eren Tuğ

- RF seçimleri A6, A8, A8, A8, A8. İlk ÇD ile fark 762,32 USD.
- ET seçimleri A6, A8, A8, A8, A8. İlk ÇD ile fark 2.008,86 USD.

Tam eğitim RF ayarı A8. Medyan mutlak hata 1.214,24 USD. Mil eksik 1226 ilanda MAE 7.216,37 USD, diğerlerinde 1.945,33 USD. 50.000 USD’yi aşan 150 mutlak hata, kareli hatanın %87,53 kadarını oluşturdu.

## Yorum sınırları

Her aramada 12.000 iç eğitim ve 3.000 iç doğrulama ilanı vardı. Her iki üyenin ormanları A6 ya da A8 seçti. İkisi de denenen en yüksek sütun oranını kullanır. Bu tasarım tek bir parametrenin etkisini ayırmaz. Seçim sonrasında en düşük MAE iyimser olabilir. [Rapor notları](rapor-notlari.md)
