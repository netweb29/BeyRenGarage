"""Prepare, fit and evaluate the used-car experiment in that order."""

import argparse
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.model_selection import GroupKFold, GroupShuffleSplit, GridSearchCV
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeRegressor

SEED = 42
SIZE = 150_000
IDS = ["vin", "listing_id"]
TARGET = "price"
NUMERIC = [
    "mileage", "year", "engine_displacement", "city_fuel_economy",
    "highway_fuel_economy", "horsepower", "back_legroom", "front_legroom",
    "fuel_tank_volume", "height", "length", "width", "wheelbase",
    "maximum_seating", "owner_count", "seller_rating", "torque",
]
CATEGORICAL = [
    "make_name", "model_name", "body_type", "fuel_type", "wheel_system",
    "transmission", "engine_cylinders", "city", "listing_color",
    "interior_color", "trim_name",
]
BINARY = [
    "fleet", "frame_damaged", "has_accidents", "isCab", "salvage",
    "theft_title", "franchise_dealer",
]
FEATURES = NUMERIC + CATEGORICAL + BINARY
UNITS = dict.fromkeys(
    ["back_legroom", "front_legroom", "height", "length", "width", "wheelbase"], "in"
)
UNITS.update(fuel_tank_volume="gal", maximum_seating="seats")
FORBIDDEN = {
    *IDS, TARGET, "savings_amount", "daysonmarket", "listed_date", "description",
    "main_picture_url", "major_options", "sp_id", "sp_name", "is_new",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def write_json(path, payload):
    with path.open("x", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2, allow_nan=False)


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def read_chunks(source, columns):
    return pd.read_csv(source, usecols=columns, dtype=str, chunksize=75_000)


def verify_disjoint(first, second):
    for key in IDS:
        require(not set(first[key]).intersection(second[key]), f"Overlap in {key}")


def proportions(series):
    return series.value_counts(normalize=True).sort_index().to_dict()


def prepare(source, output):
    output.mkdir(parents=True, exist_ok=False)
    metadata = []
    total = 0
    for chunk in read_chunks(source, IDS + ["body_type", "is_new"]):
        total += len(chunk)
        metadata.append(chunk.loc[chunk["is_new"].str.lower().eq("false")].drop(columns="is_new"))
    used = pd.concat(metadata)
    del metadata
    require(used[IDS].notna().all().all(), "Missing IDs require a grouping rule")
    used[IDS] = used[IDS].apply(lambda col: col.str.strip().str.upper())
    require(used[IDS].ne("").all().all(), "Blank IDs require a grouping rule")
    require(used.groupby("listing_id")["vin"].nunique().max() == 1, "Conflicting listing IDs")
    unique = used.drop_duplicates("listing_id").copy()
    unique["body_type"] = unique["body_type"].fillna("Bilinmiyor")
    counts = unique["body_type"].value_counts().sort_index()
    require(len(unique) >= SIZE, "Not enough used listings")
    proportional = counts * SIZE / len(unique)
    quotas = proportional.astype(int)
    remainder = SIZE - int(quotas.sum())
    extras = (proportional - quotas).sort_values(ascending=False, kind="stable").index[:remainder]
    quotas.loc[extras] += 1
    rng = np.random.default_rng(SEED)
    selected = np.concatenate([
        rng.choice(group.index.to_numpy(), size=int(quotas[label]), replace=False)
        for label, group in unique.groupby("body_type", sort=True)
    ])
    sample = unique.loc[rng.permutation(selected)]
    require(len(sample) == SIZE and sample.index.is_unique, "Incorrect sample size")
    split = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=SEED)
    train_pos, test_pos = next(split.split(sample, groups=sample["vin"]))
    train, test = sample.iloc[train_pos], sample.iloc[test_pos]
    verify_disjoint(train, test)
    train_body, test_body = proportions(train["body_type"]), proportions(test["body_type"])
    require(max(abs(train_body.get(k, 0) - test_body.get(k, 0)) for k in counts.index) < 0.02,
            "Body type imbalance exceeds two percentage points")
    print(f"Split locked by VIN: {len(train):,} training, {len(test):,} holdout", flush=True)
    parts = []
    for chunk in read_chunks(source, FEATURES + [TARGET]):
        rows = chunk.index.intersection(sample.index)
        if len(rows):
            parts.append(chunk.loc[rows])
    raw = pd.concat(parts)
    for name, partition in [("train", train), ("test", test)]:
        frame = raw.loc[partition.index].join(partition[IDS])
        frame.to_parquet(output / f"{name}.parquet", index=False)
    write_json(output / "split.json", {
        "raw_rows": total,
        "used_rows": len(used),
        "duplicate_listing_rows_removed": len(used) - len(unique),
        "seed": SEED,
        "train_rows": len(train), "test_rows": len(test),
        "vin_overlap": 0, "listing_id_overlap": 0,
        "body_type_counts": counts.to_dict(),
        "sample_quotas": quotas.to_dict(),
        "train_body_shares": train_body, "test_body_shares": test_body,
        "train_sha256": digest(output / "train.parquet"),
        "test_sha256": digest(output / "test.parquet"),
    })


