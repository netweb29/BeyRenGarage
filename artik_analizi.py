"""Şekil 7. CART'ın eğitimdeki kat dışı artıklarını tahmin fiyatına göre özetler."""
from pathlib import Path
import json

import numpy as np

ROOT = Path(__file__).resolve().parent
OZET = ROOT / 'docs' / 'cart-artik.json'


def ozetle(fiyat, tahmin):
    """Yalnız eğitimdeki 120.000 kat dışı tahmin. Aralıklarda alt sınır dahil."""
    y = np.asarray(fiyat, dtype=float)
    p = np.asarray(tahmin, dtype=float)
    if y.shape != (120000,) or p.shape != y.shape or not np.isfinite(y - p).all() or (p < 0).any():
        raise ValueError('Eğitim fiyatları ile kat dışı tahminler uyuşmuyor.')
    sonuc = []
    for alt in range(0, 60000, 10000):
        ust = alt + 10000 if alt < 50000 else None
        maske = (p >= alt) & (p < (ust or np.inf))
        fark = y[maske] - p[maske]
        q1, medyan, q3 = np.quantile(fark, [.25, .5, .75], method='linear')
        sonuc.append(dict(alt_usd=alt, ust_usd=ust, adet=len(fark),
                          q1_usd=round(float(q1), 4), medyan_usd=round(float(medyan), 4),
                          q3_usd=round(float(q3), 4), tahmin_yuksek=int((fark < 0).sum())))
    return sonuc


def oku():
    gruplar = json.loads(OZET.read_text(encoding='utf-8'))
    if len(gruplar) != 6 or sum(g['adet'] for g in gruplar) != 120000:
        raise ValueError('Eğitim grupları eksik.')
    for i, g in enumerate(gruplar):
        if (g['alt_usd'] != i * 10000 or g['ust_usd'] != ((i+1) * 10000 if i < 5 else None)
                or not g['q1_usd'] <= g['medyan_usd'] <= g['q3_usd']
                or not 0 <= g['tahmin_yuksek'] <= g['adet']):
            raise ValueError('Geçersiz fiyat grubu.')
    return gruplar


def grafik(gruplar):
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter
    x = np.arange(len(gruplar))
    q1, med, q3 = (np.array([g[k] for g in gruplar]) for k in ('q1_usd', 'medyan_usd', 'q3_usd'))
    fig, ax = plt.subplots(figsize=(9.0, 3.35), layout='constrained')
    ax.set_title('CART tahminlerine göre medyan artık ve orta %50', loc='left',
                 fontsize=14, color='#1f3864', weight='bold')
    ax.grid(axis='y', color='#dde6ee')
    ax.axhline(0, color='#546879', ls='--', lw=1)
    ax.errorbar(x, med, yerr=[med-q1, q3-med], fmt='o', capsize=6, lw=2.3,
                color='#0f6e6e', markersize=7, markerfacecolor='#1f3864')
    ax.set_xticks(x, ['0–10', '10–20', '20–30', '30–40', '40–50', '50 ve üzeri'])
    ax.set_xlabel('Tahmin edilen ilan fiyatı (bin USD)')
    ax.set_ylabel('İlan fiyatı − tahmin (USD)')
    ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f'{y:,.0f}'.replace(',', '.')))
    ax.spines[['top', 'right']].set_visible(False)
    ax.margins(x=.085, y=.08)
    return fig


if __name__ == '__main__':
    fig = grafik(oku())
    fig.savefig(ROOT / 'docs' / 'sekil-7.png', dpi=180)

