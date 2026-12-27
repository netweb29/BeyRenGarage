"""Eğitimden gelen ölçüleri doğrula, yeni deneyle ilk ölçümü ayrı göster."""
import hashlib
import json
from time import perf_counter

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline

from gelistirme import (exp, K, META, METRICS, OUT, PARAMS, Select, check, inner_split,
                        models, read, ridge, scores, tree, tune, wrapped)

def fmt(x, d=2):
    return f'{x:,.{d}f}'.translate(str.maketrans(',.','.,'))


def validate(data, guesses, y, folds, sig):
    member = data['member']
    check(data['signature']==sig and data['configs']==PARAMS,'Deney sürümü uyuşmuyor')
    check(len(data['rows'])==35 and len(data['searches'])==len(data['selected'])==5,'Eksik kayıt')
    expected = {'Dummy','Ridge35','Ridge','Ridge10',*models(member)}
    check(set(guesses)==expected and all(v.shape==y.shape for v in guesses.values()),'Tahmin kapsamı')
    for i,(tr,va) in enumerate(folds,1):
        inner = data['searches'][i-1]
        check(inner['fold']==i,'İç kat sırası')
        chosen = data['selected'][i-1]
        check(len(set(chosen))==K[member] and set(chosen)<=set(exp.FEATURES),'Seçim hatalı')
        rows = [r for r in data['rows'] if r['fold']==i]
        check(len(rows)==7 and {r['model'] for r in rows}==expected,'Model kapsamı')
        np.testing.assert_allclose(guesses['Dummy'][va], y[tr].mean())
        for row in rows:
            model = row['model']
            check(row['fit_s']>0 and row['prep_s']>=0,'Süre eksik')
            if model in ('RF','ET'):
                losses = inner[model]['mae']
                check(len(losses)==len(PARAMS) and np.isfinite(losses).all() and
                      row['config']==inner[model]['winner']==int(np.argmin(losses)), 'Ayar hatası')
            result = scores(y[va],guesses[model][va])
            for metric in METRICS:
                np.testing.assert_allclose(row[metric], result[metric],rtol=1e-10,atol=1e-10)


def grids(data):
    """Bir satır, bir modelin o katta denenen sekiz ayarını gösterir."""
    satirlar = []
    for kat in data["searches"]:
        for model in ("RF", "ET"):
            sonuc = kat[model]
            secim = sonuc["winner"] + 1
            satir = {"Kat": kat["fold"], "Model": model, "Seçim": f"A{secim}"}
            for no, hata in enumerate(sonuc["mae"], start=1):
                satir[f"A{no}"] = round(hata, 2)
            satirlar.append(satir)
    return pd.DataFrame(satirlar).set_index(["Kat", "Model"])


def overview(frame):
    """Bir modelin beş sonucunu tek satırda özetler."""
    frame = frame.copy()
    frame["seconds"] = frame["fit_s"] + frame["prep_s"]
    gruplar = frame.groupby("model", sort=False)
    ozet = gruplar.mean(numeric_only=True)
    for olcut in METRICS:
        ozet[olcut + "_std"] = gruplar[olcut].std(ddof=1)
    ozet["n"] = ozet["fields"].astype(int)
    return ozet


def selection_chart(data, save=None):
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.7), layout="constrained")
    for ax, model in zip(axes, ("RF", "ET")):
        hatalar = []
        for kat in data["searches"]:
            hatalar.append(kat[model]["mae"])

        # Satırlar katları, sütunlar A1 ile A8 arasındaki ayarları gösteriyor.
        matris = np.array(hatalar)
        en_iyi = matris.argmin(axis=1)
        satir, sutun = matris.shape
        renkler = ax.imshow(matris, aspect="auto", cmap="YlOrBr")
        ax.scatter(en_iyi, np.arange(satir), marker="o", s=45, color="#176887")
        ax.set(title=model + " · İç doğrulama MAE", xlabel="Ayar", ylabel="Dış kat",
               xticks=np.arange(sutun), xticklabels=[f"A{i+1}" for i in range(sutun)],
               yticks=np.arange(satir), yticklabels=[str(i+1) for i in range(satir)])
        fig.colorbar(renkler, ax=ax, label="MAE (USD)")

    fig.suptitle("Mavi noktalar her kattaki en düşük iç MAE değerini gösterir")
    if save is None:
        plt.show()
        plt.close(fig)
    else:
        save(fig, "arama")


