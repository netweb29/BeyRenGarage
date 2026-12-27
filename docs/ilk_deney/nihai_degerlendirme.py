"""BeyRenGarage. Varsayılan işlem yalnızca eğitim kayıtlarını denetler."""
import argparse
import csv
import hashlib
import io
import json
from importlib.metadata import version
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from cv_results import ROOT, NAMES, candidate, comparison, load_train
from modelleme import exp, scores
from ortak_ayrim import sha

require = exp.require
PLAN = ROOT / 'docs/nihai_plan.json'
DATA = ROOT / 'data/ortak'
FROZEN = ROOT / 'data/nihai_hazirlik'
OUT = DATA / 'nihai_tek_sefer'
ROLES = {'beytullah': 'Ridge', 'eren': 'CART'}
LABELS = ['Dummy', 'Ridge', 'CART']
KEYS = ['mae', 'rmse', 'r2']


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def load_frozen(label, expected):
    # Yalnız yerel, önceden sabitlenen baytları aç. Yeniden dosyadan yükleme yok.
    payload = (FROZEN / (label + '.joblib')).read_bytes()
    require(hashlib.sha256(payload).hexdigest() == expected, f'{label} imzası değişti')
    return joblib.load(io.BytesIO(payload))


def preflight():
    require(__debug__, 'Denetim için Python -O kullanmayın')
    plan = read(PLAN)
    for package, expected in plan['versions'].items():
        require(version(package) == expected, f'Paket sürümü farklı: {package}')
    for name, expected in plan['files'].items():
        require(exp.digest(ROOT / name) == expected, f'Dosya değişti: {name}')
    split = read(DATA / 'split.json')
    require({k:v for k,v in split.items() if k != 'train_sha256'} == read(ROOT/'docs/bolme.json'),
            'Ayrım kayıtları tutarsız')
    require((split['train_rows'], split['reserved_rows'], split['seed'], split['sample_seed'],
             split['stratify'], split['raw_rows']) == (120000,30000,42,445,'body_type',3000040),
            'Ortak ayrım farklı')
    X, y, folds, meta = load_train()
    require(meta == plan['training'] and plan['primary'] == 'mae' and plan['winner'] == 'CART',
            'Eğitim, kat veya seçim kaydı değişti')
    require(list(X) == exp.FEATURES == plan['features'] and len(set(X)) == 35
            and not exp.FORBIDDEN.intersection(X), 'Geçersiz girdi')
    models = {k: load_frozen(k, plan['models'][k]['sha256']) for k in LABELS}
    base = models['Dummy']
    require(type(base) is type(candidate('beytullah','Dummy',1.)) and base.strategy == 'mean',
            'Kukla model farklı')
    np.testing.assert_allclose(base.constant_, y.mean(), rtol=1e-12)
    for role, label in ROLES.items():
        model = models[label]
        select = model.named_steps['select']
        target = model.named_steps['reg']
        expected = candidate(role, label, 1.).named_steps['reg'].regressor
        reg = target.regressor_
        require(type(reg) is type(expected) and reg.get_params() == expected.get_params()
                and target.func is np.log1p and target.inverse_func is np.expm1,
                f'{label} ayarları değişti')
        require(select.member == role and select.selected_ == plan['models'][label]['selected']
                and set(select.parent_) == set(select.selected_) <= set(X)
                and len(set(select.selected_)) == (30 if role == 'beytullah' else 31),
                f'{label} alanları değişti')
    return plan, split, models, X, y, folds


def predict(models, X):
    require(list(X) == exp.FEATURES and list(models) == LABELS, 'Beklenmeyen alan veya model')
    predictions = {}
    for label, model in models.items():
        p = np.asarray(model.predict(X), dtype=float)
        require(p.shape == (len(X),) and np.isfinite(p).all(), f'{label} tahmin hatası')
        predictions[label] = p
    return predictions