def predictors(frame):
    require(len(set(FEATURES)) == 35 and not FORBIDDEN.intersection(FEATURES), "Invalid feature list")
    result = frame[FEATURES].copy()
    for col in NUMERIC:
        values = result[col].str.strip()
        if col in UNITS:
            unit = UNITS[col]
            values = values.str.extract(rf"^(\d+(?:\.\d+)?)\s+{unit}$", expand=False)
        if col == "torque":
            values = values.str.extract(r"^([\d,.]+)\s+lb-ft\b", expand=False).str.replace(",", "")
        result[col] = pd.to_numeric(values, errors="coerce").astype(float)
    for col in CATEGORICAL + BINARY:
        values = result[col].str.strip().str.lower()
        values = values.mask(values.isin(["", "--", "none", "n/a", "unknown"]))
        if col in BINARY:
            values = values.where(values.isin(["true", "false"]))
        result[col] = values.where(values.notna(), np.nan).astype(object)
    return result


def numeric_columns(frame):
    return [col for col in NUMERIC if frame[col].isna().mean() <= 0.50]


def categorical_columns(frame):
    return [col for col in CATEGORICAL + BINARY if frame[col].isna().mean() <= 0.50]


def target(frame):
    values = pd.to_numeric(frame[TARGET], errors="coerce").to_numpy(dtype=float)
    require(np.isfinite(values).all() and (values > 0).all(), "Invalid target price")
    return values


def model_pipeline(estimator, scale=False):
    numeric = Pipeline([
        ("impute", SimpleImputer(strategy="median")),
        ("scale", StandardScaler() if scale else "passthrough"),
    ])
    categorical = Pipeline([
        ("impute", SimpleImputer(strategy="constant", fill_value="__missing__")),
        ("encode", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=30)),
    ])
    transform = ColumnTransformer([
        ("numeric", numeric, numeric_columns),
        ("categorical", categorical, categorical_columns),
    ], sparse_threshold=1.0)
    return Pipeline([("prepare", transform), ("model", estimator)])