def refit_candidate(member, X, y, summary, sig):
    # Yalnız geliştirme için. Beş dış katın kazanan ayarları arasında testle seçim yok.
    name = summary.drop(index=['Dummy','Ridge35']).mae.idxmin()
    start = perf_counter()
    chosen = {}
    if name in ('RF','ET'):
        result, order = tune(member,X,y,np.arange(len(y)),0)
        idx = result[name]['winner']
        est = tree(member,name,idx)
        chosen = dict(label=f'A{idx+1}',**PARAMS[idx])
        audit = dict(order=order,results=result)
    else:
        est = ridge(10. if name=='Ridge10' else 1.) if name.startswith('Ridge') else models(member)[name]
        audit = {}
        chosen = dict(model=name)
    model = Pipeline([('select',Select(member)),('reg',wrapped(est))]).fit(X,y)
    elapsed = perf_counter()-start
    out = OUT/member
    path = out/'aday_v2.joblib'
    joblib.dump(model,path,compress=2)
    test_rows = X.iloc[:100]
    np.testing.assert_allclose(model.predict(test_rows),joblib.load(path).predict(test_rows))
    details = dict(member=member,signature=sig,primary='mae',model=name,params=chosen,
                   seconds=elapsed,inner=audit,selected=model.named_steps['select'].selected_,
                   model_sha256=exp.digest(path), cv_sha256=exp.digest(out/'cv.json'))
    (out/'aday_v2.json').write_text(json.dumps(details,indent=2,allow_nan=False),encoding='utf8')
    return name,model,chosen


def importance(model,save):
    sel = model.named_steps['select']
    reg = model.named_steps['reg'].regressor_
    if hasattr(reg,'feature_importances_'):
        imp = pd.Series(reg.feature_importances_,index=sel.parent_).groupby(level=0).sum()*100
        unit = 'Log hedefte safsızlık azalmasının payı (%)'
    else:
        names = sel.prep_.named_steps['prepare'].get_feature_names_out()[sel.mask_]
        imp = pd.Series({k.split('__',1)[1]:v for k,v in zip(names,reg.coef_) if k.startswith('numeric__')})
        unit = 'Bir standart sapma başına log fiyat katsayısı'
    first = imp.loc[imp.abs().nlargest(8).index].iloc[::-1]
    fig,ax = plt.subplots(figsize=(8,3.7),layout='constrained')
    ax.barh(first.index,first.values,color='#00796f')
    ax.set(xlabel=unit,ylabel='Kaynak alan',title=type(reg).__name__+' · Öne çıkan sekiz alan')
    save(fig,'onem')
    print('En yüksek üç değer',', '.join(f'{k} {fmt(v,3)}' for k,v in first.iloc[::-1].head(3).items()))


def errors(X,y,pred,name,save):
    from IPython.display import display
    e = y-pred
    err = abs(e)
    body = X.body_type.fillna('Bilinmiyor')
    rows = []
    for label,mask in [('Tümü',np.ones(len(y),bool)),('Mil eksik',X.mileage.isna()),
                       ('Mil var',X.mileage.notna()),('2000 öncesi',X.year.astype(int)<2000),
                       ('100.000 USD üzeri',y>100000)]+[(key,body==key) for key in sorted(body.unique())]:
        values = err[mask]
        if len(values):
            rows.append([label,len(values),values.mean(),np.median(values),np.quantile(values,.90)])
    display(pd.DataFrame(rows,columns=['Grup','Adet','MAE (USD)','Medyan |hata| (USD)','P90 (USD)']).set_index('Grup').round(2))
    print('Birleşik kat dışı', {k:round(v,4) for k,v in scores(y,pred).items()})
    print(f'50.000 USD üzeri {sum(err>50000)} hatanın kareli payı %{fmt(100*np.sum(e[err>50000]**2)/np.sum(e**2))}')
    fig,ax=plt.subplots(figsize=(9,4.3),layout='constrained')
    ax.scatter(pred,e,s=3,alpha=.17,color='#216286',rasterized=True)
    ax.axhline(0,color='#bf521f')
    ax.set_xscale('symlog',linthresh=500)
    ax.set_yscale('symlog',linthresh=1000)
    ax.set_yticks([-100000,-10000,-1000,0,1000,10000,100000,1000000])
    ax.margins(x=.06,y=.12)
    ax.set(title=name+' · Dış doğrulama artıkları',xlabel='Tahmin (USD, simetrik log)',
           ylabel='Gözlem − tahmin (USD, simetrik log)')
    save(fig,'hatalar')


def history(sig):
    file = META/'nihai_sonuc.json'
    check(exp.digest(file)=='def8c1e11eba1daa16fe8f022e0b771cefb8f9a6dbfaa7f5848584abb7a2b45c','Özet değişti')
    old = read(file)
    plan = read(META/'nihai_plan.json')
    check(old['plan_sha256']==exp.digest(META/'nihai_plan.json') and old['rows']==30000,'Özet planı')
    check(all(sig[k]==v for k,v in plan['training'].items()),'Ayrım veya ilk sürüm farklı')
    return plan,old


def compare(data, plan):
    """Aynı dış katlarda ayar değişince MAE ne kadar azaldı?"""
    once = plan["cv"][data["member"]]
    sonra = overview(pd.DataFrame(data["rows"]))
    satirlar = []
    for model in ("RF", "ET"):
        ilk = once[model]["mae"]
        yeni = sonra.loc[model, "mae"]
        azalma = ilk - yeni
        yuzde = 100 * (1 - yeni / ilk)
        satirlar.append([model, ilk, yeni, azalma, yuzde])

    sutunlar = ["Model", "İlk MAE (USD)", "Yeni MAE (USD)", "Azalma (USD)", "Azalma (%)"]
    return pd.DataFrame(satirlar, columns=sutunlar).set_index("Model").round(2)