def metrics(y, predictions):
    result = {k: scores(y, predictions[k]) for k in LABELS}
    ref = result['Dummy']['mae']
    require(ref > 0, 'Kukla MAE sıfır')
    for row in result.values():
        require(np.isfinite([row[k] for k in KEYS]).all(), 'Geçersiz skor')
        row['gain_pct'] = 100 * (1 - row['mae']/ref)
        row['goal_20pct'] = bool(row['gain_pct'] >= 20)
    return result


def rehearsal():
    plan, split, models, X, y, folds = preflight()
    # 120 bin satırda eğitilmiş nesnelerin çalışma kontrolü. Başarı skoru değildir.
    probe = X.iloc[:256]
    a = predict(models, probe)
    b = predict(models, probe.iloc[::-1])
    for label in LABELS:
        np.testing.assert_allclose(a[label], b[label][::-1], rtol=1e-9, atol=1e-6)
    # Başarı ölçümü için yalnız kat dışı tahminleri kullan.
    with np.load(FROZEN/'oof.npz', allow_pickle=False) as data:
        by_fold = []
        for i, (tr, va) in enumerate(folds, 1):
            np.testing.assert_array_equal(data['fold'][va], i)
            np.testing.assert_allclose(data['Dummy'][va], y[tr].mean())
            by_fold.append(metrics(y[va], {k:data[k][va] for k in LABELS}))
    print('Eğitim içi 5 kat | 96.000 eğitim + 24.000 doğrulama | ortalama ± örnek std')
    for label in LABELS:
        role = 'eren' if label == 'CART' else 'beytullah'
        reference = plan['cv'][role][label]
        fields = []
        for k in KEYS:
            vals = [fold[label][k] for fold in by_fold]
            pair = [np.mean(vals), np.std(vals, ddof=1)]
            np.testing.assert_allclose(pair, [reference[k],reference[k+'_std']], atol=1e-10)
            d = 6 if k=='r2' else 2
            fields.append(f'{k} {pair[0]:.{d}f} ± {pair[1]:.{d}f}')
        print(label, ' | '.join(fields))
    print('Prova tamamlandı. Nihai ölçüm yapılmadı.')


def validate_positions(indices, split):
    require(indices.shape == (split['reserved_rows'],) and indices.dtype.kind in 'iu'
            and len(np.unique(indices)) == len(indices) and int(indices.min()) >= 0
            and int(indices.max()) < split['raw_rows'] and sha(indices) == split['reserved_index_sha256'],
            'İndeksler ayrım kaydına uymuyor')


def extract(source, indices, split, train_ids, header):
    """Yalnız izinli ölçümde. Sıra numarası, başlık hariç mantıksal CSV kaydıdır."""
    validate_positions(indices, split)
    wanted = set(indices.tolist())
    fields = exp.FEATURES + ['price'] + exp.IDS
    positions = dict.fromkeys(train_ids['listing_id'])
    csv.field_size_limit(32*1024*1024)
    rows = {}
    before = source.stat()
    with source.open(encoding='utf-8-sig', newline='') as stream:
        records = csv.reader(stream)
        require(next(records) == header and len(set(header)) == len(header) == 66, 'CSV şeması farklı')
        pos = [header.index(c) for c in fields]
        listing, vin, new = map(header.index, ['listing_id','vin','is_new'])
        count = 0
        for idx, row in enumerate(records):
            count += 1
            require(len(row) == 66, 'CSV sütun sayısı değişti')
            key = row[listing].strip().upper()
            if key in positions and positions[key] is None and row[new].lower() == 'false':
                positions[key] = (idx, row[vin].strip().upper())
            if idx in wanted:
                require(row[new].lower() == 'false', 'İkinci el filtresi tutarsız')
                rows[idx] = [row[p] or None for p in pos]
    after = source.stat()
    require((before.st_size,before.st_mtime_ns) == (after.st_size,after.st_mtime_ns)
            and count == split['raw_rows'] and len(rows) == len(indices), 'Eksik veya değişen kaynak')
    require(len(positions) == len(train_ids) == split['train_rows'] and all(positions.values()),
            'Kaynakta eğitim kimlikleri eksik')
    order, vins = zip(*positions.values())
    require(sha(order) == split['train_index_sha256'] and list(vins) == train_ids.vin.tolist(),
            'Kaynak sırası veya eğitim kimlikleri farklı')
    frame = pd.DataFrame([rows[int(i)] for i in indices], columns=fields)
    for k in exp.IDS:
        frame[k] = frame[k].str.strip().str.upper()
        require(frame[k].notna().all() and frame[k].ne('').all() and frame[k].is_unique,
                f'Geçersiz veya tekrarlı {k}')
    exp.verify_disjoint(train_ids, frame)
    quotas = {k:v-split['train_quotas'][k] for k,v in split['sample_quotas'].items()}
    require(frame.body_type.fillna('Bilinmiyor').value_counts().to_dict() == {k:v for k,v in quotas.items() if v},
            'Kasa tipi dağılımı farklı')
    return frame

