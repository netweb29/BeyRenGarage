"""FET445 modelleme. Yalnızca sabit eğitim verisi ve ortak VIN katları."""
import json
import time
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin, clone
from sklearn.compose import TransformedTargetRegressor
from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeRegressor
import experiment as exp
from audit import scores
from shared_pipeline import build_model

ROOT = Path(__file__).resolve().parent
RUN = ROOT / 'data' / 'ortak_sonuclar'
SEED = 42
K = {'beytullah': 30, 'eren': 31, 'tum': 35}
KEYS = ['mae','rmse','r2']

def load_train():
    import hashlib
    folder = ROOT / 'data' / 'ortak'
    split = json.loads((folder/'split.json').read_text(encoding='utf8'))
    path = folder/'train.parquet'
    exp.require(exp.digest(path)==split['train_sha256'], 'Eğitim dosyası değişti')
    data = pd.read_parquet(path)
    X = data[exp.FEATURES].copy()
    assert X.shape==(120000,35) and X.index.equals(pd.RangeIndex(len(X)))
    assert not set(X.columns) & exp.FORBIDDEN
    assert data.vin.is_unique and data.listing_id.is_unique
    assert split['seed']==SEED and split['stratify']=='body_type'
    strata=data.body_type.fillna('Bilinmiyor')
    assert strata.value_counts().to_dict()==split['train_quotas']
    folds = list(StratifiedKFold(n_splits=5,shuffle=True,random_state=SEED).split(X,strata))
    order = np.concatenate([v for _,v in folds])
    np.testing.assert_array_equal(np.sort(order),np.arange(len(X)))
    for tr,va in folds:
        exp.verify_disjoint(data.iloc[tr],data.iloc[va])
        assert len(tr)==96000 and len(va)==24000
        assert (strata.iloc[va].value_counts()-strata.value_counts()/5).abs().max() <= 1
    sha = hashlib.sha256(order.astype('<i8').tobytes()).hexdigest()
    exp.require(sha==split['fold_sha256'],'Katlar farklı')
    names=['modelleme.py','shared_pipeline.py','experiment.py','audit.py','run_member.py']
    code=hashlib.sha256(''.join(exp.digest(ROOT/n) for n in names).encode()).hexdigest()
    return X, exp.target(data), folds, dict(fold_sha256=sha,train_sha256=split['train_sha256'],code_sha256=code)

def groups(prep):
    out = []
    for name in prep.named_steps['prepare'].get_feature_names_out():
        kind, value = name.split('__',1)
        if kind=='numeric':
            parent=value
        elif kind=='missing':
            parent=value.removeprefix('missing_')
        else:
            match=[v for v in exp.CATEGORICAL+exp.BINARY if value.startswith(v+'_')]
            assert len(match)==1, name
            parent=match[0]
        out.append(parent)
    assert set(out)==set(exp.FEATURES)
    return np.asarray(out)

class GroupSelection(TransformerMixin,BaseEstimator):
    """Kodlanmış sütunları, eksiklik bayrağı dahil, kaynak alanıyla birlikte seç."""
    def __init__(self, member):
        self.member=member

    def fit(self,X,y):
        self.prep_=build_model('linear').regressor[:-1]
        z=self.prep_.fit_transform(X,y)
        parent=groups(self.prep_)
        target=np.log1p(np.asarray(y))
        if self.member=='beytullah':
            # Her alanın en yüksek mutlak Pearson korelasyonu (sabitler sıfır).
            centered=target-target.mean()
            var=np.asarray(z.power(2).sum(axis=0)).ravel()-len(y)*np.asarray(z.mean(axis=0)).ravel()**2
            denom=np.sqrt(np.maximum(var,0)*centered.dot(centered))
            merit=np.divide(abs(z.T@centered),denom,out=np.zeros_like(denom),where=denom>1e-8)
            ranking=pd.Series(merit,index=parent).groupby(level=0).max()
        elif self.member=='eren':
            trees=ExtraTreesRegressor(n_estimators=16,max_depth=14,min_samples_leaf=12,
                    max_features=0.035,random_state=SEED,n_jobs=2).fit(z,target)
            ranking=pd.Series(trees.feature_importances_,index=parent).groupby(level=0).sum()
        elif self.member=='tum':
            ranking=pd.Series(1.,index=exp.FEATURES)
        else:
            raise ValueError(self.member)
        self.ranking_=ranking.sort_values(ascending=False,kind='stable')
        self.selected_=list(self.ranking_.index[:K[self.member]])
        self.mask_=np.isin(parent,self.selected_)
        self.parent_=parent[self.mask_]
        assert len(set(self.parent_))==K[self.member]
        return self

    def transform(self,X):
        return self.prep_.transform(X)[:,self.mask_]

def model_pipe(member, reg):
    return Pipeline([('select',GroupSelection(member)),
        ('reg', TransformedTargetRegressor(regressor=reg,func=np.log1p,inverse_func=np.expm1))])

def ridge(alpha):
    return Ridge(alpha=alpha,solver='lsqr',tol=1e-7,max_iter=5000)

def models(member):
    forest=dict(n_estimators=32,max_depth=22,min_samples_leaf=4,max_features=0.05,
                random_state=SEED,n_jobs=2)
    basic = {'OLS':LinearRegression()} if member=='beytullah' else {
        'CART': DecisionTreeRegressor(max_depth=24,min_samples_leaf=10,random_state=SEED)}
    return {**basic, 'RF':RandomForestRegressor(max_samples=0.7,**forest),
            'ET':ExtraTreesRegressor(**forest)}

def search(member,X,y,folds):
    grid=GridSearchCV(model_pipe(member,ridge(1.)),{'reg__regressor__alpha':[1.,10.]},
        cv=folds,refit=False,scoring='neg_mean_absolute_error',error_score='raise',n_jobs=1,verbose=2)
    grid.fit(X,y)
    return {str(a['reg__regressor__alpha']):[-float(grid.cv_results_[f'split{i}_test_score'][j])
             for i in range(5)] for j,a in enumerate(grid.cv_results_['params'])}

def tune(member,loaded=None):
    X,y,folds,meta=loaded if loaded is not None else load_train()
    res=search(member,X,y,folds)
    RUN.mkdir(parents=True,exist_ok=True)
    (RUN/f'{member}_grid.json').write_text(json.dumps(dict(**meta,grid=res),indent=2),encoding='utf8')
    print(res,flush=True)