def cv_metni(tablo, satir, olcut):
    # Hatalarda küçük, R² için büyük değer daha iyi.
    deger = satir[olcut]
    sapma = satir[olcut + "_std"]
    if olcut == "r2":
        en_iyi = tablo[olcut].max()
        basamak = 6 if abs(deger) < 0.0001 else 4
    else:
        en_iyi = tablo[olcut].min()
        basamak = 2

    yildiz = "★ " if deger == en_iyi else ""
    return yildiz + fmt(deger, basamak) + " ± " + fmt(sapma, basamak)


def test_metni(donem, model, finalist, kayit):
    """İlk deneyde yalnız kukla ve o üyenin adayı test edildi."""
    if donem != "İlk plan" or model not in ("Dummy", finalist):
        return "—"

    puanlar = kayit["scores"]
    degerler = []
    for olcut in METRICS:
        deger = puanlar[model][olcut]
        diger = "Dummy" if model == finalist else finalist
        karsi = puanlar[diger][olcut]
        iyi = deger >= karsi if olcut == "r2" else deger <= karsi
        basamak = 6 if olcut == "r2" else 2
        isaret = "★ " if iyi else ""
        degerler.append(isaret + fmt(deger, basamak))
    return " / ".join(degerler)


def yorum_yaz(uye, tablo, aday):
    hata = tablo.loc[aday, "mae"]
    egitim = tablo.loc[aday, "train_mae"]
    kazanc = 100 * (1 - hata / tablo.loc["Dummy", "mae"])
    fark = hata - egitim
    yorum = f"Beş katta **{aday}** ile kuklaya göre ortalama mutlak hatayı %{fmt(kazanc)} azalttım. "
    yorum += f"Doğrulama hatası eğitim hatasından {fmt(fark)} USD (%{fmt(100*fark/egitim)}) daha yüksekti. "
    if uye == "beytullah":
        maliyet = tablo.loc["Ridge", "mae"] - tablo.loc["Ridge35", "mae"]
        yon = "arttı" if maliyet > 0 else "azaldı"
        yorum += f"Pearson ile beş alanı çıkarınca Ridge’in MAE’si {fmt(abs(maliyet))} USD {yon}. "
    else:
        azalma = tablo.loc["CART", "mae"] - hata
        if aday == "CART":
            yorum += "Kişisel adaylar arasında en düşük MAE’yi CART verdi. "
        else:
            yorum += f"Aynı katlarda {aday}, CART’tan ortalama {fmt(azalma)} USD daha az hata yaptı. "
    return yorum + "İlk testten önce ana model olarak CART’ı seçtik. Random Forest ve Extra Trees’in yeni ayarlarını yalnızca eğitim verisinde değerlendirdik."


def finish(data, plan, old, chosen, *, tekrar=False):
    """Defterin son tablosu ve o üyeye ait kısa yorum."""
    uye = data["member"]
    ilk = pd.DataFrame.from_dict(plan["cv"][uye], orient="index")
    yeni = overview(pd.DataFrame(data["rows"]))

    # İlk deneydeki kişisel adayları yalnız o dönemin doğrulamasından bul.
    finalist = ilk.drop(index=["Dummy", "Ridge35"])["mae"].idxmin()
    yontem = "Pearson" if uye == "beytullah" else "Ağaç"
    check(finalist in plan["models"] and finalist in old["scores"], "İlk aday kaydı eksik")

    adlar = {"Ridge": "Ridge α=1", "Ridge10": "Ridge α=10", "Ridge35": "Tam Ridge"}
    secimler = {"Dummy": "Yok", "Ridge35": "Tümü"}
    satirlar = []
    baslik = "Bu çalıştırma" if tekrar else "Yeni ÇD"
    for donem, tablo in [(baslik, yeni), ("İlk plan", ilk)]:
        for model, satir in tablo.iterrows():
            secim = secimler.get(model, yontem)
            hazirlik = "—"
            arama = "—"
            if donem == baslik:
                hazirlik = fmt(satir["prep_s"], 3)
                uyum = fmt(satir["fit_s"], 3)
                if model in ("RF", "ET"):
                    arama = fmt(satir["search_s"], 2)
            else:
                uyum = fmt(satir["seconds"], 3)

            satirlar.append({
                "Deney": donem,
                "Model": adlar.get(model, model),
                "Seçim": f"{secim} ({int(satir['n'])})",
                "MAE (USD) ↓": cv_metni(tablo, satir, "mae"),
                "RMSE (USD) ↓": cv_metni(tablo, satir, "rmse"),
                "R² ↑": cv_metni(tablo, satir, "r2"),
                "Eğitim MAE (USD)": fmt(satir["train_mae"]),
                "Hazırlık (sn)": hazirlik,
                "Uyum¹ (sn)": uyum,
                "Arama (sn)": arama,
                "İlk test MAE / RMSE / R²": test_metni(donem, model, finalist, old),
            })

    sonuc = pd.DataFrame(satirlar).set_index(["Deney", "Model"])
    return sonuc, yorum_yaz(uye, yeni, chosen)
