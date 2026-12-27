"""Ortak katlarda seçimi ve model eğitimini yeniden üret."""
import json
import time
import sys
import joblib
import numpy as np
from sklearn.pipeline import Pipeline
from modelleme import (ROOT,RUN,K,SEED,KEYS,load_train,model_pipe,models,
                       build_model,ridge,scores,exp,tune,clone,GroupSelection)

def run(member, only=None, loaded=None):
    X,y,folds,meta=loaded if loaded is not None else load_train()
    RUN.mkdir(parents=True,exist_ok=True)
    output=RUN/member
    output.mkdir(exist_ok=True)
    gridfile=RUN/f'{member}_grid.json'
    grid=json.loads(gridfile.read_text('utf8'))
    assert all(grid[k]==v for k,v in meta.items())
    alpha=float(min(grid['grid'],key=lambda k:np.mean(grid['grid'][k])))
    regs={'Ridge':ridge(alpha),**models(member)}
    for i,(tr,va) in enumerate(folds,1):
        if only and i!=only:
            continue
        print(member,i,alpha,flush=True)
        a,b=X.iloc[tr],X.iloc[va]
        yt,yv=y[tr],y[va]
        rows=[]
        predictions={}
        # Aynı kat ve aynı üyede ortak dönüşümleri bir defa öğren ve paylaş.
        # Her modelin süresine o katın hazırlığı dahil. Tahmin süresi hariç.
        def record(label, estimator, seconds, selected, train_guess, valid_guess):
            assert len(valid_guess)==len(va) and np.isfinite(valid_guess).all()
            entry=dict(model=label,fold=i,fit_s=seconds,selected=selected,
                       train=scores(yt,train_guess),validation=scores(yv,valid_guess))
            rows.append(entry)
            predictions[label]=valid_guess
            print(i,label,round(seconds,2),round(entry['validation']['mae'],2),flush=True)

        start=time.perf_counter()
        dummy=build_model('baseline').fit(a,yt)
        record('Dummy',dummy,time.perf_counter()-start,[],dummy.predict(a),dummy.predict(b))
        start=time.perf_counter()
        # Referans seçimden ve üyeden bağımsızdır.
        ref=model_pipe('tum',ridge(1.)).fit(a,yt)
        ref_time=time.perf_counter()-start
        record('Ridge35',ref,ref_time,exp.FEATURES,ref.predict(a),ref.predict(b))
        del ref
        start=time.perf_counter()
        block=Pipeline([('select',GroupSelection(member))])
        za=block.fit_transform(a,yt)
        prep=block.named_steps['select']
        prep_sec=time.perf_counter()-start
        zb=block.transform(b)
        for name,est in regs.items():
            reg=model_pipe(member,clone(est)).named_steps['reg']
            start=time.perf_counter()
            reg.fit(za,yt)
            duration=prep_sec+time.perf_counter()-start
            record(name,reg,duration,prep.selected_,reg.predict(za),reg.predict(zb))
            if name=='Ridge':
                np.testing.assert_allclose(rows[-1]['validation']['mae'],grid['grid'][str(alpha)][i-1],rtol=1e-9)
        np.savez_compressed(output/f'pred{i}.npz',index=va,**predictions)
        (output/f'fold{i}.json').write_text(json.dumps(dict(**meta,alpha=alpha,results=rows),
                                      ensure_ascii=False,indent=2),encoding='utf8')

if __name__=='__main__':
    role=sys.argv[1]
    if role not in ('beytullah','eren'):
        raise ValueError(role)
    if len(sys.argv)==2:
        tune(role)
    run(role,int(sys.argv[2]) if len(sys.argv)>2 else None)
