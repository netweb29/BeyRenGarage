"""Reproduce frozen experiment scores and add R² for the final report."""

import hashlib
import json
import sys
from argparse import ArgumentParser
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import GroupKFold

import experiment


def scores(actual, predicted):
    return {
        "mae": float(mean_absolute_error(actual, predicted)),
        "rmse": float(root_mean_squared_error(actual, predicted)),
        "r2": float(r2_score(actual, predicted)),
    }


def verify(value, expected, label):
    np.testing.assert_allclose(value, expected, rtol=1e-10, atol=1e-8, err_msg=label)


class FrozenRun:
    def __init__(self, path=Path("data/run-01")):
        self.path = path
        self.split = self.read("split.json")
        self.cv = self.read("cv.json")
        self.check_file("train.parquet", self.split["train_sha256"])
        self.check_file("models.joblib", self.cv["models_sha256"])
        experiment.require(
            experiment.digest(Path(experiment.__file__)) == self.cv["experiment_sha256"],
            "Original experiment code differs from the frozen run",
        )
        # The original CLI saved the column selectors under __main__.
        main = sys.modules["__main__"]
        main.numeric_columns = experiment.numeric_columns
        main.categorical_columns = experiment.categorical_columns
        self.models = joblib.load(path / "models.joblib")
        self.train = pd.read_parquet(path / "train.parquet")
        self.x_train = experiment.predictors(self.train)
        self.y_train = experiment.target(self.train)
        self.folds = list(GroupKFold(n_splits=5).split(self.x_train, groups=self.train["vin"]))
        fold_ids = hashlib.sha256()
        for fit_idx, val_idx in self.folds:
            experiment.verify_disjoint(self.train.iloc[fit_idx], self.train.iloc[val_idx])
            fold_ids.update(val_idx.astype("<i8").tobytes())
        self.fold_sha256 = fold_ids.hexdigest()

    def read(self, name):
        return json.loads((self.path / name).read_text(encoding="utf-8"))

    def check_file(self, name, expected):
        experiment.require(experiment.digest(self.path / name) == expected, f"{name} hash mismatch")

    def cross_validate(self, name):
        fitted_model = self.models[name]
        folds = []
        for train_idx, val_idx in self.folds:
            model = clone(fitted_model)
            model.fit(self.x_train.iloc[train_idx], self.y_train[train_idx])
            prediction = model.predict(self.x_train.iloc[val_idx])
            folds.append(scores(self.y_train[val_idx], prediction))
        metrics = pd.DataFrame(folds)
        for metric in ["mae", "rmse"]:
            verify(metrics[metric], self.cv["cv"][name][metric]["folds"], f"{name} CV {metric}")
        return {"folds": folds, "mean": metrics.mean().to_dict(),
                "std": metrics.std(ddof=1).to_dict()}

    def verify_holdout(self, cv_results):
        self.check_file("test.parquet", self.split["test_sha256"])
        test = pd.read_parquet(self.path / "test.parquet")
        experiment.verify_disjoint(self.train, test)
        x_test, y_test = experiment.predictors(test), experiment.target(test)
        original = self.read("test_metrics.json")
        results = {}
        for name, cv in cv_results.items():
            model = self.models[name]
            prediction = model.predict(x_test)
            test_scores = scores(y_test, prediction)
            for metric in ["mae", "rmse"]:
                verify(test_scores[metric], original[name][metric], f"{name} test {metric}")
            results[name] = {"cv": cv, "test": test_scores}
            if name == "tree":
                results[name]["train"] = scores(self.y_train, model.predict(self.x_train))
                np.savez_compressed(self.path / "audit_tree_plot_data.npz",
                                    price=y_test, prediction=prediction)
        output = {
            "train_sha256": self.split["train_sha256"],
            "test_sha256": self.split["test_sha256"],
            "fold_sha256": self.fold_sha256,
            "results": results,
        }
        outpath = self.path / ("audit_eren.json" if "tree" in results else "audit_beytullah.json")
        outpath.write_text(json.dumps(output, indent=2, allow_nan=False), encoding="utf-8")
        return results


def score_table(results):
    rows = []
    for name, metrics in results.items():
        rows.append({"model": name, "set": "5-fold validation",
                     **{key: f"{mean:.4f} ± {metrics['cv']['std'][key]:.4f}"
                        for key, mean in metrics["cv"]["mean"].items()}})
        if "train" in metrics:
            rows.append({"model": name, "set": "train", **metrics["train"]})
        rows.append({"model": name, "set": "test", **metrics["test"]})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    parser = ArgumentParser(description="Verify frozen model scores for a completed experiment.")
    parser.add_argument("--output", type=Path, default=Path("data/run-01"))
    run = FrozenRun(parser.parse_args().output)
    for group in [("mean", "linear"), ("tree",)]:
        results = run.verify_holdout({name: run.cross_validate(name) for name in group})
        print(score_table(results).to_string(index=False))
