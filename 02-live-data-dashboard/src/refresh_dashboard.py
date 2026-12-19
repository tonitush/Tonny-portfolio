"""Refresh a public-weather dashboard for Kampala delivery scheduling."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import requests


ROOT = Path(__file__).resolve().parents[1]
API_URL = "https://api.open-meteo.com/v1/forecast"
PARAMS = {
    "latitude": 0.3476,
    "longitude": 32.5825,
    "timezone": "Africa/Kampala",
    "forecast_days": 7,
    "hourly": "temperature_2m,precipitation_probability,precipitation,wind_speed_10m",
}


def main() -> None:
    data_dir = ROOT / "data"
    output_dir = ROOT / "outputs"
    data_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    response = requests.get(API_URL, params=PARAMS, timeout=30)
    response.raise_for_status()
    payload = response.json()
    hourly = payload.get("hourly")
    if not hourly or not hourly.get("time"):
        raise ValueError("Open-Meteo returned no hourly forecast data.")

    frame = pd.DataFrame(
        {
            "local_time": pd.to_datetime(hourly["time"]),
            "temperature_c": hourly["temperature_2m"],
            "precipitation_probability_pct": hourly["precipitation_probability"],
            "precipitation_mm": hourly["precipitation"],
            "wind_speed_kmh": hourly["wind_speed_10m"],
        }
    )
    if frame.empty or frame["precipitation_probability_pct"].isna().all():
        raise ValueError("The hourly response is missing precipitation probabilities.")
    frame["delivery_risk"] = pd.cut(
        frame["precipitation_probability_pct"],
        bins=[-1, 30, 60, 100],
        labels=["Low", "Moderate", "High"],
    ).astype(str)
    frame.to_csv(data_dir / "kampala_hourly_forecast.csv", index=False)

    hourly_mean = frame.groupby(frame["local_time"].dt.hour, observed=False)[
        "precipitation_probability_pct"
    ].mean()
    figure, axis = plt.subplots(figsize=(9, 4.5))
    bars = axis.bar(hourly_mean.index, hourly_mean.values, color="#16803c")
    for hour, bar in zip(hourly_mean.index, bars):
        if hourly_mean.loc[hour] > 60:
            bar.set_color("#c2410c")
    axis.axhline(30, color="#64748b", linestyle="--", linewidth=1, label="Low-risk cutoff (30%)")
    axis.set(title="Kampala delivery timing: average rain risk by local hour", xlabel="Hour of day (EAT)", ylabel="Forecast precipitation probability (%)")
    axis.set_xticks(range(0, 24, 2))
    axis.set_ylim(0, 100)
    axis.legend(frameon=False)
    axis.spines[["top", "right"]].set_visible(False)
    figure.tight_layout()
    figure.savefig(output_dir / "delivery_rain_risk_by_hour.png", dpi=180, bbox_inches="tight")
    plt.close(figure)

    best_hours = hourly_mean.nsmallest(3).index.astype(int).tolist()
    print(f"Saved {len(frame)} hourly forecasts for Kampala. Lowest average rain-risk hours: {best_hours} EAT.")


if __name__ == "__main__":
    main()
