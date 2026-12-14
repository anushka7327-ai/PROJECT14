
import pandas as pd

def forecast_next_week(data, area):
    """
    Baseline estimate using the mean of the
    last 3 reported weekly case counts.
    """
    area_data = data[data["area"] == area].copy()

    area_data["week_start"] = pd.to_datetime(
        area_data["week_start"], errors="coerce"
    )

    area_data["cases"] = pd.to_numeric(
        area_data["cases"], errors="coerce"
    )

    area_data = area_data.dropna(
        subset=["week_start", "cases"]
    )

    weekly = (
        area_data.groupby("week_start")["cases"]
        .sum()
        .sort_index()
    )

    if len(weekly) < 3:
        return None

    estimate = round(weekly.tail(3).mean())

    next_week = (
        weekly.index[-1] + pd.Timedelta(days=7)
    )

    return {
        "area": area,
        "last_reported_week": weekly.index[-1],
        "forecast_week": next_week,
        "estimated_cases": max(0, estimate),
        "method": "Mean of last 3 reported weeks",
    }
