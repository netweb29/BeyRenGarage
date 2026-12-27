"""Sadece kimlikler ve kasa tipiyle ortak bölmeyi kur. Yalnız eğitim ilanlarını kaydet."""
from pathlib import Path
import csv
import json
import hashlib
import sys
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split, StratifiedKFold

ROOT=Path(__file__).resolve().parent
SEED=42
N=150_000
IDS=['vin','listing_id']
DATA=ROOT/'data/ortak'
def sha(indices):
    return hashlib.sha256(np.asarray(indices,dtype='<i8').tobytes()).hexdigest()

def quota(frame,n,seed):
    counts=frame.body_type.value_counts().sort_index()
    q=counts*n/len(frame)
    k=q.astype(int)
    k.loc[(q-k).sort_values(ascending=False,kind='stable').index[:n-int(k.sum())]]+=1
    rng=np.random.default_rng(seed)
    ids=np.concatenate([rng.choice(g.index.to_numpy(),int(k[label]),replace=False)
                        for label,g in frame.groupby('body_type',sort=True)])
    return frame.loc[rng.permutation(ids)]

def make_split(source):
    # Fiyat, açıklama, diğer girdiler veya geçmiş değerlendirme dosyaları gerekmez.
    chunks=[]
    total=0
    for d in pd.read_csv(source,usecols=IDS+['body_type','is_new'],dtype=str,chunksize=75000):
        total+=len(d)
        chunks.append(d.loc[d.is_new.str.lower().eq('false')].drop(columns='is_new'))
    used=pd.concat(chunks)
    del chunks
    for key in IDS:
        used[key]=used[key].str.strip().str.upper()
        assert used[key].notna().all() and used[key].ne('').all()
    used['body_type']=used.body_type.fillna('Bilinmiyor')
    valid=used.drop_duplicates('listing_id')
    assert valid.vin.is_unique and len(valid)==1528979 and total==3000040
    print('Eligible unique listings',len(valid),flush=True)
    # Eski iki deneyin kapsamını yalnız geçmiş örnekleme tohumlarıyla dışarıda bırak.
    previous=quota(valid,N,42)
    remaining=valid.loc[~valid.index.isin(previous.index)]
    reserved=quota(remaining,30000,2026)
    pool=remaining.loc[~remaining.index.isin(reserved.index)]
    assert len(pool)==len(valid)-180000
    sample=quota(pool,N,445)
    assert sample.index.is_unique and not sample.index.isin(previous.index.union(reserved.index)).any()
    # Yeni deneyin tek ve ortak %80/%20 ayrımı.
    tr,hold=train_test_split(np.arange(N),test_size=0.2,random_state=SEED,
                             stratify=sample.body_type.to_numpy())
    training=sample.iloc[tr]
    assert len(tr)==120000 and len(hold)==30000 and not np.intersect1d(tr,hold).size
    assert sample.vin.is_unique and sample.listing_id.is_unique
    counts=sample.body_type.value_counts().sort_index()
    a=training.body_type.value_counts().reindex(counts.index,fill_value=0)
    assert (a-0.8*counts).abs().max() <= 1
    return training, sample.index.to_numpy()[hold], dict(
        raw_rows=total,used_rows=len(used),duplicate_listing_rows_removed=len(used)-len(valid),
        excluded_legacy=180000,fresh_pool=len(pool),sample_seed=445,seed=SEED,
        train_rows=len(tr),reserved_rows=len(hold),stratify='body_type',
        sample_quotas=counts.to_dict(),train_quotas=a.to_dict(),
        train_index_sha256=sha(training.index),reserved_index_sha256=sha(sample.index.to_numpy()[hold]),
        vin_overlap=0,listing_id_overlap=0)

def read_training(source,training):
    import experiment as exp
    wanted=set(training.index)
    nulls={'','--','none','unknown','n/a','null','na','nan','#n/a','<na>'}
    csv.field_size_limit(32*1024*1024)
    rows={}
    with open(source,encoding='utf-8-sig',newline='') as stream:
        records=csv.reader(stream)
        header=next(records)
        assert len(set(header))==len(header)==66
        missing=dict.fromkeys(header,0)
        fields=exp.FEATURES+['price']+IDS
        pos=[header.index(c) for c in fields]
        for idx,row in enumerate(records):
            if idx not in wanted:
                continue
            assert len(row)==66
            for col,x in zip(header,row):
                if len(x)<25 and x.strip().lower() in nulls:
                    missing[col]+=1
            rows[idx]=[row[k] or None for k in pos]
    assert len(rows)==120000
    raw=pd.DataFrame.from_dict(rows,orient='index',columns=fields).loc[training.index]
    for key in IDS:
        raw[key]=raw[key].str.upper().str.strip()
        assert raw[key].equals(training[key])
    assert raw.body_type.fillna('Bilinmiyor').equals(training.body_type)
    exp.target(raw)
    return raw.reset_index(drop=True),missing,sorted(nulls)

def main(path):
    import experiment as exp
    if DATA.exists():
        raise FileExistsError('Ayrım zaten mevcut. Var olan verinin üzerine yazılmadı.')
    stat=path.stat()
    training,hold,meta=make_split(path)
    print('One stratified split fixed. Reading training rows only.',flush=True)
    raw,missing,nulls=read_training(path,training)
    assert (stat.st_size,stat.st_mtime_ns)==(path.stat().st_size,path.stat().st_mtime_ns)
    labels=raw.body_type.fillna('Bilinmiyor')
    folds=list(StratifiedKFold(5,shuffle=True,random_state=SEED).split(raw,labels))
    meta['fold_sha256']=sha(np.concatenate([v for _,v in folds]))
    DATA.mkdir(parents=True,exist_ok=False)
    raw.to_parquet(DATA/'train.parquet',index=False)
    meta['train_sha256']=exp.digest(DATA/'train.parquet')
    # İndeksler yerelde kalır. Ayrılmış ilanların fiyatları ve girdileri kaydedilmez.
    np.save(DATA/'reserved_indices.npy',hold,allow_pickle=False)
    exp.write_json(DATA/'split.json',meta)
    (ROOT/'docs').mkdir(exist_ok=True)
    (ROOT/'docs/train_schema.json').write_text(json.dumps(dict(train_sha256=meta['train_sha256'],
          n=len(raw),null_tokens=nulls,missing=missing),indent=2),encoding='utf8')
    print('Ready',meta['fold_sha256'],raw.shape,flush=True)
if __name__=='__main__':
    main(Path(sys.argv[1]))
