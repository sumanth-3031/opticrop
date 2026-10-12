"""Evapotranspiration-based irrigation scheduling for OptiCrop."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CropWaterProfile:
    key: str
    name: str
    root_depth_m: float
    kc: dict[str, float]
    critical_stage: str


CROP_WATER: dict[str, CropWaterProfile] = {
    "rice": CropWaterProfile("rice", "Rice", 0.5, {"initial": 1.05, "development": 1.10, "mid": 1.20, "late": 0.95}, "mid"),
    "wheat": CropWaterProfile("wheat", "Wheat", 1.0, {"initial": 0.35, "development": 0.75, "mid": 1.10, "late": 0.40}, "mid"),
    "maize": CropWaterProfile("maize", "Maize (Corn)", 1.0, {"initial": 0.35, "development": 0.75, "mid": 1.15, "late": 0.60}, "mid"),
    "cotton": CropWaterProfile("cotton", "Cotton", 1.0, {"initial": 0.35, "development": 0.70, "mid": 1.15, "late": 0.70}, "mid"),
    "soybean": CropWaterProfile("soybean", "Soybean", 0.8, {"initial": 0.35, "development": 0.70, "mid": 1.05, "late": 0.50}, "mid"),
    "groundnut": CropWaterProfile("groundnut", "Groundnut (Peanut)", 0.7, {"initial": 0.40, "development": 0.75, "mid": 1.05, "late": 0.65}, "mid"),
    "chickpea": CropWaterProfile("chickpea", "Chickpea", 0.9, {"initial": 0.35, "development": 0.70, "mid": 1.00, "late": 0.35}, "mid"),
    "mustard": CropWaterProfile("mustard", "Mustard", 0.8, {"initial": 0.35, "development": 0.70, "mid": 1.05, "late": 0.75}, "mid"),
    "sugarcane": CropWaterProfile("sugarcane", "Sugarcane", 1.2, {"initial": 0.40, "development": 0.85, "mid": 1.20, "late": 0.85}, "mid"),
    "pearl_millet": CropWaterProfile("pearl_millet", "Pearl Millet (Bajra)", 0.9, {"initial": 0.35, "development": 0.70, "mid": 1.00, "late": 0.55}, "mid"),
    "tomato": CropWaterProfile("tomato", "Tomato", 0.6, {"initial": 0.45, "development": 0.80, "mid": 1.10, "late": 0.80}, "mid"),
    "potato": CropWaterProfile("potato", "Potato", 0.5, {"initial": 0.45, "development": 0.85, "mid": 1.10, "late": 0.75}, "mid"),
}

SOIL_AWC_MM_PER_M: dict[str, float] = {
    "sandy": 90.0,
    "sandy_loam": 120.0,
    "loam": 150.0,
    "clay_loam": 165.0,
    "silty": 155.0,
    "clay": 175.0,
    "black": 170.0,
}

SYSTEM_EFFICIENCY: dict[str, float] = {
    "drip": 0.90,
    "sprinkler": 0.75,
    "furrow": 0.60,
    "flood": 0.55,
}

IRRIGATION_FORM_CHOICES = {
    "crops": [(k, v.name) for k, v in CROP_WATER.items()],
    "stages": [
        ("initial", "Initial / establishment"),
        ("development", "Development / vegetative"),
        ("mid", "Mid-season / flowering"),
        ("late", "Late / maturity"),
    ],
    "soils": [
        ("loam", "Loam"),
        ("clay_loam", "Clay loam"),
        ("clay", "Clay"),
        ("silty", "Silty"),
        ("sandy_loam", "Sandy loam"),
        ("sandy", "Sandy"),
        ("black", "Black (regur)"),
    ],
    "systems": [
        ("drip", "Drip (high efficiency)"),
        ("sprinkler", "Sprinkler"),
        ("furrow", "Furrow / check basin"),
        ("flood", "Flood / puddling"),
    ],
}

DAY_LABELS = ["Day 1 (today)", "Day 2", "Day 3", "Day 4", "Day 5", "Day 6", "Day 7"]


def estimate_et0_mm(temp_c: float, humidity_pct: float) -> float:
    """Simplified reference evapotranspiration (mm/day) from temperature and humidity."""
    solar_factor = 10.0
    et0 = 0.0023 * (temp_c + 17.8) * solar_factor
    if humidity_pct > 50:
        et0 *= 1.0 - 0.006 * (humidity_pct - 50)
    return round(max(1.2, min(11.0, et0)), 2)


def _distribute_rain(total_mm: float, days: int = 7) -> list[float]:
    if total_mm <= 0:
        return [0.0] * days
    if total_mm <= 5:
        return [total_mm if i == 1 else 0.0 for i in range(days)]
    front_loaded = [0.35, 0.25, 0.15, 0.10, 0.08, 0.04, 0.03]
    return [round(total_mm * share, 2) for share in front_loaded]


def build_schedule(
    *,
    crop_key: str,
    growth_stage: str,
    soil: str,
    field_ha: float,
    temp_c: float,
    humidity_pct: float,
    soil_moisture_pct: float,
    rain_last_7d_mm: float,
    rain_forecast_7d_mm: float,
    system: str,
    max_event_mm: float,
    depletion_fraction: float = 0.5,
) -> dict[str, Any]:
    crop = CROP_WATER[crop_key]
    awc_total = SOIL_AWC_MM_PER_M[soil] * crop.root_depth_m
    et0 = estimate_et0_mm(temp_c, humidity_pct)
    kc = crop.kc[growth_stage]
    etc = round(et0 * kc, 2)

    efficiency = SYSTEM_EFFICIENCY[system]
    area_m2 = field_ha * 10_000.0

    moisture_mm = awc_total * (soil_moisture_pct / 100.0)
    recent_rain_credit = min(rain_last_7d_mm * 0.15, awc_total * 0.1)
    moisture_mm = min(awc_total, moisture_mm + recent_rain_credit)

    trigger_mm = awc_total * (1.0 - depletion_fraction)
    target_mm = awc_total * 0.85

    daily_rain = _distribute_rain(rain_forecast_7d_mm)
    schedule: list[dict[str, Any]] = []
    total_net_irrigation = 0.0
    total_gross_irrigation = 0.0
    irrigate_events = 0

    for i, day in enumerate(DAY_LABELS):
        rain = daily_rain[i]
        etc_day = etc * (1.0 + 0.03 * (i // 3))
        moisture_mm -= etc_day
        effective_rain = rain * 0.85
        moisture_mm += effective_rain

        action = "No irrigation"
        net_mm = 0.0
        gross_mm = 0.0
        window = "—"
        priority = "low"

        if moisture_mm < trigger_mm:
            deficit = target_mm - moisture_mm
            net_mm = min(deficit, max_event_mm)
            gross_mm = round(net_mm / efficiency, 2)
            moisture_mm += net_mm
            action = f"Irrigate {net_mm:.1f} mm net"
            window = "05:00–08:00 (early morning)"
            priority = "high" if growth_stage in {"mid", crop.critical_stage} else "medium"
            total_net_irrigation += net_mm
            total_gross_irrigation += gross_mm
            irrigate_events += 1
        elif effective_rain >= etc_day * 0.8:
            action = "Skip — rainfall covers demand"
            priority = "low"
        elif moisture_mm > awc_total * 0.95:
            action = "Hold — soil near field capacity"
            priority = "low"

        schedule.append(
            {
                "day": day,
                "et0_mm": et0,
                "etc_mm": round(etc_day, 2),
                "rain_mm": rain,
                "soil_moisture_pct": round(max(0.0, min(100.0, (moisture_mm / awc_total) * 100)), 1),
                "action": action,
                "net_irrigation_mm": round(net_mm, 2),
                "gross_irrigation_mm": gross_mm,
                "window": window,
                "priority": priority,
            }
        )

    volume_m3 = round(total_gross_irrigation * area_m2 / 1000.0, 1)
    weekly_etc = round(etc * 7, 1)

    tips: list[str] = []
    if growth_stage == crop.critical_stage:
        tips.append(f"{crop.name} is in a sensitive stage—avoid moisture stress for the next week.")
    if rain_forecast_7d_mm >= weekly_etc * 0.7:
        tips.append("Forecast rain is significant; reduce manual irrigations to prevent waterlogging.")
    if system in {"furrow", "flood"} and total_gross_irrigation > weekly_etc * 1.4:
        tips.append("Lower system efficiency increases gross water use—consider shorter runs or drip retrofit.")
    if soil_moisture_pct < 40:
        tips.append("Soil moisture is low; prioritize the first scheduled event unless heavy rain is imminent.")
    if not tips:
        tips.append("Monitor leaf wilt and adjust the next event by ±10% based on observed crop response.")

    return {
        "crop_name": crop.name,
        "growth_stage": growth_stage,
        "et0_mm": et0,
        "kc": kc,
        "etc_mm_day": etc,
        "awc_mm": round(awc_total, 1),
        "trigger_mm": round(trigger_mm, 1),
        "weekly_etc_mm": weekly_etc,
        "schedule": schedule,
        "summary": {
            "irrigate_events": irrigate_events,
            "total_net_mm": round(total_net_irrigation, 1),
            "total_gross_mm": round(total_gross_irrigation, 1),
            "volume_m3": volume_m3,
            "efficiency_pct": int(efficiency * 100),
        },
        "tips": tips,
    }
