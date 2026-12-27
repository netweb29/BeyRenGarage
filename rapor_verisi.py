"""Arşivlenmiş eğitim sonuçlarını satır paylaşmadan denetle ve raporla."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from gelistirme import META, ROOT, OUT, PARAMS, K, exp, read, check, training
from shared_pipeline import clean_rows
from ekip_v2 import collect, MEMBERS
from sonuc_v2 import overview, history

def analiz(X, y, folds, runs):
    x = clean_rows(X)
    q = [0, .25, .50, .75, .99, 1]
    h, edges = np.histogram(y, bins=np.geomspace(y.min(),y.max(),45))
    rel = x[['mileage','year','horsepower']].assign(price=y).corr(method='spearman')
    corr = x[exp.NUMERIC].corr(method='spearman')
    pair = corr.where(np.triu(np.ones(corr.shape), k=1).astype(bool)).stack()
    bins = [0,25000,50000,75000,100000,150000,200000,np.inf]
    med = []
    for lo,hi in zip(bins,bins[1:]):
        values = y[(x.mileage>=lo)&(x.mileage<hi)]
        med.append([str(lo//1000)+('+' if np.isinf(hi) else '–'+str(hi//1000)),
                    len(values),float(np.median(values))])
    details = {}
    for member,(data,preds,stats,rec) in runs.items():
        metrics = []
        for r in data['rows']:
            va = folds[r['fold']-1][1]
            e = y[va]-preds[r['model']][va]
            metrics.append([r['fold'],r['model'],len(va),float(abs(e).sum()),
                            float(e@e),float(((y[va]-y[va].mean())**2).sum())])
        errors = {}
        for name in ('RF','ET','CART','Ridge'):
            if name not in preds:
                continue
            err = abs(y-preds[name])
            rows = []
            body = X.body_type.fillna('Bilinmiyor')
            for label,mask in [('Tümü',np.ones(len(y),dtype=bool)),('Mil eksik',x.mileage.isna()),
                ('Mil var',x.mileage.notna()),('2000 öncesi',x.year<2000),('100.000 USD üzeri',y>100000)
                ]+[(key,body==key) for key in sorted(body.unique())]:
                v = err[mask]
                rows.append([label,len(v),float(v.mean()),float(np.median(v)),float(np.quantile(v,.9))])
            large = err>50000
            errors[name] = dict(groups=rows,count=int(large.sum()),
                pct=100*float((err[large]**2).sum()/(err**2).sum()),
                rmse=float(np.sqrt((err**2).mean())), r2=float(1-(err**2).sum()/((y-y.mean())**2).sum()))
        details[member]=dict(sums=metrics,errors=errors,oof_sha256=data['oof_sha256'])
    return dict(n=len(y), quantile=dict(zip(map(str,q),np.quantile(y,q).tolist())),
                missing=(100*x.isna().mean()).round(4).to_dict(),
                rho=rel.price.drop('price').round(4).to_dict(),
                pairs=[[a,b,round(float(pair.loc[a,b]),4)] for a,b in pair.abs().nlargest(5).index],
                expensive=int((y>=500000).sum()), price=[h.tolist(),edges.tolist()],miles=med,
                quotas=[X.body_type.fillna('Bilinmiyor').iloc[va].value_counts().to_dict() for _,va in folds],
                members=details)

def yerel():
    X,y,folds,sig=training()
    runs={m:collect(m,X,y,folds,sig) for m in MEMBERS}
    for k in ('Dummy','Ridge35'):
        np.testing.assert_allclose(runs['beytullah'][1][k],runs['eren'][1][k],rtol=1e-9,atol=1e-6)
    return analiz(X,y,folds,runs),runs

def kaynak_kontrolu(katlar, bilgi, plan):
    """Defterlerin aynı deneyin sonuçlarını kullandığını kontrol eder."""
    imza = katlar["signature"]
    check(imza["engine"] == exp.digest(ROOT / "gelistirme.py"), "Eğitim kodu değişti")
    check(katlar["configs"] == PARAMS, "Orman ayarları değişti")

    # Satır düzeyindeki verileri açmadan yalnız koda ve belgelere bakıyoruz.
    for dosya, beklenen in plan["files"].items():
        if dosya.endswith(".py") or dosya.startswith("docs/"):
            check(exp.digest(ROOT / dosya) == beklenen, "İlk kaynak farklı " + dosya)

    check(bilgi["signature"] == imza, "Eğitim özetinin sürümü farklı")
    check(bilgi["n"] == 120000, "Eğitim sayısı farklı")
    check(sum(bilgi["price"][0]) == bilgi["n"], "Fiyat dağılımı eksik")


def kat_kontrolu(uye, kayit, bilgi, plan):
    """Her katta yedi model ve üyeye ait 30 veya 31 değişken olmalı."""
    modeller = {"Dummy", "Ridge35", "Ridge", "Ridge10", "RF", "ET"}
    modeller.add("OLS" if uye == "beytullah" else "CART")
    check(len(kayit["rows"]) == 35, "Her üye için 35 model sonucu bekleniyor")
    check(len(kayit["search"]) == len(kayit["selected"]) == 5, "Kat sayısı")

    for i in range(5):
        no = i + 1
        check(kayit["search"][i]["fold"] == no, "Kat sırası")
        check(sum(bilgi["quotas"][i].values()) == 24000, "Kat büyüklüğü")
        bulunan = set()
        for satir in kayit["rows"]:
            if satir["fold"] == no:
                bulunan.add(satir["model"])
        check(bulunan == modeller, "Model kapsamı")

        alanlar = kayit["selected"][i]
        check(len(set(alanlar)) == len(alanlar) == K[uye], "Seçilen değişken sayısı")
        check(set(alanlar).issubset(plan["features"]), "Bilinmeyen değişken")


def puan_kontrolu(kayit, toplamlar):
    """Her katın puanını kayıtlı hata toplamlarından tekrar hesaplar."""
    check(len(toplamlar) == 35, "Hata toplamları eksik")
    for satir, toplam in zip(kayit["rows"], toplamlar, strict=True):
        kat, model, n, mutlak, kare, degisim = toplam
        check(kat == satir["fold"] and model == satir["model"], "Kayıt sırası")
        check(n == 24000, "Doğrulama satırı sayısı")
        hesap = [mutlak / n, np.sqrt(kare / n), 1 - kare / degisim]
        eski = [satir["mae"], satir["rmse"], satir["r2"]]
        np.testing.assert_allclose(eski, hesap, rtol=1e-10, atol=1e-10)

        if model in ("RF", "ET"):
            arama = kayit["search"][kat - 1][model]
            puanlar = arama["mae"]
            check(len(puanlar) == 8 and np.isfinite(puanlar).all(), "İç MAE değerleri")
            check(satir["config"] == arama["winner"] == np.argmin(puanlar), "İç seçim")


def hata_gruplarini_kontrol_et(hata, n):
    """Kat toplamları ve birbirini dışlayan iki grup ayrımı aynı MAE'yi vermeli."""
    for model, sonuc in hata["errors"].items():
        satirlar = [t for t in hata["sums"] if t[1] == model]
        check(sum(t[2] for t in satirlar) == n, "Kat dışı ilan sayısı farklı")
        mae = sum(t[3] for t in satirlar) / n
        rmse = np.sqrt(sum(t[4] for t in satirlar) / n)
        gruplar = sonuc["groups"]
        check(gruplar[0][:2] == ["Tümü", n], "Genel hata grubu eksik")
        np.testing.assert_allclose([mae, rmse], [gruplar[0][2], sonuc["rmse"]], rtol=1e-10)
        # Yıl ve fiyat grupları diğerleriyle kesiştiğinden onları toplamıyoruz.
        for parcalar in (gruplar[1:3], gruplar[5:]):
            check(sum(g[1] for g in parcalar) == n, "Grup büyüklükleri farklı")
            agirlikli = sum(g[1] * g[2] for g in parcalar) / n
            np.testing.assert_allclose(agirlikli, mae, rtol=1e-10)


