"""Mevcut eğitim çıktılarından sabit bir kopya oluştur. Üzerine yazmaz."""
import shutil
from importlib.metadata import version
import numpy as np
from nihai_degerlendirme import (ROOT, PLAN, FROZEN, ROLES, read, require, exp, load_train)
from cv_results import RUN, load_results


def freeze():
    require(__debug__ and not PLAN.exists() and not FROZEN.exists(), 'Plan zaten var veya denetim kapalı')
    X, y, folds, meta = load_train()
    selection = read(RUN/'secim.json')
    require(all(selection[k] == v for k,v in meta.items()) and selection['primary']=='mae'
            and selection['overall'] == ['eren','CART'], 'Eğitim kayıtları uyuşmuyor')
    files = dict(selection['versions'])
    for path, value in files.items():
        require(exp.digest(ROOT/path) == value, 'Kaynak kod değişti')
    for path in ['docs/bolme.json','docs/train_schema.json','data/ortak/split.json']:
        files[path] = exp.digest(ROOT/path)
    signatures = read(RUN/'model_imzalari.json')
    models = {'Dummy': dict(sha256=signatures['baseline_sha256'], selected=[])}
    paths = {'Dummy': RUN/'kukla.joblib'}
    oof = {'fold': np.zeros(len(y), dtype='int8')}
    for i, (_, va) in enumerate(folds, 1):
        oof['fold'][va] = i
    cv = {}
    for role, label in ROLES.items():
        summary, _, predictions, alpha, _ = load_results(role, y, folds, meta)
        personal = summary.drop(index=['Dummy','Ridge35'])
        sig = signatures[role]
        require(personal.mae.idxmin() == label and selection['members'][role] == sig['model']
                and sig['model']['model'] == label and alpha == 1., 'Kişisel seçim farklı')
        cv[role] = summary.to_dict(orient='index')
        if 'Dummy' in oof:
            np.testing.assert_array_equal(oof['Dummy'], predictions['Dummy'])
        oof['Dummy'] = predictions['Dummy']
        oof[label] = predictions[label]
        models[label] = dict(sha256=sig['sha256'], selected=sig['selected'])
        paths[label] = RUN/role/'aday.joblib'
    require(min(row['mae'] for member in cv.values() for row in member.values()) ==
            cv['eren']['CART']['mae'], 'Ekip seçimi farklı')
    for label, path in paths.items():
        require(exp.digest(path) == models[label]['sha256'], f'{label} imzası farklı')
    FROZEN.mkdir(exist_ok=False)
    for label, path in paths.items():
        dest = FROZEN/(label+'.joblib')
        shutil.copyfile(path, dest)
        require(exp.digest(dest) == models[label]['sha256'], 'Kopya farklı')
    np.savez_compressed(FROZEN/'oof.npz', **oof)
    files['data/nihai_hazirlik/oof.npz'] = exp.digest(FROZEN/'oof.npz')
    versions = {k:version(k) for k in ('scikit-learn','numpy','pandas','scipy','joblib','pyarrow')}
    exp.write_json(PLAN, dict(training=meta, versions=versions, files=files, features=list(X), primary='mae',
                              winner='CART', models=models, cv=cv))
    print('Üç model ve beş katın eğitim kayıtları sabitlendi.')


if __name__ == '__main__':
    freeze()
