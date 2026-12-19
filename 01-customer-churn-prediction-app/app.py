"""Interactive churn-risk score with local SHAP explanations."""

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import shap
import streamlit as st


ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "outputs" / "churn_model.joblib"


@st.cache_resource
def load_model():
    bundle = joblib.load(MODEL_PATH)
    classifier = bundle["model"].named_steps["classifier"]
    explainer = shap.TreeExplainer(classifier)
    return bundle, explainer


st.set_page_config(page_title="Churn risk explorer", layout="centered")
st.title("Customer churn risk explorer")
st.caption("Synthetic telecom sample · XGBoost probability · local SHAP risk drivers")
if not MODEL_PATH.exists():
    st.error("Model artifact is missing. Run `python src/train_model.py` from this project folder first.")
    st.stop()

bundle, explainer = load_model()
with st.sidebar:
    st.header("Customer profile")
    tenure = st.slider("Tenure (months)", 0, 72, 18)
    bill = st.slider("Monthly bill ($)", 18.0, 185.0, 84.0, 1.0)
    contract = st.selectbox("Contract", ["Month-to-month", "One year", "Two year"])
    support = st.slider("Support tickets in last 90 days", 0, 10, 1)
    autopay = st.selectbox("Autopay", ["Yes", "No"])

profile = pd.DataFrame(
    [{
        "tenure_months": tenure,
        "monthly_bill": bill,
        "contract_type": contract,
        "support_tickets_90d": support,
        "autopay": autopay,
    }]
)
model = bundle["model"]
probability = float(model.predict_proba(profile)[0, 1])
left, right = st.columns(2)
left.metric("Estimated churn probability", f"{probability:.1%}")
right.metric("Model baseline", f"{bundle['baseline_churn_rate']:.1%}")
st.progress(probability)
st.caption("Use this score to prioritize a retention conversation, not to make an automatic service decision.")

preprocessor = model.named_steps["features"]
encoded = preprocessor.transform(profile)
shap_values = explainer.shap_values(encoded, check_additivity=False)
if isinstance(shap_values, list):
    shap_values = shap_values[-1]
contributions = np.asarray(shap_values).reshape(-1)
feature_names = bundle["feature_names"]
drivers = pd.DataFrame({"model feature": feature_names, "SHAP impact": contributions})
drivers = drivers.reindex(drivers["SHAP impact"].abs().sort_values(ascending=False).index)
positive = drivers[drivers["SHAP impact"] > 0].head(3)
if positive.empty:
    positive = drivers.head(3)
st.subheader("Largest risk drivers for this profile")
st.dataframe(positive, hide_index=True, width="stretch")
st.caption("Positive SHAP values push the model score toward churn; negative values reduce it. Values are contributions to the model's raw score, not percentage points.")
