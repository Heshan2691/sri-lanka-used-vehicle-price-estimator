
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

DATA_FILE = Path("data/processed/training_candidates_all.csv")
FIGURE_DIR = Path("report/figures")

FIGURE_DIR.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid")


def save_plot(filename):
    plt.tight_layout()
    plt.savefig(FIGURE_DIR / filename, dpi=300, bbox_inches="tight")
    plt.close()


def main():
    df = pd.read_csv(DATA_FILE)

    # Use normalized features for analysis.
    df["price_millions"] = df["normalized_price_lkr"] / 1_000_000
    df["mileage_thousands"] = df["validated_mileage_km"] / 1_000
    df["engine_litres"] = df["normalized_engine_cc"] / 1_000

    print("=" * 55)
    print("EXPLORATORY DATA ANALYSIS")
    print("=" * 55)

    print("\nDataset shape:", df.shape)
    print("\nDescriptive statistics:")
    print(
        df[
            [
                "normalized_year",
                "validated_mileage_km",
                "normalized_engine_cc",
                "normalized_price_lkr",
            ]
        ].describe().round(2)
    )

    print("\nMissing values in modelling columns:")
    modelling_columns = [
        "normalized_brand",
        "normalized_model",
        "normalized_year",
        "validated_mileage_km",
        "normalized_engine_cc",
        "normalized_fuel_type",
        "normalized_transmission",
        "normalized_body_type",
        "normalized_city",
        "normalized_district",
        "normalized_condition",
        "normalized_price_lkr",
    ]
    print(df[modelling_columns].isna().sum())

    # 1. Asking price distribution
    plt.figure(figsize=(9, 5))
    sns.histplot(df["price_millions"], bins=25, kde=True)
    plt.title("Distribution of Used Vehicle Asking Prices")
    plt.xlabel("Asking Price (LKR Millions)")
    plt.ylabel("Number of Vehicles")
    save_plot("01_price_distribution.png")

    # 2. Log-transformed price distribution
    plt.figure(figsize=(9, 5))
    sns.histplot(
        df["normalized_price_lkr"].apply(lambda x: __import__("numpy").log1p(x)),
        bins=25,
        kde=True,
    )
    plt.title("Log-Transformed Asking Price Distribution")
    plt.xlabel("log(Asking Price + 1)")
    plt.ylabel("Number of Vehicles")
    save_plot("02_log_price_distribution.png")

    # 3. Vehicle year vs asking price
    plt.figure(figsize=(9, 5))
    sns.scatterplot(
        data=df,
        x="normalized_year",
        y="price_millions",
        hue="normalized_condition",
        alpha=0.75,
    )
    plt.title("Vehicle Year vs Asking Price")
    plt.xlabel("Manufacture Year")
    plt.ylabel("Asking Price (LKR Millions)")
    save_plot("03_year_vs_price.png")

    # 4. Mileage vs asking price
    plt.figure(figsize=(9, 5))
    sns.scatterplot(
        data=df,
        x="mileage_thousands",
        y="price_millions",
        hue="normalized_condition",
        alpha=0.75,
    )
    plt.title("Mileage vs Asking Price")
    plt.xlabel("Mileage (Thousands of KM)")
    plt.ylabel("Asking Price (LKR Millions)")
    save_plot("04_mileage_vs_price.png")

    # 5. Engine capacity vs asking price
    plt.figure(figsize=(9, 5))
    sns.scatterplot(
        data=df,
        x="engine_litres",
        y="price_millions",
        hue="normalized_fuel_type",
        alpha=0.75,
    )
    plt.title("Engine Capacity vs Asking Price")
    plt.xlabel("Engine Capacity (Litres)")
    plt.ylabel("Asking Price (LKR Millions)")
    save_plot("05_engine_vs_price.png")

    # 6. Asking price by body type
    plt.figure(figsize=(11, 6))
    sns.boxplot(
        data=df,
        x="normalized_body_type",
        y="price_millions",
    )
    plt.title("Asking Price by Body Type")
    plt.xlabel("Body Type")
    plt.ylabel("Asking Price (LKR Millions)")
    plt.xticks(rotation=25, ha="right")
    save_plot("06_price_by_body_type.png")

    # 7. Vehicle counts by brand
    plt.figure(figsize=(11, 7))
    brand_counts = df["normalized_brand"].value_counts()
    sns.barplot(
        x=brand_counts.values,
        y=brand_counts.index,
    )
    plt.title("Number of Vehicles by Brand")
    plt.xlabel("Number of Listings")
    plt.ylabel("Brand")
    save_plot("07_brand_distribution.png")

    # 8. Correlation heatmap
    numeric_columns = [
        "normalized_year",
        "validated_mileage_km",
        "normalized_engine_cc",
        "normalized_price_lkr",
    ]

    plt.figure(figsize=(8, 6))
    correlation = df[numeric_columns].corr()
    sns.heatmap(
        correlation,
        annot=True,
        cmap="coolwarm",
        fmt=".2f",
        square=True,
    )
    plt.title("Correlation Between Numerical Features")
    save_plot("08_correlation_heatmap.png")

    print("\nEDA plots saved to:", FIGURE_DIR)
    print("\nGenerated plots:")
    for path in sorted(FIGURE_DIR.glob("*.png")):
        print("-", path.name)


if __name__ == "__main__":
    main()