def aday_kontrolu(aday, ozet, imza):
    # Kukla ve 35 alanlı Ridge, karşılaştırma için kullandığımız iki referans.
    adaylar = ozet.drop(index=["Dummy", "Ridge35"])
    kazanan = adaylar["mae"].idxmin()
    check(aday["signature"] == imza, "Aday kaydı farklı")
    check(aday["model"] == kazanan, "Seçilen model farklı")
    if kazanan not in ("RF", "ET"):
        check(aday["params"] == {"model": kazanan}, "Tam eğitim modeli farklı")
        return
    arama = aday["inner"]["results"][kazanan]
    sira = int(np.argmin(arama["mae"]))
    beklenen = PARAMS[sira].copy()
    beklenen["label"] = f"A{sira + 1}"
    check(arama["winner"] == sira and aday["params"] == beklenen, "Tam eğitim ayarı")


def ortak_kontrol(sonuclar):
    """Ortak modeller aynı katlarda aynı puanları vermeli."""
    bir = sonuclar["beytullah"][0]
    iki = sonuclar["eren"][0]
    for i in range(5):
        check(bir["searches"][i]["order"] == iki["searches"][i]["order"], "İç ayrım")
        check(set(bir["selected"][i]) != set(iki["selected"][i]), "Aynı alt küme")

    sutunlar = ["mae", "rmse", "r2"]
    tabanlar = []
    for veri in (bir, iki):
        tablo = pd.DataFrame(veri["rows"])
        ortak = tablo[tablo["model"].isin(["Dummy", "Ridge35"])]
        sirali = ortak.sort_values(["fold", "model"])
        tabanlar.append(sirali[sutunlar].to_numpy())
    np.testing.assert_allclose(tabanlar[0], tabanlar[1], rtol=1e-9)


