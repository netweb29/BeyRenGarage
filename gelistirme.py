"""Yalnız eğitim verisiyle iç arama ve ortak beş dış kat. Eski ölçüm dosyaları salt okunur."""
from pathlib import Path
from time import perf_counter
import hashlib
import json
import os

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import TransformedTargetRegressor
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.model_selection import GridSearchCV, train_test_split
from sklearn.pipeline import Pipeline

import experiment as exp
from modelleme import ROOT, K, SEED, build_model, load_train, models, ridge, scores
from shared_pipeline import ListingPreparation

OUT = ROOT / 'data' / 'gelistirme_v2'
JOBS = min(int(os.environ.get('BEYREN_THREADS', 6)), os.cpu_count() or 1)
# max_features, max_depth, min_samples_leaf, n_estimators
CONFIGS = [
    (.05, 22, 4, 32), (.20, 22, 4, 32), (.30, 22, 4, 32),
    (.10, 28, 2, 24), (.20, 28, 2, 32), (.30, 28, 2, 32),
    (.20, 18, 8, 24), (.30, 26, 1, 24)
]
FIELDS = ['max_features','max_depth','min_samples_leaf','n_estimators']
PARAMS = [dict(zip(FIELDS,row)) for row in CONFIGS]
METRICS = ['mae','rmse','r2']
META = ROOT / 'docs'
check = exp.require


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def training():
    check(__debug__, 'Python -O desteklenmiyor')
    check(JOBS > 0, 'İş parçacığı sayısı pozitif olmalı')
    plan_file = META / 'nihai_plan.json'
    check(exp.digest(plan_file) == '1e5c32a4c8ccedcbc8730e4d75e1e4cd8fb212793e2ca2b78842bb166fd71c1d',
          'İlk planın baytları değişti. Satır sonlarını kontrol edin.')
    plan = read(plan_file)
    X, y, folds, sig = load_train()
    check(sig == plan['training'], 'İlk eğitim verisi, katlar veya temel kod farklı')
    for name, digest in plan['files'].items():
        if name.endswith('.py') or name.startswith('docs/'):
            check(exp.digest(ROOT/name) == digest, 'İmza farklı: '+name)
    check(list(X) == plan['features'] and not set(X) & exp.FORBIDDEN, 'Alanlar uyumsuz')
    return X,y,folds,dict(**sig, engine=exp.digest(Path(__file__)))


class Preparation(ListingPreparation):
    """Şema ile aynı eksik belirteçlerini kullan. Boş alanlar kayıt sayısını değiştirmez."""
    def _normalized(self, frame):
        # Diğer işaretleri ilk sürümün predictors işlevi zaten ayıklıyor.
        frame = frame[exp.FEATURES].copy()
        for name in exp.CATEGORICAL:
            v = frame[name].astype('str').str.lower().str.strip()
            frame[name] = frame[name].mask(v.isin(['null','na','nan','#n/a','<na>']))
        return frame

    def fit(self, X, y=None):
        return super().fit(self._normalized(X),y)

    def transform(self,X):
        return super().transform(self._normalized(X))


def parents(prep):
    fields = []
    for label in prep.named_steps['prepare'].get_feature_names_out():
        kind, key = label.split('__',1)
        if kind == 'categorical':
            hits = [f for f in exp.CATEGORICAL+exp.BINARY if key.startswith(f+'_')]
            check(len(hits)==1, 'Kaynak alan belirsiz: '+key)
            key = hits[0]
        elif kind == 'missing':
            key = key.removeprefix('missing_')
        fields.append(key)
    check(set(fields) == set(prep.named_steps['listing'].selected_), 'Kodlanmış alan kaybı')
    return np.asarray(fields)


class Select(TransformerMixin,BaseEstimator):
    def __init__(self, member):
        self.member = member

    def fit(self, X, y):
        self.prep_ = build_model('linear').regressor[:-1]
        self.prep_.set_params(listing=Preparation())
        z = self.prep_.fit_transform(X,y)
        parent = parents(self.prep_)
        available = self.prep_.named_steps['listing'].selected_
        k = len(available) if self.member=='tum' else K[self.member]
        check(len(available)>=k, f'{k} alan için yalnız {len(available)} uygun alan kaldı')
        target = np.log1p(np.asarray(y))
        if self.member == 'beytullah':
            centered = target-target.mean()
            var = np.asarray(z.power(2).sum(axis=0)).ravel()-len(y)*np.asarray(z.mean(axis=0)).ravel()**2
            denom = np.sqrt(np.maximum(var,0)*centered.dot(centered))
            strength = np.divide(abs(z.T@centered),denom,out=np.zeros_like(denom),where=denom>1e-8)
            ranking = pd.Series(strength,index=parent).groupby(level=0).max()
        elif self.member == 'eren':
            forest = ExtraTreesRegressor(n_estimators=16,max_depth=14,min_samples_leaf=12,
                          max_features=.035,random_state=SEED,n_jobs=2).fit(z,target)
            ranking = pd.Series(forest.feature_importances_,index=parent).groupby(level=0).sum()
        else:
            ranking = pd.Series(1.,index=available)
        self.ranking_ = ranking.sort_values(ascending=False,kind='stable')
        self.selected_ = list(self.ranking_.index[:k])
        self.mask_ = np.isin(parent,self.selected_)
        self.parent_ = parent[self.mask_]
        check(len(set(self.parent_))==k, 'Seçim sayısı hatalı')
        return self

    def transform(self,X):
        return self.prep_.transform(X)[:,self.mask_]


def wrapped(estimator):
    return TransformedTargetRegressor(regressor=estimator,func=np.log1p,inverse_func=np.expm1)


