"""Özgün takip deneyini ayrı bir çalışma kopyasında tekrar kurma seçeneği.
Defterler ve rapor doğrulaması bu işlevi çağırmaz. Mevcut sonuçlar ezilmez.
"""
from gelistirme import OUT, META, ROOT, JOBS, evaluate, training, read, check, exp
from modelleme import load_train
from sonuc_v2 import refit_candidate, validate, overview
from ekip_v2 import MEMBERS
import numpy as np
import pandas as pd

def egitim_girdisi():
    """Eski puan veya aday seçimine ihtiyaç duymadan ortak eğitimi kontrol et."""
    check(__debug__ and JOBS > 0, 'Python -O kullanmayın ve iş parçacığı sayısını kontrol edin.')
    X, y, folds, sig = load_train()
    bolme = read(META / 'bolme.json')
    sema = read(META / 'train_schema.json')
    check(sig['fold_sha256'] == bolme['fold_sha256'], 'Ortak katlar farklı')
    check(sig['train_sha256'] == sema['train_sha256'], 'Ortak eğitim verisi farklı')
    return X, y, folds, dict(**sig, engine=exp.digest(ROOT / 'gelistirme.py'))


def yinele(bagimsiz=False):
    check(not OUT.exists(),'Bu kopyada deney çıktıları zaten var. Üzerine yazılmadı.')
    if bagimsiz:
        X,y,folds,sig=egitim_girdisi()
    else:
        X,y,folds,sig=training()
        reference=read(META/'katlar-v2.json')
        check(reference['signature']==sig,'Eğitim kaynağı farklı')
    for member in MEMBERS:
        data,guesses=evaluate(member,X,y,folds,sig)
        validate(data,guesses,y,folds,sig)
        summary=overview(pd.DataFrame(data['rows']))
        name,model,chosen=refit_candidate(member,X,y,summary,sig)
        if bagimsiz:
            print(member, 'Kişisel aday', name, chosen)
            print(summary[['mae','mae_std','rmse','rmse_std','r2','r2_std']])
            del model, guesses
            continue
        saved=reference['members'][member]
        for new,old in zip(data['rows'],saved['rows'],strict=True):
            for key in ['model','fold','config','fields','columns']:
                check(new[key]==old[key],key+' farklı')
            for metric in ['mae','rmse','r2']:
                np.testing.assert_allclose(new[metric],old[metric],rtol=1e-6,atol=1e-7)
        check(name==saved['candidate']['model'] and chosen==saved['candidate']['params'],'Aday farklı')
        check(data['selected']==saved['selected'],'Seçim farklı')
        print(member,'İlk kayıtla 105 ölçü ve aday ayarı eşleşti.')

if __name__=='__main__':
    import sys
    if sys.argv[1:] not in (['--egit'], ['--egit', '--bagimsiz']):
        raise SystemExit('Eğitim başlatılmadı. Kullanım: egitimi_yinele.py --egit [--bagimsiz]')
    yinele(bagimsiz='--bagimsiz' in sys.argv)