def oku():
    """İki defter de aynı dört dosyadan başlar. Bu adım model eğitmez."""
    katlar = read(META / "katlar-v2.json")
    bilgi = read(META / "egitim-ozeti.json")
    imza = katlar["signature"]
    plan, ilk_test = history(imza)
    kaynak_kontrolu(katlar, bilgi, plan)

    sonuclar = {}
    for uye in MEMBERS:
        kayit = katlar["members"][uye]
        hata = bilgi["members"][uye]
        kat_kontrolu(uye, kayit, bilgi, plan)
        puan_kontrolu(kayit, hata["sums"])
        hata_gruplarini_kontrol_et(hata, bilgi["n"])
        ozet = overview(pd.DataFrame(kayit["rows"]))
        aday_kontrolu(kayit["candidate"], ozet, imza)

        veri = {
            "member": uye,
            "signature": imza,
            "configs": PARAMS,
            "rows": kayit["rows"],
            "oof_sha256": hata["oof_sha256"],
            "searches": kayit["search"],
            "selected": kayit["selected"],
        }
        sonuclar[uye] = (veri, ozet, kayit["candidate"])

    ortak_kontrol(sonuclar)
    return bilgi, sonuclar, plan, ilk_test


def birebir(a,b):
    if isinstance(a,dict):
        check(a.keys()==b.keys(),'Anahtarlar farklı')
        for k in a: birebir(a[k],b[k])
    elif isinstance(a,list):
        for x,y in zip(a,b,strict=True): birebir(x,y)
    elif isinstance(a,float):
        np.testing.assert_allclose(a,b,rtol=1e-10,atol=1e-10)
    else: check(a==b,'Özet uyuşmuyor')

def yerel_kontrol():
    info,records,_,_=oku()
    reproduced,runs=yerel()
    for m in MEMBERS:
        check(runs[m][0]==records[m][0] and runs[m][3]==records[m][2],'Yerel kayıt farklı')
    birebir(reproduced,{k:info[k] for k in reproduced})
    print('120.000 eğitim satırı, kat tahminleri, iki ortak referans ve 210 ölçü eşleşti.')