def tree(member, family, index):
    return models(member)[family].set_params(n_jobs=JOBS,**PARAMS[index])


def inner_split(X, train, fold):
    # Bütçeyi iki üye için aynı ve deterministik tut.
    label = X.body_type.fillna('Bilinmiyor').to_numpy()
    idx,_ = train_test_split(train,train_size=15000,random_state=445+fold,stratify=label[train])
    a,b = train_test_split(idx,test_size=3000,random_state=SEED+fold,stratify=label[idx])
    check(not np.intersect1d(a,b).size and np.isin(idx,train).all(),'İç ayrım ihlali')
    return a,b


def tune(member,X,y,tr,fold):
    start = perf_counter()
    a,b = inner_split(X,tr,fold)
    idx = np.r_[a,b]
    # Tek iç bölme. Bu yüzden dönüşüm yalnız a üzerinde bir kez öğrenilip
    # bütün adaylarla paylaşılabilir. Dış doğrulama burada kullanılmaz.
    pipeline = Pipeline([('select',Select(member))]).fit(X.iloc[a],y[a])
    z = pipeline.transform(X.iloc[idx])
    local = np.arange(len(idx))
    cached_time = perf_counter()-start
    results = {}
    for family in ('RF','ET'):
        start = perf_counter()
        grid = [{'regressor__'+k:[v] for k,v in row.items()} for row in PARAMS]
        search = GridSearchCV(wrapped(tree(member,family,0)),grid,refit=False,
                   scoring='neg_mean_absolute_error',error_score='raise',n_jobs=1,
                   cv=[(local[:len(a)],local[len(a):])])
        search.fit(z,y[idx])
        loss = -search.cv_results_['mean_test_score']
        check(np.isfinite(loss).all(), 'İç ölçüm geçersiz')
        results[family] = dict(winner=int(loss.argmin()), mae=loss.tolist(),
                               search_s=cached_time+perf_counter()-start)
        print(f'Kat {fold} {family} iç seçim A{loss.argmin()+1} | MAE {loss.min():.2f}',flush=True)
    return results,hashlib.sha256(idx.astype('<i8').tobytes()).hexdigest()


def evaluate(member,X,y,folds,sig):
    """Her çağrıda sıfırdan eğitir. Eski skor veya model yüklemez."""
    out = OUT/member
    out.mkdir(parents=True,exist_ok=True)
    rows, searches, masks = [],[],[]
    guesses = {}
    coverage = np.zeros(len(y),dtype=int)
    for fold,(tr,va) in enumerate(folds,1):
        check(not np.intersect1d(tr,va).size and len(tr)==96000 and len(va)==24000,'Dış ayrım')
        inner, key = tune(member,X,y,tr,fold)
        searches.append(dict(fold=fold,order=key,**inner))
        a,b,yt,yv = X.iloc[tr],X.iloc[va],y[tr],y[va]
        coverage[va]+=1

        def log(name,reg,za,zb,seconds,n,m,config=None):
            train_pred, pred = reg.predict(za), reg.predict(zb)
            check(np.isfinite(pred).all(), 'Geçersiz tahmin')
            if name not in guesses:
                guesses[name] = np.full(len(y),np.nan)
            guesses[name][va] = pred
            row = dict(model=name,fold=fold,fields=n,columns=m,fit_s=seconds,
                       config=config, search_s=inner[name]['search_s'] if name in inner else 0.,
                       **scores(yv,pred),**{'train_'+k:v for k,v in scores(yt,train_pred).items()})
            rows.append(row)
            print(f"{fold} {name} {row['mae']:.2f} USD",flush=True)

        start = perf_counter()
        dummy = build_model('baseline').fit(a,yt)
        log('Dummy',dummy,a,b,perf_counter()-start,0,0)
        start = perf_counter()
        selector = Pipeline([('select',Select(member))]).fit(a,yt)
        sel = selector.named_steps['select']
        masks.append(sel.selected_)
        all_train = sel.prep_.transform(a)
        za = all_train[:,sel.mask_]
        prep_time = perf_counter()-start
        all_val = sel.prep_.transform(b)
        zb = all_val[:,sel.mask_]
        ref = wrapped(ridge(1.))
        start = perf_counter()
        ref.fit(all_train,yt)
        log('Ridge35',ref,all_train,all_val,perf_counter()-start,
            len(sel.prep_.named_steps['listing'].selected_),all_train.shape[1])
        basic = 'OLS' if member=='beytullah' else 'CART'
        estimators = {'Ridge':ridge(1.),'Ridge10':ridge(10.),basic:models(member)[basic]}
        for family in ('RF','ET'):
            estimators[family] = tree(member,family,inner[family]['winner'])
        for name,estimator in estimators.items():
            start = perf_counter()
            reg = wrapped(estimator).fit(za,yt)
            seconds = perf_counter()-start
            log(name,reg,za,zb,seconds,len(sel.selected_),za.shape[1],
                inner[name]['winner'] if name in inner else None)
            del reg
        for record in rows[-7:]:
            record['prep_s'] = prep_time if record['model']!='Dummy' else 0.
        del all_train,all_val,za,zb,selector,sel,ref
    check(np.all(coverage==1),'Katlar eksik')
    data = dict(member=member,signature=sig,configs=PARAMS,rows=rows,searches=searches,selected=masks)
    np.savez_compressed(out/'oof.npz',**guesses)
    data['oof_sha256'] = exp.digest(out/'oof.npz')
    (out/'cv.json').write_text(json.dumps(data,indent=2,allow_nan=False),encoding='utf8')
    return data,guesses
