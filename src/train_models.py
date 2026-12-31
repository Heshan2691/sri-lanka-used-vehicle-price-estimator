
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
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
RESULTS_DIR = Path("report")

MODEL_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42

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
    numeric_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])

    categorical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        (
            "onehot",
            OneHotEncoder(
                handle_unknown="ignore",
                min_frequency=2,
                sparse_output=False,
            ),
        ),
    ])

    return ColumnTransformer([
        ("numeric", numeric_pipeline, NUMERIC_FEATURES),
        ("categorical", categorical_pipeline, CATEGORICAL_FEATURES),
    ])


def build_models():
    return {
        "Dummy Regressor": DummyRegressor(strategy="median"),

        "Ridge Regression": Ridge(alpha=10.0),

        "Random Forest": RandomForestRegressor(
            n_estimators=300,
            max_depth=8,
            min_samples_leaf=2,
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),

        "Extra Trees": ExtraTreesRegressor(
            n_estimators=300,
            max_depth=8,
            min_samples_leaf=2,
            max_features=0.8,
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),

        "Gradient Boosting": GradientBoostingRegressor(
            n_estimators=100,
            learning_rate=0.05,
            max_depth=2,
            min_samples_leaf=3,
            loss="huber",
            random_state=RANDOM_STATE,
        ),
    }


def main():
    df = pd.read_csv(DATA_FILE)

    feature_columns = NUMERIC_FEATURES + CATEGORICAL_FEATURES

    X = df[feature_columns].copy()
    y = pd.to_numeric(df[TARGET], errors="coerce")

    if X.isna().any().any() or y.isna().any():
        raise ValueError("Missing values found in modelling data.")

    if not np.isfinite(y).all() or (y <= 0).any():
        raise ValueError("Target contains invalid or non-positive prices.")

    print("=" * 60)
    print("USED VEHICLE PRICE MODEL COMPARISON")
    print("=" * 60)

    print("\nDataset records:", len(df))
    print("Features:", len(feature_columns))

    # Keep a separate test set for final evaluation.
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=RANDOM_STATE,
    )

    print("\nTraining records:", len(X_train))
    print("Testing records:", len(X_test))

    cv = KFold(
        n_splits=5,
        shuffle=True,
        random_state=RANDOM_STATE,
    )

    models = build_models()
    results = []

    print("\nCROSS-VALIDATION RESULTS")
    print("-" * 60)

    for name, estimator in models.items():
        pipeline = Pipeline([
            ("preprocessor", build_preprocessor()),
            ("model", estimator),
        ])

        scores = cross_val_score(
            pipeline,
            X_train,
            y_train,
            cv=cv,
            scoring="neg_mean_absolute_error",
            n_jobs=1,
        )

        mean_mae = -scores.mean()
        std_mae = scores.std()

        results.append({
            "Model": name,
            "CV_MAE_LKR": mean_mae,
            "CV_MAE_STD": std_mae,
        })

        print(
            f"{name:22s} "
            f"MAE: LKR {mean_mae:,.0f} "
            f"(SD: {std_mae:,.0f})"
        )

    results_df = pd.DataFrame(results).sort_values("CV_MAE_LKR")

    results_file = RESULTS_DIR / "model_comparison.csv"
    results_df.to_csv(results_file, index=False)

    best_name = results_df.iloc[0]["Model"]
    print("\nSelected model:", best_name)

    # Refit the selected model using the complete training split.
    best_pipeline = Pipeline([
        ("preprocessor", build_preprocessor()),
        ("model", models[best_name]),
    ])

    best_pipeline.fit(X_train, y_train)

    # Evaluate only on the untouched test split.
    predictions = best_pipeline.predict(X_test)

    mae = mean_absolute_error(y_test, predictions)
    rmse = np.sqrt(mean_squared_error(y_test, predictions))
    r2 = r2_score(y_test, predictions)

    print("\nFINAL TEST RESULTS")
    print("-" * 60)
    print(f"MAE:  LKR {mae:,.2f}")
    print(f"RMSE: LKR {rmse:,.2f}")
    print(f"R2:   {r2:.4f}")

    model_file = MODEL_DIR / "best_vehicle_price_model.joblib"
    joblib.dump(best_pipeline, model_file)

    print("\nSaved model:", model_file)
    print("Saved CV comparison:", results_file)

    # Save actual and predicted prices for later error analysis.
    prediction_results = pd.DataFrame({
        "actual_price_lkr": y_test.to_numpy(),
        "predicted_price_lkr": predictions,
        "absolute_error_lkr": np.abs(
            y_test.to_numpy() - predictions
        ),
    })

    prediction_results.to_csv(
        RESULTS_DIR / "test_predictions.csv",
        index=False,
    )

    print("Saved test predictions:", RESULTS_DIR / "test_predictions.csv")


if __name__ == "__main__":
    main()
