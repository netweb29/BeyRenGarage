"""Eğitim kayıtlarını doğrula, özetle ve en iyi adayları seç. Test verisi okunmaz."""
import json
import numpy as np
import pandas as pd
from modelleme import (exp,ROOT,RUN,K,KEYS,models,scores,load_train,model_pipe,
                       ridge,build_model)

NAMES={'Dummy':'Kukla · ortalama','Ridge35':'Ridge · ortak','Ridge':'Ridge',
       'OLS':'Doğrusal','CART':'Regresyon ağacı','RF':'Rastgele orman','ET':'Extra Trees'}
METHOD={'beytullah':'Korelasyon','eren':'Ağaç önemi'}
PERSON={'beytullah':'Beytullah Daldaban','eren':'Nevzat Eren Tuğ'}

def load_results(member,y,folds,meta):
    directory=RUN/member
    params=json.loads((RUN/f'{member}_grid.json').read_text('utf8'))
    assert all(params[k]==v for k,v in meta.items())
    grid=params['grid']
    alpha=min(grid,key=lambda k:np.mean(grid[k]))
    labels=['Dummy','Ridge35','Ridge',*models(member)]
    predictions={name:np.full(len(y),np.nan) for name in labels}
    rows=[]
    included=[]
    for i,(tr,va) in enumerate(folds,1):
        info=json.loads((directory/f'fold{i}.json').read_text('utf8'))
        assert all(info[k]==v for k,v in meta.items()) and info['alpha']==float(alpha)
        assert [r['model'] for r in info['results']]==labels
        with np.load(directory/f'pred{i}.npz',allow_pickle=False) as data:
            np.testing.assert_array_equal(data['index'],va)
            np.testing.assert_allclose(data['Dummy'],y[tr].mean())
            selected=info['results'][2]['selected']
            assert len(set(selected))==K[member] and set(selected)<=set(exp.FEATURES)
            included.append(selected)
            for r in info['results']:
                name=r['model']
                assert r['fold']==i and r['fit_s']>0
                assert r['selected']==({'Dummy':[],'Ridge35':exp.FEATURES}.get(name,selected))
                pred=data[name]
                predictions[name][va]=pred
                actual=scores(y[va],pred)
                for k in KEYS:
                    np.testing.assert_allclose(actual[k],r['validation'][k])
                if name=='Ridge':
                    np.testing.assert_allclose(actual['mae'],grid[alpha][i-1],rtol=1e-9)
                rows.append(dict(model=name,kat=i,n=len(r['selected']),seconds=r['fit_s'],
                            **actual,**{'train_'+k:r['train'][k] for k in KEYS}))
    assert all(np.isfinite(p).all() for p in predictions.values())
    frame=pd.DataFrame(rows)
    summary=frame.groupby('model',sort=False).mean().drop(columns='kat')
    for col in KEYS+['train_mae','train_rmse','train_r2']:
        summary[col+'_std']=frame.groupby('model')[col].std()
    summary['gain']=100*(1-summary.mae/summary.loc['Dummy','mae'])
    summary['gap']=summary.mae-summary.train_mae
    summary['method']=[('Yok' if k=='Dummy' else 'Tümü' if k=='Ridge35' else METHOD[member]) for k in summary.index]
    return summary, included, predictions, float(alpha), frame

def candidate(member,label,alpha):
    if label=='Dummy':
        return build_model('baseline')
    if label=='Ridge35':
        return model_pipe('tum',ridge(1.))
    return model_pipe(member,ridge(alpha) if label=='Ridge' else models(member)[label])

def comparison(summary):
    # Birincil ölçüt MAE. Yıldızlar yuvarlamadan önce belirlenir.
    names=summary.index
    result=pd.DataFrame(index=[NAMES[k] for k in names])
    result.index.name='Model'
    result['Alt küme (alan)']=[f"{r.method} ({int(r.n)})" for _,r in summary.iterrows()]
    for key,title,d in [('mae','MAE · USD ↓',2),('rmse','RMSE · USD ↓',2),('r2','R² ↑',4)]:
        best=summary[key].max() if key=='r2' else summary[key].min()
        result[title]=[('★ ' if v==best else '')+(f'{v:.6f} ± {ss:.6f}' if key=='r2' and abs(v)<.0001 else f'{v:.{d}f} ± {ss:.{d}f}')
                   for v,ss in zip(summary[key],summary[key+'_std'])]
    result['Eğitim MAE · USD']=summary.train_mae.round(2).tolist()
    result['Süre · sn/kat']=summary.seconds.round(3).tolist()
    result['Test MAE / RMSE / R²']='—'
    return result

def group_errors(X,y,pred):
    err=pd.DataFrame({'Kasa':X.body_type.fillna('Bilinmiyor'),'Hata':abs(y-pred)})
    return err.groupby('Kasa').Hata.agg(['size','mean']).rename(columns={
        'size':'İlan','mean':'MAE (USD)'}).sort_values('MAE (USD)',ascending=False)

def team():
    X,y,folds,meta=load_train()
    combined=[]
    selections=[]
    shared={}
    for role in PERSON:
        summary,chosen,preds,alpha,frame=load_results(role,y,folds,meta)
        selections.append(chosen)
        for key in ['Dummy','Ridge35']:
            if key in shared:
                np.testing.assert_allclose(preds[key],shared[key],rtol=1e-8,atol=1e-6)
            shared[key]=preds[key]
        combined.append(summary.assign(role=role).reset_index())
    assert all(set(a)!=set(b) for a,b in zip(*selections))
    return pd.concat(combined,ignore_index=True).sort_values(['mae','role'],kind='stable')
