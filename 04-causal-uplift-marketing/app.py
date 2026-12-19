"""Interactive T-learner offer-response and customer-segment explorer."""

from pathlib import Path

import joblib
import pandas as pd
import streamlit as st


ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "outputs" / "uplift_models.joblib"


@st.cache_resource
def load_models():
    return joblib.load(MODEL_PATH)


def segment(p0: float, p1: float, threshold: float) -> str:
    uplift = p1 - p0
    if uplift >= threshold:
        return "Persuadable"
    if uplift <= -0.08:
        return "Sleeping dogs"
    if p0 >= 0.65:
        return "Sure things"
    return "Lost causes"


st.set_page_config(page_title="Marketing uplift explorer", layout="centered")
st.title("Marketing discount uplift explorer")
st.caption("T-learner estimates conversion with and without an offer for a synthetic customer profile.")
if not MODEL_PATH.exists():
    st.error("Model artifacts are missing. Run `python src/train_uplift.py` from this project folder first.")
    st.stop()

bundle = load_models()
with st.sidebar:
    st.header("Customer profile")
    engagement = st.slider("Engagement score", 0.0, 1.0, 0.52, 0.01)
    price_sensitivity = st.slider("Price sensitivity", 0.0, 1.0, 0.75, 0.01)
    promotion_fatigue = st.slider("Promotion fatigue", 0.0, 1.0, 0.18, 0.01)
    tenure = st.slider("Tenure (months)", 1, 72, 18)
    spend = st.slider("Annual spend ($)", 80.0, 5000.0, 1400.0, 20.0)
    channel = st.selectbox("Preferred channel", ["Email", "Push", "SMS"])
    region = st.selectbox("Region", ["Central", "East", "West", "North"])

profile = pd.DataFrame([{
    "engagement_score": engagement,
    "price_sensitivity": price_sensitivity,
    "promotion_fatigue": promotion_fatigue,
    "tenure_months": tenure,
    "annual_spend": spend,
    "channel": channel,
    "region": region,
}])
p0 = float(bundle["control_model"].predict_proba(profile[bundle["features"]])[:, 1][0])
p1 = float(bundle["treatment_model"].predict_proba(profile[bundle["features"]])[:, 1][0])
uplift = p1 - p0
customer_segment = segment(p0, p1, bundle["uplift_threshold"])
expected_net = uplift * bundle["margin_per_conversion"] - bundle["discount_cost"]

left, middle, right = st.columns(3)
left.metric("No-offer conversion", f"{p0:.1%}")
middle.metric("Offer conversion", f"{p1:.1%}", delta=f"{uplift:+.1%} uplift")
right.metric("Predicted segment", customer_segment)
st.metric("Expected incremental net contribution per offer", f"${expected_net:,.2f}")
if customer_segment == "Persuadable":
    st.success("The model estimates this customer is more likely to convert with the discount. Target only if the expected margin covers offer cost.")
elif customer_segment == "Sleeping dogs":
    st.warning("The model estimates the discount may reduce conversion. Do not target this profile with the offer.")
else:
    st.info("A discount is unlikely to create enough incremental conversion for this profile under the modeled economics.")
st.caption(
    f"Simulation assumptions: ${bundle['margin_per_conversion']:.0f} contribution per conversion; "
    f"${bundle['discount_cost']:.0f} offer cost per targeted customer. Scores are estimates, not causal proof for a real campaign."
)
