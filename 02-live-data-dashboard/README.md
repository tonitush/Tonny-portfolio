# 1. Business Question First: When should a Kampala delivery team schedule outdoor deliveries to reduce rain disruption?

## 2. Short Summary

The script pulls hourly precipitation probability, rainfall, temperature, and wind from the free Open-Meteo forecast API. It saves the source data and a chart of average rain risk by local hour; the chart supports scheduling but is not a guarantee of conditions at a specific address.

## 3. Live Links

- [View the latest rain-risk chart](outputs/delivery_rain_risk_by_hour.png)
- [See the scheduled refresh workflow](https://github.com/tonitush/Tonny-portfolio/actions/workflows/update_data.yml)
- [Live forecast chart on GitHub Pages](https://tonitush.github.io/Tonny-portfolio/02-live-data-dashboard/outputs/delivery_rain_risk_by_hour.png)

## 4. Data Source Context

The source is the [Open-Meteo forecast API](https://open-meteo.com/en/docs), using Kampala coordinates (0.3476° N, 32.5825° E) and the `Africa/Kampala` time zone. Each successful request returns up to 168 hourly rows over the next seven forecast days, with six saved columns: local time, temperature, precipitation probability, precipitation amount, wind speed, and derived delivery-risk label. Forecast dates change at every refresh; this is forecast data, not a historical climate record.

## 5. Documented Cleaning Decisions

The script preserves the API's hourly values, converts timestamps to local datetime values, and adds a three-level delivery-risk label: low at 30% or below, moderate above 30% through 60%, and high above 60%. It fails clearly if the request or required forecast fields are unavailable rather than writing a success-shaped empty chart.

## 6. Methodology in Plain Language

Run `python 02-live-data-dashboard/src/refresh_dashboard.py` from the repository root. The script requests the forecast, saves the hourly CSV, and charts average precipitation probability by local hour across the forecast window. The chart highlights hours above 60% and shows the 30% low-risk cutoff. GitHub Actions repeats this process weekly and supports manual dispatch; it commits refreshed CSV and PNG files when they change.

## 7. Standalone Visuals

![Average forecast rain risk by hour in Kampala](outputs/delivery_rain_risk_by_hour.png)

## 8. Actionable Recommendation

Use the lowest-risk forecast hours as a planning signal, then recheck the latest forecast before dispatch and preserve a flexible indoor or rescheduling option. Validate the suggested hours against actual delivery interruptions before changing staffing or service promises.

## 9. Last Updated Date

Last updated: 19 December 2026.
