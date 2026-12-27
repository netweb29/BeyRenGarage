"""İlk protokolün eğitim zincirini bağımsız kur. Yalnız eğitim, herhangi bir test veya plan girdisi yok."""
import json
import joblib
import numpy as np
from cv_results import candidate, load_results, team, METHOD
from modelleme import ROOT, RUN, K, load_train, exp

def prepare(directory=None):
    exp.require(__debug__, 'Python -O ile çalıştırmayın')
    directory = directory or ROOT/'data'/'ilk_plan_provasi'
    exp.require(not directory.exists(),'Deneme klasörü zaten var')
    full = team()
    X,y,folds,meta = load_train()
    all_scores = {}
    details = {}
    signatures = {}
    files = ['ortak_ayrim.py','shared_pipeline.py','modelleme.py','run_member.py',
             'experiment.py','audit.py','cv_results.py']
    directory.mkdir(parents=True,exist_ok=False)
    def save(model, filename):
        path = directory/filename
        joblib.dump(model,path)
        np.testing.assert_allclose(model.predict(X.iloc[:64]),joblib.load(path).predict(X.iloc[:64]))
        return exp.digest(path)
    baseline = candidate('beytullah','Dummy',1.).fit(X,y)
    signatures['baseline_sha256'] = save(baseline,'kukla.joblib')
    for role in ('beytullah','eren'):
        summary,_,predictions,alpha,_ = load_results(role,y,folds,meta)
        label = summary.drop(index=['Dummy','Ridge35']).mae.idxmin()
        model = candidate(role,label,alpha).fit(X,y)
        details[role] = dict(model=label,method=METHOD[role],n=K[role],alpha=alpha)
        (directory/role).mkdir()
        signatures[role] = dict(model=details[role],selected=model.named_steps['select'].selected_,
                                sha256=save(model,role+'/aday.joblib'))
        all_scores[role] = summary.to_dict(orient='index')
    first = full.iloc[0]
    selection = dict(**meta,primary='mae',members=details,overall=[first.role,first.model],
                     versions={name:exp.digest(ROOT/name) for name in files})
    for name,value in [('secim',selection),('model_imzalari',signatures),('cv',all_scores)]:
        exp.write_json(directory/(name+'.json'),value)
    exp.write_json(directory/'egitim_plani.json',
                   dict(training=meta,selection=selection,models=signatures,cv=all_scores))
    print('Eğitim planı hazır',selection['overall'],directory)
    return signatures

if __name__=='__main__':
    prepare()
