"""İki dönemi tek tabloda, birbirinden ayrı sıralamalarla ver."""
from rapor_verisi import oku, META, MEMBERS, pd
from sonuc_v2 import fmt, finish

def tablo():
    info,runs,plan,old=oku()
    lines=['# BeyRenGarage • Ekip karşılaştırması','',
           '**İlk plan.** CART birincil ölçüt MAE ile önceden seçildi. Testte 2.602,27 USD ile kukla hatasını %75,07 azalttı. Ridge kareli hata ölçütlerinde daha iyi sonuç verdi.','',
           '**Takip deneyi.** En düşük ortalama dış MAE Eren’in RF modelinde. Aynı dış katlar yeniden kullanıldı. Bu modeller için yeni test skoru yok. Yıldızlar dönem içi ölçüt liderleridir.','',
           '| Deney | Üye | Model | Seçim | MAE ↓ | RMSE ↓ | R² ↑ | Eğitim MAE | Hazırlık | Uyum¹ | Arama | İlk test MAE / RMSE / R² |',
           '|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|']
    metrics=['mae','rmse','r2']
    for period in ('İlk plan','Yeni ÇD'):
        pool=[]
        for m,(data,summary,rec) in runs.items():
            table=finish(data,plan,old,rec['model'])[0].loc[period]
            frame=summary if period=='Yeni ÇD' else pd.DataFrame.from_dict(plan['cv'][m],orient='index')
            for (name,row),(key,r) in zip(table.iterrows(),frame.iterrows(),strict=True):
                pool.append((m,name,key,[str(v).replace('★ ','') for v in row],r))
        for m,name,key,fields,r in pool:
            for j,k in enumerate(metrics,1):
                best=(max if k=='r2' else min)(p[-1][k] for p in pool)
                if r[k]==best: fields[j]='★ '+fields[j]
            if fields[-1]!='—':
                marked=[]
                for k,value in zip(metrics,fields[-1].split(' / '),strict=True):
                    best=(max if k=='r2' else min)(d[k] for d in old['scores'].values())
                    marked.append(('★ ' if old['scores'][key][k]==best else '')+value)
                fields[-1]=' / '.join(marked)
            lines.append('| '+' | '.join([period,MEMBERS[m],name,*fields])+' |')
    lines+=['','MAE ve RMSE USD cinsinden. Değerler beş dış katın ortalaması ± örnek standart sapma. Test skorları ilk ölçümün kayıtlı toplamları. Çizgi o ölçümün bulunmadığını gösterir.','',
            '¹ Süreler saniye/kat. İlk dönemde uyum sütunu hazırlığı ve model eğitimini kapsar. İlk Ridge aramasının süresi dahil değildir. Takipte uyum yalnız tahminciyi kapsar. Hazırlık paylaşılan dönüşüm ve kişisel seçimdir. Tam Ridge bu seçime ihtiyaç duymasa da ortak maliyet aynı satırda gösterilir. Arama iki ailede ortak iç ön işlemi içerir. Satırları toplamak gerçek süreyi vermez.','',
            '## Ridge’de α değerinin etkisi','',
            'Her dış katta α = 10 sonucundan α = 1 sonucunu çıkardık. Sonra beş farkı ortaladık. MAE ve RMSE için düşük, R² için yüksek değer daha iyi.','',
            '| Üye | Δ MAE (USD) | Δ RMSE (USD) | Δ R² | α = 1 ile MAE daha düşük |',
            '|---|---:|---:|---:|---:|']
    for m,(data,_,_) in runs.items():
        katlar = pd.DataFrame(data['rows']).set_index(['model','fold'])[metrics]
        fark = katlar.loc['Ridge10'] - katlar.loc['Ridge']
        ort = fark.mean()
        lines.append(f'| {MEMBERS[m]} | {fmt(ort.mae)} | {fmt(ort.rmse)} | {fmt(ort.r2,5)} | {int((fark.mae>0).sum())}/5 |')
    lines+=['','İki üyede de α = 10 ile ortalama RMSE düştü ve R² yükseldi. Birincil ölçütümüz MAE olduğu için daha düşük ortalama MAE veren α = 1’i seçtik.','',
            '## İç seçim ve hata grupları','']
    for m,(data,stats,rec) in runs.items():
        lines+=['### '+MEMBERS[m],'']
        for fam in ('RF','ET'):
            choices=', '.join('A'+str(s[fam]['winner']+1) for s in data['searches'])
            delta=plan['cv'][m][fam]['mae']-stats.loc[fam,'mae']
            lines.append(f'- {fam} seçimleri {choices}. İlk ÇD ile fark {fmt(delta)} USD.')
        e=info['members'][m]['errors']['RF']
        g=e['groups']
        lines+=['',f"Tam eğitim RF ayarı {rec['params']['label']}. Medyan mutlak hata {fmt(g[0][3])} USD. "
                f"Mil eksik {g[1][1]} ilanda MAE {fmt(g[1][2])} USD, diğerlerinde {fmt(g[2][2])} USD. "
                f"50.000 USD’yi aşan {e['count']} mutlak hata, kareli hatanın %{fmt(e['pct'])} kadarını oluşturdu.",'']
    lines+=['## Yorum sınırları','',
            'Her aramada 12.000 iç eğitim ve 3.000 iç doğrulama ilanı vardı. Her iki üyenin ormanları A6 ya da A8 seçti. İkisi de denenen en yüksek sütun oranını kullanır. Bu tasarım tek bir parametrenin etkisini ayırmaz. Seçim sonrasında en düşük MAE iyimser olabilir. [Rapor notları](rapor-notlari.md)']
    return '\n'.join(lines)+'\n'

def yaz():
    (META/'ekip-v2.md').write_text(tablo(),encoding='utf8',newline='\n')
    print('İki dönem, 26 satır ve üç test yapısı kaydedildi.')