def fit(output):
    manifest = json.loads((output / "split.json").read_text(encoding="utf-8"))
    require(digest(output / "train.parquet") == manifest["train_sha256"], "Training file changed")
    require(not (output / "models.joblib").exists(), "Models already frozen")
    frame = pd.read_parquet(output / "train.parquet")
    x, y = predictors(frame), target(frame)
    folds = list(GroupKFold(n_splits=5).split(x, groups=frame["vin"]))
    require(np.array_equal(np.sort(np.concatenate([v for _, v in folds])), np.arange(len(frame))),
            "Validation folds do not cover the training rows exactly once")
    audits = []
    for train, valid in folds:
        verify_disjoint(frame.iloc[train], frame.iloc[valid])
        local = x.iloc[train]
        selected = numeric_columns(local) + categorical_columns(local)
        require(len(selected) >= 30, "Fewer than 30 usable columns in a training fold")
        audits.append({"train": len(train), "validation": len(valid), "vin_overlap": 0,
                       "columns": selected})
    candidates = [
        ("mean", DummyRegressor(strategy="mean"), {}),
        ("linear", model_pipeline(LinearRegression(), scale=True), {}),
        ("tree", model_pipeline(DecisionTreeRegressor(random_state=SEED)),
         {"model__max_depth": [8, 12, 16], "model__min_samples_leaf": [10, 30]}),
    ]
    models, results = {}, {}
    for name, estimator, grid in candidates:
        print(f"Training {name}", flush=True)
        search = GridSearchCV(estimator, grid, cv=folds,
                              scoring={"mae": "neg_mean_absolute_error",
                                       "rmse": "neg_root_mean_squared_error"},
                              refit="mae", error_score="raise", n_jobs=1)
        search.fit(x, y)
        models[name] = search.best_estimator_
        scores = {}
        for metric in ["mae", "rmse"]:
            folds_scores = [-float(search.cv_results_[f"split{i}_test_{metric}"][search.best_index_])
                            for i in range(5)]
            scores[metric] = {"folds": folds_scores, "mean": float(np.mean(folds_scores)),
                              "std": float(np.std(folds_scores, ddof=1))}
        results[name] = {"parameters": search.best_params_, **scores}
        print(results[name], flush=True)
    joblib.dump(models, output / "models.joblib")
    write_json(output / "cv.json", {
        "holdout_read_during_fit": False,
        "fold_audits": audits,
        "feature_missing_rates_training": x.isna().mean().to_dict(),
        "training_price_quantiles": pd.Series(y).quantile([0, .01, .5, .99, 1]).to_dict(),
        "cv": results, "models_sha256": digest(output / "models.joblib"),
        "experiment_sha256": digest(Path(__file__)),
    })


def evaluate(output):
    manifest = json.loads((output / "split.json").read_text(encoding="utf-8"))
    frozen = json.loads((output / "cv.json").read_text(encoding="utf-8"))
    require(digest(Path(__file__)) == frozen["experiment_sha256"], "Experiment code changed after fit")
    require(digest(output / "models.joblib") == frozen["models_sha256"], "Frozen models changed")
    require(digest(output / "test.parquet") == manifest["test_sha256"], "Test file changed")
    # Exclusive marker prevents a second holdout evaluation for this run.
    (output / "test_opened").touch(exist_ok=False)
    models = joblib.load(output / "models.joblib")
    frame = pd.read_parquet(output / "test.parquet")
    x, y = predictors(frame), target(frame)
    result = {}
    body = frame["body_type"].fillna("Bilinmiyor").to_numpy()
    for name, model in models.items():
        pred = model.predict(x)
        result[name] = {
            "mae": float(mean_absolute_error(y, pred)),
            "rmse": float(root_mean_squared_error(y, pred)),
            "by_body_type": {
                label: {"n": int((body == label).sum()),
                        "mae": float(mean_absolute_error(y[body == label], pred[body == label]))}
                for label in sorted(set(body))
            },
        }
    baseline = result["mean"]["mae"]
    for scores in result.values():
        scores["mae_improvement_percent"] = 100 * (baseline - scores["mae"]) / baseline
    write_json(output / "test_metrics.json", result)
    print(json.dumps({name: {k: v for k, v in scores.items() if k != "by_body_type"}
                      for name, scores in result.items()}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["prepare", "fit", "evaluate"])
    parser.add_argument("--output", type=Path, default=Path("data/run-01"))
    parser.add_argument("--source", type=Path)
    args = parser.parse_args()
    if args.stage == "prepare":
        if args.source is None:
            parser.error("prepare requires --source")
        prepare(args.source, args.output)
    elif args.stage == "fit":
        fit(args.output)
    else:
        evaluate(args.output)
