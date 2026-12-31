
from pathlib import Path
import math

import joblib
import pandas as pd
import streamlit as st


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent
MODEL_DIR = PROJECT_DIR / "models"

DATASET_PATH = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "training_candidates_all.csv"
)

LOG_MODEL_PATH = MODEL_DIR / "best_vehicle_price_model_log.joblib"
ORIGINAL_MODEL_PATH = MODEL_DIR / "best_vehicle_price_model.joblib"

st.set_page_config(
    page_title="Sri Lanka Vehicle Price Estimator",
    page_icon="🚗",
    layout="wide",
)


# --------------------------------------------------
# LOAD MODELS
# --------------------------------------------------

@st.cache_resource
def load_models():
    log_model = joblib.load(LOG_MODEL_PATH)
    original_model = joblib.load(ORIGINAL_MODEL_PATH)

    return log_model, original_model


# --------------------------------------------------
# GET VALID OPTIONS FROM TRAINED MODEL
# --------------------------------------------------

CATEGORICAL_FEATURES = [
    "normalized_brand",
    "normalized_model",
    "normalized_fuel_type",
    "normalized_transmission",
    "normalized_body_type",
    "normalized_district",
    "normalized_condition",
]


def get_category_options(model):

    fitted_pipeline = model.regressor_

    preprocessor = fitted_pipeline.named_steps["preprocessor"]

    categorical_pipeline = (
        preprocessor.named_transformers_["categorical"]
    )

    encoder = categorical_pipeline.named_steps["onehot"]

    return {
        column: sorted(
            [str(value) for value in categories]
        )
        for column, categories in zip(
            CATEGORICAL_FEATURES,
            encoder.categories_,
        )
    }


@st.cache_data
def load_brand_model_mapping():

    df = pd.read_csv(DATASET_PATH)

    # Keep only valid training candidates
    if "validation_status" in df.columns:
        df = df[df["validation_status"] == "CANDIDATE"]

    # Keep records with both brand and model
    df = df.dropna(
        subset=["normalized_brand", "normalized_model"]
    )

    # Remove duplicate brand-model combinations
    df = df[
        ["normalized_brand", "normalized_model"]
    ].drop_duplicates()

    # Build brand -> models mapping
    brand_model_mapping = {}

    for brand in sorted(df["normalized_brand"].unique()):

        models = sorted(
            df.loc[
                df["normalized_brand"] == brand,
                "normalized_model"
            ].unique().tolist()
        )

        brand_model_mapping[brand] = models

    return brand_model_mapping


def get_default_index(options, preferred):

    return options.index(preferred) if preferred in options else 0


# --------------------------------------------------
# APPLICATION HEADER
# --------------------------------------------------

st.title("🚗 Sri Lanka Used Vehicle Price Estimator")

st.markdown(
    """
    Estimate the asking price of a used vehicle in Sri Lanka
    using machine learning.

    Enter the vehicle details below to receive estimated prices
    in Sri Lankan Rupees (LKR).
    """
)

st.info(
    "This application provides experimental estimates based "
    "on a relatively small dataset of publicly listed vehicles. "
    "It is not a professional valuation or a guaranteed selling price."
)


# --------------------------------------------------
# LOAD MODELS AND OPTIONS
# --------------------------------------------------

try:

    log_model, original_model = load_models()

    category_options = get_category_options(log_model)

    brand_model_mapping = load_brand_model_mapping()

except FileNotFoundError:

    st.error(
        "Required model or dataset files are missing. "
        "Please check the models and data directories."
    )

    st.stop()

except Exception as error:

    st.error(f"Unable to load application resources: {error}")

    st.stop()


# --------------------------------------------------
# VEHICLE INPUT FORM
# --------------------------------------------------

st.subheader("Enter Vehicle Details")

# Brand and model are outside the form so that
# changing the brand immediately updates the model list.

brand_col, model_col = st.columns(2)

with brand_col:

    available_brands = sorted(
        brand_model_mapping.keys()
    )

    brand = st.selectbox(
        "Vehicle Brand",
        available_brands,
        index=get_default_index(
            available_brands,
            "Toyota",
        ),
    )

with model_col:

    available_models = brand_model_mapping.get(
        brand, []
    )

    if not available_models:

        st.error("No available models found for this brand.")
        st.stop()

    model_name = st.selectbox(
        "Vehicle Model",
        available_models,
    )


with st.form("vehicle_prediction_form"):

    col1, col2 = st.columns(2)

    with col1:

        year = st.number_input(
            "Vehicle Year",
            min_value=1980,
            max_value=2026,
            value=2018,
            step=1,
        )

        mileage = st.number_input(
            "Mileage (KM)",
            min_value=0,
            max_value=1_000_000,
            value=75000,
            step=1000,
        )

        engine_cc = st.number_input(
            "Engine Capacity (CC)",
            min_value=300,
            max_value=8000,
            value=1500,
            step=50,
        )

    with col2:

        fuel_type = st.selectbox(
            "Fuel Type",
            category_options["normalized_fuel_type"],
        )

        transmission = st.selectbox(
            "Transmission",
            category_options["normalized_transmission"],
        )

        body_type = st.selectbox(
            "Body Type",
            category_options["normalized_body_type"],
        )

        district = st.selectbox(
            "District",
            category_options["normalized_district"],
        )

        condition = st.selectbox(
            "Vehicle Condition",
            category_options["normalized_condition"],
        )

    st.divider()

    submitted = st.form_submit_button(
        "Estimate Vehicle Price",
        type="primary",
        use_container_width=True,
    )


