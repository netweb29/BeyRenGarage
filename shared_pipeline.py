"""BeyRenGarage: ham ilan sütunlarından USD tahminine. Dosya okumaz, model kaydetmez."""
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import TransformedTargetRegressor
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import LinearRegression, Ridge, Lasso
from sklearn.tree import DecisionTreeRegressor

import experiment as exp


def clean_rows(frame):
    """Yalnızca satır içi kurallar. Girdi, birimleri henüz ayrıştırılmamış ham ilanlardır."""
    exp.require(isinstance(frame, pd.DataFrame) and frame.columns.is_unique,
                "Benzersiz sütun adları olan bir DataFrame gerekli")
    missing = sorted(set(exp.FEATURES) - set(frame.columns))
    exp.require(not missing, f"Eksik ham sütunlar: {missing}")
    raw = frame[exp.FEATURES].astype("str")
    # Tamamen boş sütunların metin dönüşümünde de eksik olarak kalmasını sağla.
    x = exp.predictors(raw)
    x.loc[x.front_legroom.eq(0), "front_legroom"] = np.nan
    x.loc[x.back_legroom.eq(0) & x.maximum_seating.ge(4), "back_legroom"] = np.nan
    for col in ("engine_displacement", "fuel_tank_volume"):
        x.loc[x.fuel_type.eq("electric") & x[col].isna(), col] = 0.
    return x


class ListingPreparation(TransformerMixin, BaseEstimator):
    """Her fit yalnız o eğitim katının eksiklik oranlarını ve medyanlarını öğrenir."""
    def __init__(self, indicators=True):
        self.indicators = indicators

    def fit(self, X, y=None):
        x = clean_rows(X)
        self.numeric_ = exp.numeric_columns(x)
        self.categories_ = exp.categorical_columns(x)
        self.selected_ = self.numeric_ + self.categories_
        exp.require(len(self.selected_) >= 30, "30'dan az kullanılabilir girdi")
        self.flags_ = [c for c in self.numeric_ if self.indicators and x[c].isna().any()]
        self.global_ = x[self.numeric_].median()
        self.levels_ = []
        # Her sütunda en az 30 bilinen değer. Az gözlem varsa daha geniş gruba dön.
        for depth in (3, 2, 1):
            keys = ["make_name", "model_name", "year"][:depth]
            if not set(keys).issubset(self.selected_):
                continue
            group = x.groupby(keys)[self.numeric_]
            self.levels_.append((keys, group.median().where(group.count().ge(30))))
        return self

    def transform(self, X):
        x = clean_rows(X)
        out = x[self.selected_].copy()
        for col in self.flags_:
            out["missing_" + col] = x[col].isna().astype(float)
        values = x[self.numeric_].copy()
        for keys, table in self.levels_:
            lookup = x[keys[0]] if len(keys) == 1 else pd.MultiIndex.from_frame(x[keys])
            medians = table.reindex(lookup)
            medians.index = x.index
            values = values.fillna(medians)
        out[self.numeric_] = values.fillna(self.global_)
        return out


def _numeric(x):
    return [c for c in exp.NUMERIC if c in x]


def _categories(x):
    return [c for c in exp.CATEGORICAL + exp.BINARY if c in x]


def _flags(x):
    return [c for c in x if c.startswith("missing_")]


def build_model(name):
    """Her çağrıda bağımsız, eğitilmemiş model döndürür. Hedef ham USD fiyatıdır."""
    if name == "baseline":
        return DummyRegressor(strategy="mean")
    models = {
        "linear": LinearRegression(),
        "tree": DecisionTreeRegressor(max_depth=24, min_samples_leaf=10,
                                      min_samples_split=2, ccp_alpha=0., random_state=42),
        "ridge": Ridge(alpha=1., solver="lsqr", tol=1e-7, max_iter=5000),
        "lasso": Lasso(alpha=3e-6, max_iter=20000, tol=1e-4),
    }
    exp.require(name in models, f"Bilinmeyen model: {name}")
    linear = name != "tree"
    pipeline = exp.model_pipeline(models[name], scale=linear)
    # Seçim yukarıda, doldurma öncesi öğrenildi. Tahmin verisinde tekrar seçim yapılmaz.
    prep = pipeline.named_steps["prepare"]
    numeric, categorical = prep.transformers
    prep.transformers = [("numeric", numeric[1], _numeric),
                         ("categorical", categorical[1], _categories)]
    if linear:
        prep.transformers.append(("missing", "passthrough", _flags))
    pipeline.steps.insert(0, ("listing", ListingPreparation(indicators=linear)))
    return TransformedTargetRegressor(regressor=pipeline, func=np.log1p, inverse_func=np.expm1)
