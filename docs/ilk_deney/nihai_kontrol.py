"""Küçük eğitim örneğiyle sızıntı ve hata denetimleri. Gerçek ölçüm komutu çağrılmaz."""
import csv
import sys
import tempfile
from pathlib import Path

import nihai_degerlendirme as n
import numpy as np
import pandas as pd


def reject(action, reason):
    try:
        action()
    except (ValueError, FileExistsError) as err:
        n.require(reason in str(err), f'Beklenmedik hata {err}')
        return
    raise AssertionError(f'Beklenen engel çalışmadı {reason}')


def check():
    # Bu süreçte izin verilen proje verileri yalnız eğitim tablosu ve eğitim çıktılarıdır.
    allowed = {n.DATA/'train.parquet', n.DATA/'split.json', n.FROZEN/'oof.npz',
               *(n.FROZEN/f'{label}.joblib' for label in n.LABELS)}
    opened = set()
    def guard(event, args):
        if event != 'open' or not isinstance(args[0], str):
            return
        path = Path(args[0]).absolute()
        if path.is_relative_to(n.ROOT/'data'):
            if path not in allowed:
                raise PermissionError('Prova kapsamı dışında dosya')
            opened.add(path.name)
    sys.addaudithook(guard)
    n.rehearsal()
    plan, split, models, X, y, folds = n.preflight()
    reject(lambda: n.load_frozen('CART','0'*64), 'imzası değişti')
    raw = pd.read_parquet(n.DATA/'train.parquet').iloc[:100].copy()
    reject(lambda: n.predict(models, raw), 'Beklenmeyen alan')
    header = list(n.read(n.ROOT/'docs/train_schema.json')['missing'])
    # Dosya okuma yolunu eğitim satırlarından üretilen küçük bir CSV ile sına.
    ids = raw.iloc[:60][n.exp.IDS].copy()
    idx = np.arange(99,59,-1)
    train = raw.iloc[:60].body_type.fillna('Bilinmiyor').value_counts().to_dict()
    sample = raw.body_type.fillna('Bilinmiyor').value_counts().to_dict()
    mini = dict(raw_rows=len(raw), train_rows=len(ids), reserved_rows=len(idx),
                train_index_sha256=n.sha(np.arange(60)), reserved_index_sha256=n.sha(idx),
                sample_quotas=sample, train_quotas={k:train.get(k,0) for k in sample})
    reject(lambda: n.validate_positions(idx[::-1], mini), 'İndeksler')
    reject(lambda: n.validate_positions(np.repeat(idx[0],len(idx)), mini), 'İndeksler')
    with tempfile.TemporaryDirectory() as tmp:
        reject(lambda: n.authorize(''), 'Açık onay')
        dummy_lock = Path(tmp)/'deneme'
        n.lock(dummy_lock)
        try:
            n.lock(dummy_lock)
        except FileExistsError:
            pass
        else:
            raise AssertionError('İkinci çalıştırma engellenmedi')
        path = Path(tmp)/'egitim_100.csv'
        def fixture(data):
            data = data.assign(is_new='False', description='örnek, iki\nsatır')
            with path.open('w', encoding='utf-8-sig',newline='') as f:
                writer = csv.writer(f)
                writer.writerow(header)
                writer.writerows(data.reindex(columns=header).fillna('').to_numpy())
            return n.extract(path, idx, mini, ids, header)
        frame = fixture(raw)
        pd.testing.assert_frame_equal(frame, raw.iloc[idx][frame.columns].reset_index(drop=True),
                                      check_dtype=False)
        for k in n.exp.IDS:
            crossed = raw.copy()
            crossed.loc[99,k] = raw.loc[0,k]
            reject(lambda: fixture(crossed), 'Overlap in '+k)
            duplicate = raw.copy()
            duplicate.loc[99,k] = raw.loc[98,k]
            reject(lambda: fixture(duplicate), 'tekrarlı '+k)
        swapped = raw.copy()
        swapped.iloc[[0,1]] = raw.iloc[[1,0]].to_numpy()
        reject(lambda: fixture(swapped), 'Kaynak sırası')
    # İzleme nesneleri fit çağrısına izin vermez. Sadece girdi listesini ve çağrı sayısını izle.
    calls = []
    class Spy:
        def __init__(self, name):
            self.name = name
        def predict(self, data):
            n.require(list(data) == n.exp.FEATURES and not n.exp.FORBIDDEN.intersection(data),
                      'Yasaklı girdi')
            calls.append(self.name)
            return models[self.name].predict(data)
    spies = {k:Spy(k) for k in n.LABELS}
    # Bunlar eğitim satırlarıdır. Elde edilen sayılar kaydedilmez veya raporlanmaz.
    scored = n.score_once(spies, frame)
    n.require(calls == n.LABELS, 'Model birden fazla kez çağrıldı')
    for role, table in n.tables(plan, {'scores':scored}):
        filled = table.index[table['Test MAE / RMSE / R²']!='—'].tolist()
        n.require(filled == [n.NAMES['Dummy'],n.NAMES[n.ROLES[role]]], 'Yanlış tablo satırı')
    reject(lambda: n.score_once(spies,frame.assign(price='')), 'Invalid target')
    print('Eğitim örneği, yasaklı alan, sıra, indeks, VIN, ilan, fiyat, model ve tablo kontrolleri geçti.')
    print('Python open denetimi', sorted(opened))


if __name__ == '__main__':
    check()