# --------------------------------------------------
# PREDICTION
# --------------------------------------------------

if submitted:

    input_data = pd.DataFrame([{
        "normalized_year": year,
        "validated_mileage_km": mileage,
        "normalized_engine_cc": engine_cc,
        "normalized_brand": brand,
        "normalized_model": model_name,
        "normalized_fuel_type": fuel_type,
        "normalized_transmission": transmission,
        "normalized_body_type": body_type,
        "normalized_district": district,
        "normalized_condition": condition,
    }])

    try:

        # Generate predictions from both models

        log_prediction = float(
            log_model.predict(input_data)[0]
        )

        original_prediction = float(
            original_model.predict(input_data)[0]
        )

        if (
            not math.isfinite(log_prediction)
            or not math.isfinite(original_prediction)
            or log_prediction <= 0
            or original_prediction <= 0
        ):

            st.error(
                "One or both models produced an invalid price estimate."
            )

        else:

            st.success("Price estimation completed!")

            # ------------------------------------------
            # DISPLAY BOTH PREDICTIONS
            # ------------------------------------------

            st.subheader("Estimated Vehicle Asking Prices")

            st.caption(
                "Both models use the same vehicle information "
                "but apply different target-processing approaches."
            )

            col1, col2 = st.columns(2)

            with col1:

                st.metric(
                    label="Log-Transformed Gradient Boosting",
                    value=f"LKR {log_prediction:,.0f}",
                    delta="Log-transformed target",
                    delta_color="off",
                )

                st.caption(
                    f"LKR {log_prediction / 1_000_000:.2f} Million"
                )

            with col2:

                st.metric(
                    label="Original Gradient Boosting",
                    value=f"LKR {original_prediction:,.0f}",
                    delta="Original target",
                    delta_color="off",
                )

                st.caption(
                    f"LKR {original_prediction / 1_000_000:.2f} Million"
                )

            # ------------------------------------------
            # PREDICTION DIFFERENCE
            # ------------------------------------------

            difference = abs(
                log_prediction - original_prediction
            )

            st.divider()

            st.subheader("Prediction Comparison")

            comparison_col1, comparison_col2 = st.columns(2)

            with comparison_col1:

                st.metric(
                    label="Difference Between Predictions",
                    value=f"LKR {difference:,.0f}",
                )

            with comparison_col2:

                st.metric(
                    label="Difference (Millions)",
                    value=f"LKR {difference / 1_000_000:.2f} Million",
                )

            st.caption(
                "A difference between model predictions is expected. "
                "It reflects the different ways the models learned "
                "the asking-price distribution."
            )

            # ------------------------------------------
            # VEHICLE SUMMARY
            # ------------------------------------------

            st.subheader("Vehicle Summary")

            summary = {
                "Brand": brand,
                "Model": model_name,
                "Vehicle Year": year,
                "Mileage": f"{mileage:,} KM",
                "Engine Capacity": f"{engine_cc:,} CC",
                "Fuel Type": fuel_type,
                "Transmission": transmission,
                "Body Type": body_type,
                "District": district,
                "Condition": condition,
            }

            st.table(
                pd.DataFrame(
                    summary.items(),
                    columns=["Attribute", "Value"],
                )
            )

            # ------------------------------------------
            # DISCLAIMER
            # ------------------------------------------

            st.caption(
                "These estimates are based on historical asking prices "
                "in the collected dataset. Actual prices can differ "
                "depending on vehicle condition, specifications, "
                "negotiation and market conditions. Neither estimate "
                "should be treated as a guaranteed selling price."
            )

    except Exception as error:

        st.error(f"Prediction failed: {error}")


# --------------------------------------------------
# ABOUT SECTION
# --------------------------------------------------

st.divider()

with st.expander("About This Project"):

    st.markdown(
        """
        **Project:** Sri Lanka Used Vehicle Price Estimator

        **Machine Learning Task:** Supervised Regression

        **Data Source:** ikman.lk

        **Models Evaluated:**
        - Dummy Regressor
        - Ridge Regression
        - Random Forest
        - Extra Trees
        - Gradient Boosting

        **Prediction Models:**
        - Original Gradient Boosting
        - Log-Transformed Gradient Boosting

        **Evaluation Metrics:**
        - Mean Absolute Error (MAE)
        - Root Mean Squared Error (RMSE)
        - R-squared (R²)

        **Important Limitation:**

        The initial dataset contains a limited number of vehicle
        listings. Predictions, particularly for rare and luxury
        vehicles, may have substantial errors.
        """
    )
