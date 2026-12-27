"""Verisiz rapor denetimi veya mevcut eğitim tahminleriyle çapraz kontrol."""
from pathlib import Path
import sys
import nbformat
from rapor_verisi import oku, yerel_kontrol, check, ROOT, META, MEMBERS
from sonuc_v2 import finish
from ekip_tablosu import tablo

def dogrula():
    from artik_analizi import oku as gruplar, OZET
    from hashlib import sha256
    check(sha256(OZET.read_bytes()).hexdigest()=='79f38683a775187ebb0dbdee184a824c11b13a4efefb02537b4fafe150e422fb', 'Şekil 7 özeti değişti')
    son=gruplar()[-1]
    check(son['adet']==3834 and son['tahmin_yuksek']==2127 and round(son['medyan_usd'])==-979,'CART artıkları')
    info,runs,plan,old=oku()
    check((META/'ekip-v2.md').read_text('utf8')==tablo(),'Ekip tablosu farklı')
    check(len(list((ROOT/'notebooks').glob('*.ipynb')))==2,'Tam iki defter bekleniyor')
    for n,m in enumerate(MEMBERS,1):
        path,=(ROOT/'notebooks').glob(f'*_FET445_{n}.ipynb')
        book=nbformat.read(path,as_version=4)
        nbformat.validate(book)
        cells=[c for c in book.cells if c.cell_type=='code']
        check([c.execution_count for c in cells]==list(range(1,len(cells)+1)),'Yürütme sırası')
        check(not any(o.output_type=='error' for c in cells for o in c.outputs),'Hatalı hücre')
        figures=sum('image/png' in o.get('data',{}) for c in cells for o in c.outputs)
        check(figures==5+n,'Eksik grafik')
        check(cells[0].source.endswith('EGITIMI_YENIDEN_CALISTIR = False'), 'Eğitim açık')
        kaynak = '\n'.join(c.source for c in cells)
        for adim in ('class AlanSecimi(', 'def search(', 'def tune(', 'def evaluate(',
                     'search(uye, X, y, kat_indeksleri)', 'evaluate(X, y, kat_indeksleri, imza)',
                     'son_model(X, y, yeni_ozet)'):
            check(adim in kaynak, 'Eksik eğitim adımı: ' + adim)
        data,stats,rec=runs[m]
        t,note=finish(data,plan,old,rec['model'])
        check((t.loc['Yeni ÇD'].iloc[:,-1]=='—').all(),'Yeni deneye test aktarıldı')
        check((t.loc['İlk plan'].iloc[:,-1]!='—').sum()==2,'Eski test eşlemesi')
        check(cells[-1].outputs[-1].data['text/markdown']==note,'Yorum farklı')
        # HTML biçimi ortamla değişebilir. Verileri satır sırasıyla denetle.
        html=cells[-1].outputs[0].data['text/html']
        pos=html.index('<tbody>')
        for row in t.to_numpy():
            for v in row:
                pos=html.index('>'+str(v)+'<',pos)+len(str(v))+1
        print(m,len(cells),'kod hücresi,',figures,'grafik,',len(t),'model satırı')
    print('70 model-kat kaydı, 210 ölçü ve iç seçimler doğrulandı.')

if __name__=='__main__':
    dogrula()
    if '--sonuclar' in sys.argv:
        yerel_kontrol()
        import pandas as pd
        import numpy as np
        from artik_analizi import oku as gruplar, ozetle
        fiyat=pd.read_parquet(ROOT/'data/ortak/train.parquet',columns=['price']).price
        with np.load(ROOT/'data/gelistirme_v2/eren/oof.npz',allow_pickle=False) as tahmin:
            check(ozetle(fiyat,tahmin['CART'])==gruplar(),'Şekil 7 ile eğitim tahminleri farklı')
        print('Şekil 7 için altı grup kayıtlı kat dışı tahminlerle eşleşti.')