def tables(plan, result):
    # Aynı kukla ölçümünü iki tabloda da göster. Eren'in Ridge satırı farklı bir modeldir.
    for role, chosen in ROLES.items():
        summary = pd.DataFrame.from_dict(plan['cv'][role], orient='index')
        table = comparison(summary)
        for name in ('Dummy', chosen):
            s = result['scores'][name]
            table.loc[NAMES[name], 'Test MAE / RMSE / R²'] = (
                f"{s['mae']:.2f} / {s['rmse']:.2f} / {s['r2']:.6f}")
        yield role, table


def report():
    # Yalnız kayıtlı toplu sonuç. Model veya ilan okumaz.
    result = read(OUT/'sonuc.json')
    require(result['plan_sha256'] == exp.digest(PLAN), 'Plan farklı')
    return dict(tables(read(PLAN), result))


def score_once(models, frame):
    preds = predict(models, frame.loc[:, exp.FEATURES].copy())
    return metrics(exp.target(frame), preds)


def lock(directory):
    # Hata olsa dahi kilidi silme. İkinci bir süreç aynı anda başlayamaz.
    directory.mkdir(exist_ok=False)


def authorize(approval):
    require(approval == 'TEK-SEFER-UC-MODEL', 'Açık onay gerekli')


def final(source, approval):
    authorize(approval)
    require(not OUT.exists(), 'Ölçüm daha önce başlatıldı. Tekrar çalıştırılamaz.')
    signature = exp.digest(PLAN)
    plan, split, models, X, y, folds = preflight()
    train_ids = pd.read_parquet(DATA/'train.parquet', columns=exp.IDS)
    header = list(read(ROOT/'docs/train_schema.json')['missing'])
    require(source.is_file() and source.suffix.lower() == '.csv', 'Ham CSV bekleniyor')
    require(signature == exp.digest(PLAN), 'Plan değişti')
    # Tek proje kökünde ikinci çalıştırmayı engelle. Hata olsa bile kilit korunur.
    lock(OUT)
    indices = np.load(DATA/'reserved_indices.npy', allow_pickle=False)
    frame = extract(source, indices, split, train_ids, header)
    result = dict(plan_sha256=signature, rows=len(frame), primary='mae', winner=plan['winner'],
                  scores=score_once(models, frame))
    exp.write_json(OUT/'sonuc.json', result)
    for role, table in tables(plan, result):
        table.to_csv(OUT/f'{role}.csv', encoding='utf-8-sig', mode='x')
    print('Ölçüm kaydedildi.', OUT)


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='mode')
    sub.add_parser('prova')
    sub.add_parser('tablo')
    real = sub.add_parser('nihai')
    real.add_argument('--kaynak', type=Path, required=True)
    real.add_argument('--onay', required=True)
    args = parser.parse_args()
    if args.mode == 'nihai':
        final(args.kaynak, args.onay)
    elif args.mode == 'tablo':
        for role, table in report().items():
            print(role, table.to_string(), sep='\n')
    else:
        rehearsal()


if __name__ == '__main__':
    main()
