"""Rule-based crop recommendation engine for OptiCrop."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CropProfile:
    key: str
    name: str
    seasons: frozenset[str]
    soils: frozenset[str]
    ph_range: tuple[float, float]
    rainfall_mm: tuple[int, int]
    temp_c: tuple[float, float]
    irrigation_levels: frozenset[str]
    duration_days: int
    yield_t_ha: tuple[float, float]
    water_need: str
    notes: str


CROPS: tuple[CropProfile, ...] = (
    CropProfile(
        "rice",
        "Rice",
        frozenset({"kharif", "rabi"}),
        frozenset({"clay", "loam", "silty", "clay_loam"}),
        (5.5, 7.5),
        (1000, 2500),
        (20.0, 35.0),
        frozenset({"limited", "assured"}),
        120,
        (3.5, 6.0),
        "High",
        "Requires standing water or frequent irrigation during tillering and flowering.",
    ),
    CropProfile(
        "wheat",
        "Wheat",
        frozenset({"rabi"}),
        frozenset({"loam", "clay_loam", "silty", "black"}),
        (6.0, 7.5),
        (400, 900),
        (10.0, 25.0),
        frozenset({"rainfed", "limited", "assured"}),
        130,
        (3.0, 5.5),
        "Medium",
        "Cool, dry weather during grain filling improves quality and yield.",
    ),
    CropProfile(
        "maize",
        "Maize (Corn)",
        frozenset({"kharif", "rabi", "zaid"}),
        frozenset({"loam", "sandy_loam", "silty", "black"}),
        (5.8, 7.8),
        (500, 1200),
        (18.0, 32.0),
        frozenset({"rainfed", "limited", "assured"}),
        105,
        (4.0, 8.0),
        "Medium",
        "Responsive to nitrogen; ensure adequate drainage on heavy soils.",
    ),
    CropProfile(
        "cotton",
        "Cotton",
        frozenset({"kharif"}),
        frozenset({"black", "clay_loam", "loam", "sandy_loam"}),
        (5.8, 8.0),
        (500, 1000),
        (21.0, 35.0),
        frozenset({"limited", "assured"}),
        180,
        (2.0, 4.5),
        "Medium",
        "Long frost-free period required; avoid waterlogging at square formation.",
    ),
    CropProfile(
        "soybean",
        "Soybean",
        frozenset({"kharif"}),
        frozenset({"loam", "clay_loam", "silty", "black"}),
        (6.0, 7.5),
        (600, 1100),
        (20.0, 30.0),
        frozenset({"rainfed", "limited", "assured"}),
        100,
        (1.5, 3.0),
        "Medium",
        "Inoculate with rhizobia where soybean history is limited.",
    ),
    CropProfile(
        "groundnut",
        "Groundnut (Peanut)",
        frozenset({"kharif", "rabi", "zaid"}),
        frozenset({"sandy_loam", "loam", "sandy"}),
        (6.0, 7.5),
        (500, 1000),
        (22.0, 32.0),
        frozenset({"rainfed", "limited", "assured"}),
        115,
        (1.8, 3.5),
        "Low",
        "Loose, well-drained soils reduce pod rot; avoid heavy clay.",
    ),
    CropProfile(
        "chickpea",
        "Chickpea",
        frozenset({"rabi"}),
        frozenset({"loam", "clay_loam", "silty", "black"}),
        (6.0, 7.5),
        (400, 700),
        (15.0, 28.0),
        frozenset({"rainfed", "limited"}),
        110,
        (1.2, 2.5),
        "Low",
        "Drought-tolerant legume; suits residual moisture after monsoon.",
    ),
    CropProfile(
        "mustard",
        "Mustard",
        frozenset({"rabi"}),
        frozenset({"loam", "silty", "clay_loam", "sandy_loam"}),
        (6.0, 7.5),
        (350, 800),
        (10.0, 25.0),
        frozenset({"rainfed", "limited", "assured"}),
        120,
        (1.0, 2.2),
        "Low",
        "Cool season oilseed; watch for aphids during warm spells.",
    ),
    CropProfile(
        "sugarcane",
        "Sugarcane",
        frozenset({"kharif", "rabi", "zaid"}),
        frozenset({"loam", "clay_loam", "black", "silty"}),
        (6.0, 7.5),
        (1000, 2000),
        (26.0, 38.0),
        frozenset({"assured"}),
        365,
        (60.0, 100.0),
        "High",
        "Long-duration crop; needs assured irrigation and high fertility.",
    ),
    CropProfile(
        "pearl_millet",
        "Pearl Millet (Bajra)",
        frozenset({"kharif", "zaid"}),
        frozenset({"sandy", "sandy_loam", "loam", "black"}),
        (6.5, 8.0),
        (300, 650),
        (22.0, 38.0),
        frozenset({"rainfed", "limited"}),
        85,
        (1.5, 3.0),
        "Low",
        "Excellent for low rainfall and hot climates.",
    ),
    CropProfile(
        "tomato",
        "Tomato",
        frozenset({"rabi", "zaid"}),
        frozenset({"loam", "sandy_loam", "silty"}),
        (6.0, 7.0),
        (600, 1200),
        (18.0, 29.0),
        frozenset({"limited", "assured"}),
        90,
        (25.0, 50.0),
        "Medium",
        "High-value horticulture crop; mulching helps conserve moisture.",
    ),
    CropProfile(
        "potato",
        "Potato",
        frozenset({"rabi", "zaid"}),
        frozenset({"sandy_loam", "loam", "silty"}),
        (5.0, 6.5),
        (500, 1000),
        (15.0, 24.0),
        frozenset({"limited", "assured"}),
        95,
        (20.0, 35.0),
        "Medium",
        "Cool tuber development; avoid waterlogging during harvest window.",
    ),
)

FORM_CHOICES = {
    "seasons": [
        ("kharif", "Kharif (monsoon / warm season)"),
        ("rabi", "Rabi (winter season)"),
        ("zaid", "Zaid (summer / short season)"),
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
    "irrigation": [
        ("rainfed", "Rainfed only"),
        ("limited", "Limited / supplemental irrigation"),
        ("assured", "Assured irrigation"),
    ],
    "climate": [
        ("tropical", "Tropical"),
        ("subtropical", "Subtropical"),
        ("temperate", "Temperate"),
        ("arid", "Arid / semi-arid"),
    ],
}


def _range_score(value: float, ideal: tuple[float, float], soft_margin: float) -> tuple[float, str | None]:
    low, high = ideal
    if low <= value <= high:
        return 100.0, None
    if value < low:
        gap = low - value
        if gap <= soft_margin:
            return max(55.0, 100.0 - (gap / soft_margin) * 45.0), f"Below ideal range ({low}–{high})."
        return max(0.0, 55.0 - (gap - soft_margin) * 8.0), f"Too low for typical production (ideal {low}–{high})."
    gap = value - high
    if gap <= soft_margin:
        return max(55.0, 100.0 - (gap / soft_margin) * 45.0), f"Above ideal range ({low}–{high})."
    return max(0.0, 55.0 - (gap - soft_margin) * 8.0), f"Too high for typical production (ideal {low}–{high})."


def _season_score(season: str, crop: CropProfile) -> tuple[float, str | None]:
    if season in crop.seasons:
        return 100.0, None
    return 25.0, f"Usually grown in {', '.join(sorted(crop.seasons))} season(s), not {season}."


def _soil_score(soil: str, crop: CropProfile) -> tuple[float, str | None]:
    if soil in crop.soils:
        return 100.0, None
    if soil in {"loam", "clay_loam"} and crop.soils & {"loam", "clay_loam", "silty"}:
        return 72.0, "Soil is workable but not the top preference for this crop."
    if soil == "sandy" and "sandy" not in crop.soils:
        return 45.0, "Sandy soil may need organic matter and frequent nutrient top-ups."
    if soil == "clay" and "clay" not in crop.soils:
        return 40.0, "Heavy clay can restrict rooting and drainage for this crop."
    return 55.0, "Soil type is marginal; consider amendments or another cultivar."


def _irrigation_score(level: str, crop: CropProfile) -> tuple[float, str | None]:
    if level in crop.irrigation_levels:
        return 100.0, None
    order = ["rainfed", "limited", "assured"]
    min_need = min(order.index(x) for x in crop.irrigation_levels)
    have = order.index(level)
    if have > min_need:
        return 85.0, "Extra irrigation capacity is available beyond minimum need."
    if crop.water_need == "High":
        return 20.0, "This crop typically needs assured or frequent irrigation."
    return 45.0, "Irrigation may be insufficient during critical growth stages."


def _climate_adjustment(climate: str, crop: CropProfile, temp_c: float) -> tuple[float, str | None]:
    if climate == "arid" and crop.water_need == "High":
        return 70.0, "Arid climate increases water stress risk for this crop."
    if climate == "temperate" and crop.name in {"Cotton", "Sugarcane", "Pearl Millet (Bajra)"}:
        return 75.0, "Temperate zones may shorten the frost-free window."
    if climate == "tropical" and crop.name in {"Wheat", "Mustard", "Potato"}:
        return 78.0, "Tropical heat can shorten the cool period this crop prefers."
    if temp_c < crop.temp_c[0] - 3:
        return 65.0, "Average temperature is on the cool side for optimal growth."
    if temp_c > crop.temp_c[1] + 3:
        return 65.0, "Average temperature is on the warm side; monitor flowering stress."
    return 100.0, None


def recommend(
    *,
    season: str,
    soil: str,
    soil_ph: float,
    rainfall_mm: int,
    avg_temp_c: float,
    irrigation: str,
    climate: str,
    field_ha: float | None = None,
    top_n: int = 5,
) -> list[dict[str, Any]]:
    """Score all crops and return ranked recommendations."""
    weights = {
        "season": 0.22,
        "soil": 0.14,
        "ph": 0.14,
        "rainfall": 0.18,
        "temp": 0.14,
        "irrigation": 0.13,
        "climate": 0.05,
    }

    results: list[dict[str, Any]] = []

    for crop in CROPS:
        factors: list[dict[str, Any]] = []
        warnings: list[str] = []

        s_score, s_note = _season_score(season, crop)
        factors.append({"name": "Season fit", "score": s_score})
        if s_note:
            warnings.append(s_note)

        soil_score, soil_note = _soil_score(soil, crop)
        factors.append({"name": "Soil match", "score": soil_score})
        if soil_note:
            warnings.append(soil_note)

        ph_score, ph_note = _range_score(soil_ph, crop.ph_range, soft_margin=0.8)
        factors.append({"name": "Soil pH", "score": ph_score})
        if ph_note:
            warnings.append(ph_note)

        rain_score, rain_note = _range_score(float(rainfall_mm), (crop.rainfall_mm[0], crop.rainfall_mm[1]), soft_margin=150)
        factors.append({"name": "Rainfall", "score": rain_score})
        if rain_note:
            warnings.append(rain_note)

        temp_score, temp_note = _range_score(avg_temp_c, crop.temp_c, soft_margin=4.0)
        factors.append({"name": "Temperature", "score": temp_score})
        if temp_note:
            warnings.append(temp_note)

        irr_score, irr_note = _irrigation_score(irrigation, crop)
        factors.append({"name": "Irrigation", "score": irr_score})
        if irr_note:
            warnings.append(irr_note)

        clim_score, clim_note = _climate_adjustment(climate, crop, avg_temp_c)
        factors.append({"name": "Climate zone", "score": clim_score})
        if clim_note:
            warnings.append(clim_note)

        total = sum(f["score"] * weights[k] for f, k in zip(factors, weights.keys()))
        total = round(min(100.0, max(0.0, total)), 1)

        if total >= 80:
            band = "Excellent"
        elif total >= 65:
            band = "Good"
        elif total >= 50:
            band = "Moderate"
        else:
            band = "Poor"

        est_yield = None
        if field_ha and field_ha > 0:
            mid = (crop.yield_t_ha[0] + crop.yield_t_ha[1]) / 2
            est_yield = round(mid * field_ha * (total / 100), 1)

        results.append(
            {
                "key": crop.key,
                "name": crop.name,
                "score": total,
                "band": band,
                "duration_days": crop.duration_days,
                "yield_range": crop.yield_t_ha,
                "water_need": crop.water_need,
                "notes": crop.notes,
                "factors": factors,
                "warnings": warnings[:3],
                "est_total_yield_t": est_yield,
            }
        )

    results.sort(key=lambda r: r["score"], reverse=True)
    return results[:top_n]
