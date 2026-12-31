
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import (
    ExtraTreesRegressor,
    GradientBoostingRegressor,
    RandomForestRegressor,
)
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


DATA_FILE = Path("data/processed/training_candidates_all.csv")
MODEL_DIR = Path("models")
REPORT_DIR = Path("report")

MODEL_DIR.mkdir(exist_ok=True)
REPORT_DIR.mkdir(exist_ok=True)

NUMERIC_FEATURES = [
    "normalized_year",
    "validated_mileage_km",
    "normalized_engine_cc",
]

CATEGORICAL_FEATURES = [
    "normalized_brand",
    "normalized_model",
    "normalized_fuel_type",
    "normalized_transmission",
    "normalized_body_type",
    "normalized_district",
    "normalized_condition",
]

TARGET = "normalized_price_lkr"


def build_preprocessor():
    numeric = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])

    categorical = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(
            handle_unknown="ignore",
            min_frequency=2,
            sparse_output=False,
        )),
    ])

    return ColumnTransformer([
        ("numeric", numeric, NUMERIC_FEATURES),
        ("categorical", categorical, CATEGORICAL_FEATURES),
    ])


def build_models():
    return {
        "Dummy Regressor": DummyRegressor(strategy="median"),
        "Ridge Regression": Ridge(alpha=10.0),
        "Random Forest": RandomForestRegressor(
            n_estimators=300,
            max_depth=8,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
        ),
        "Extra Trees": ExtraTreesRegressor(
            n_estimators=300,
            max_depth=8,
            min_samples_leaf=2,
            max_features=0.8,
            random_state=42,
            n_jobs=-1,
        ),
        "Gradient Boosting": GradientBoostingRegressor(
            n_estimators=100,
            learning_rate=0.05,
            max_depth=2,
            min_samples_leaf=3,
            loss="huber",
            random_state=42,
        ),
    }


def build_pipeline(estimator):
    regression_pipeline = Pipeline([
        ("preprocessor", build_preprocessor()),
        ("model", estimator),
    ])

    return TransformedTargetRegressor(
        regressor=regression_pipeline,
        func=np.log1p,
        inverse_func=np.expm1,
    )


def main():
    df = pd.read_csv(DATA_FILE)

    feature_columns = NUMERIC_FEATURES + CATEGORICAL_FEATURES

    X = df[feature_columns].copy()
    y = df[TARGET].astype(float)

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
    )

    cv = KFold(n_splits=5, shuffle=True, random_state=42)

    results = []
    fitted_models = {}

    print("=" * 60)
    print("LOG-TRANSFORMED TARGET MODEL COMPARISON")
    print("=" * 60)

    for name, estimator in build_models().items():
        pipeline = build_pipeline(estimator)

        scores = cross_val_score(
            pipeline,
            X_train,
            y_train,
            cv=cv,
            scoring="neg_mean_absolute_error",
            n_jobs=1,
        )

        mean_mae = -scores.mean()

        results.append({
            "Model": name,
            "CV_MAE_LKR": mean_mae,
            "CV_MAE_STD": scores.std(),
        })

        fitted_models[name] = pipeline

        print(
            f"{name:22s} "
            f"MAE: LKR {mean_mae:,.0f} "
            f"(SD: {scores.std():,.0f})"
        )

    results_df = pd.DataFrame(results).sort_values("CV_MAE_LKR")
    results_df.to_csv(
        REPORT_DIR / "log_model_comparison.csv",
        index=False,
    )

    best_name = results_df.iloc[0]["Model"]
    best_model = fitted_models[best_name]

    best_model.fit(X_train, y_train)

    predictions = best_model.predict(X_test)

    mae = mean_absolute_error(y_test, predictions)
    rmse = np.sqrt(mean_squared_error(y_test, predictions))
    r2 = r2_score(y_test, predictions)

    print("\nBEST LOG-TRANSFORMED MODEL:", best_name)
    print("\nTEST RESULTS")
    print("-" * 60)
    print(f"MAE:  LKR {mae:,.2f}")
    print(f"RMSE: LKR {rmse:,.2f}")
    print(f"R2:   {r2:.4f}")

    joblib.dump(
        best_model,
        MODEL_DIR / "best_vehicle_price_model_log.joblib",
    )

    pd.DataFrame({
        "actual_price_lkr": y_test.to_numpy(),
        "predicted_price_lkr": predictions,
        "absolute_error_lkr": np.abs(
            y_test.to_numpy() - predictions
        ),
    }).to_csv(
        REPORT_DIR / "log_test_predictions.csv",
        index=False,
    )

    print("\nSaved log-transformed model and evaluation files.")


if __name__ == "__main__":
    main()

