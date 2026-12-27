"""İki üyenin eğitim ve kat dışı kayıtlarını birleştir. Test satırlarına gerek yok."""
import hashlib
import json
import numpy as np
import pandas as pd
from gelistirme import (ROOT, OUT, META, PARAMS, check, exp, inner_split, read, training)
from sonuc_v2 import validate, history, overview, finish, fmt, grids

MEMBERS = {'beytullah':'Beytullah Daldaban','eren':'Nevzat Eren Tuğ'}


def collect(member, X, y, folds, sig):
    folder = OUT/member
    data = read(folder/'cv.json')
    check(data['member']==member,'Üye uyuşmuyor')
    check(data['oof_sha256']==exp.digest(folder/'oof.npz'),'Kat dışı kayıt değişti')
    with np.load(folder/'oof.npz',allow_pickle=False) as f:
        oof = {k:f[k] for k in f.files}
    validate(data,oof,y,folds,sig)
    for i,(tr,va) in enumerate(folds,1):
        a,b = inner_split(X,tr,i)
        idx = np.r_[a,b]
        check(not np.intersect1d(idx,va).size and len(np.unique(idx))==15000,'Dış kat sızıntısı')
        check(hashlib.sha256(idx.astype('<i8').tobytes()).hexdigest()==
              data['searches'][i-1]['order'],'İç ayrım farklı')
    stats = overview(pd.DataFrame(data['rows']))
    winner = stats.drop(index=['Ridge35','Dummy']).mae.idxmin()
    record = read(folder/'aday_v2.json')
    check(record['member']==member and record['signature']==sig and
          record['model']==winner and record['cv_sha256']==exp.digest(folder/'cv.json') and
          record['model_sha256']==exp.digest(folder/'aday_v2.joblib'),'Aday imzası hatalı')
    if winner in ('RF','ET'):
        chosen = record['inner']['results'][winner]
        index = int(np.argmin(chosen['mae']))
        check(index==chosen['winner'] and record['params']==dict(label=f'A{index+1}',**PARAMS[index]),
              '120.000 satır için seçilen ayar hatalı')
    return data,oof,stats,record



if __name__=='__main__':
    from ekip_tablosu import yaz
    yaz()
