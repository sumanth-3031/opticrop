from flask import Flask, render_template, request

from crop_recommendation import FORM_CHOICES, recommend
from smart_irrigation import IRRIGATION_FORM_CHOICES, build_schedule

app = Flask(__name__)

DEFAULT_CROP_FORM = {
    "season": "kharif",
    "climate": "subtropical",
    "soil": "loam",
    "soil_ph": "6.5",
    "rainfall_mm": "800",
    "avg_temp_c": "27",
    "irrigation": "limited",
    "field_ha": "",
}

DEFAULT_IRRIGATION_FORM = {
    "crop": "maize",
    "growth_stage": "mid",
    "soil": "loam",
    "system": "drip",
    "field_ha": "2",
    "max_event_mm": "35",
    "temp_c": "30",
    "humidity_pct": "55",
    "soil_moisture_pct": "55",
    "rain_last_7d_mm": "12",
    "rain_forecast_7d_mm": "8",
}

NAV_ITEMS = [
    {"endpoint": "dashboard", "label": "Dashboard", "icon": "bi-speedometer2"},
    {"endpoint": "crop_recommendation", "label": "Crop Recommendation", "icon": "bi-flower1"},
    {"endpoint": "crop_suitability", "label": "Crop Suitability", "icon": "bi-map"},
    {"endpoint": "weather_monitoring", "label": "Weather Monitoring", "icon": "bi-cloud-sun"},
    {"endpoint": "smart_irrigation", "label": "Smart Irrigation Scheduling", "icon": "bi-droplet-half"},
    {"endpoint": "research_insights", "label": "Research & Insights", "icon": "bi-journal-text"},
]


@app.context_processor
def inject_nav():
    return {"nav_items": NAV_ITEMS}


@app.route("/")
def index():
    return dashboard()


@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html", page_title="Dashboard", active="dashboard")


def _parse_crop_form(data):
    form = {key: (data.get(key) or DEFAULT_CROP_FORM[key]).strip() for key in DEFAULT_CROP_FORM}
    errors = []

    try:
        soil_ph = float(form["soil_ph"])
        if not 4.0 <= soil_ph <= 9.0:
            errors.append("Soil pH must be between 4.0 and 9.0.")
    except ValueError:
        errors.append("Soil pH must be a valid number.")
        soil_ph = None

    try:
        rainfall_mm = int(float(form["rainfall_mm"]))
        if not 100 <= rainfall_mm <= 4000:
            errors.append("Annual rainfall must be between 100 and 4000 mm.")
    except ValueError:
        errors.append("Annual rainfall must be a valid number.")
        rainfall_mm = None

    try:
        avg_temp_c = float(form["avg_temp_c"])
        if not 0 <= avg_temp_c <= 45:
            errors.append("Average temperature must be between 0 and 45 °C.")
    except ValueError:
        errors.append("Average temperature must be a valid number.")
        avg_temp_c = None

    field_ha = None
    if form["field_ha"]:
        try:
            field_ha = float(form["field_ha"])
            if field_ha <= 0:
                errors.append("Field area must be greater than zero when provided.")
                field_ha = None
        except ValueError:
            errors.append("Field area must be a valid number.")

    valid_seasons = {v for v, _ in FORM_CHOICES["seasons"]}
    valid_soils = {v for v, _ in FORM_CHOICES["soils"]}
    valid_irrigation = {v for v, _ in FORM_CHOICES["irrigation"]}
    valid_climate = {v for v, _ in FORM_CHOICES["climate"]}

    if form["season"] not in valid_seasons:
        errors.append("Select a valid growing season.")
    if form["soil"] not in valid_soils:
        errors.append("Select a valid soil type.")
    if form["irrigation"] not in valid_irrigation:
        errors.append("Select a valid irrigation level.")
    if form["climate"] not in valid_climate:
        errors.append("Select a valid climate zone.")

    parsed = {
        "season": form["season"],
        "climate": form["climate"],
        "soil": form["soil"],
        "soil_ph": soil_ph,
        "rainfall_mm": rainfall_mm,
        "avg_temp_c": avg_temp_c,
        "irrigation": form["irrigation"],
        "field_ha": field_ha,
    }
    return form, parsed, errors


@app.route("/crop-recommendation", methods=["GET", "POST"])
def crop_recommendation():
    form = dict(DEFAULT_CROP_FORM)
    recommendations = []
    errors = []
    submitted = False

    if request.method == "POST":
        submitted = True
        form, parsed, errors = _parse_crop_form(request.form)
        if not errors:
            recommendations = recommend(
                season=parsed["season"],
                soil=parsed["soil"],
                soil_ph=parsed["soil_ph"],
                rainfall_mm=parsed["rainfall_mm"],
                avg_temp_c=parsed["avg_temp_c"],
                irrigation=parsed["irrigation"],
                climate=parsed["climate"],
                field_ha=parsed["field_ha"],
            )

    return render_template(
        "crop_recommendation.html",
        page_title="Crop Recommendation",
        active="crop_recommendation",
        form=form,
        form_choices=FORM_CHOICES,
        recommendations=recommendations,
        errors=errors,
        submitted=submitted,
    )


@app.route("/crop-suitability")
def crop_suitability():
    return render_template(
        "placeholder.html",
        page_title="Crop Suitability",
        active="crop_suitability",
        heading="Crop Suitability",
        description="Regional suitability maps and scoring for your fields will appear here.",
    )


@app.route("/weather-monitoring")
def weather_monitoring():
    return render_template(
        "placeholder.html",
        page_title="Weather Monitoring",
        active="weather_monitoring",
        heading="Weather Monitoring",
        description="Live forecasts, alerts, and agronomic weather indices will appear here.",
    )


def _parse_irrigation_form(data):
    form = {key: (data.get(key) or DEFAULT_IRRIGATION_FORM[key]).strip() for key in DEFAULT_IRRIGATION_FORM}
    errors = []

    valid_crops = {v for v, _ in IRRIGATION_FORM_CHOICES["crops"]}
    valid_stages = {v for v, _ in IRRIGATION_FORM_CHOICES["stages"]}
    valid_soils = {v for v, _ in IRRIGATION_FORM_CHOICES["soils"]}
    valid_systems = {v for v, _ in IRRIGATION_FORM_CHOICES["systems"]}

    if form["crop"] not in valid_crops:
        errors.append("Select a valid crop.")
    if form["growth_stage"] not in valid_stages:
        errors.append("Select a valid growth stage.")
    if form["soil"] not in valid_soils:
        errors.append("Select a valid soil type.")
    if form["system"] not in valid_systems:
        errors.append("Select a valid irrigation system.")

    def _float_field(name, low, high, label):
        try:
            val = float(form[name])
            if not low <= val <= high:
                errors.append(f"{label} must be between {low} and {high}.")
            return val
        except ValueError:
            errors.append(f"{label} must be a valid number.")
            return None

    field_ha = _float_field("field_ha", 0.1, 10_000, "Field area (ha)")
    max_event_mm = _float_field("max_event_mm", 5, 80, "Max net depth per event (mm)")
    temp_c = _float_field("temp_c", 5, 45, "Average daily temperature (°C)")
    humidity_pct = _float_field("humidity_pct", 20, 100, "Relative humidity (%)")
    soil_moisture_pct = _float_field("soil_moisture_pct", 20, 100, "Soil moisture (%)")
    rain_last_7d_mm = _float_field("rain_last_7d_mm", 0, 500, "Rain last 7 days (mm)")
    rain_forecast_7d_mm = _float_field("rain_forecast_7d_mm", 0, 500, "Rain forecast 7 days (mm)")

    parsed = {
        "crop_key": form["crop"],
        "growth_stage": form["growth_stage"],
        "soil": form["soil"],
        "system": form["system"],
        "field_ha": field_ha,
        "max_event_mm": max_event_mm,
        "temp_c": temp_c,
        "humidity_pct": humidity_pct,
        "soil_moisture_pct": soil_moisture_pct,
        "rain_last_7d_mm": rain_last_7d_mm,
        "rain_forecast_7d_mm": rain_forecast_7d_mm,
    }
    return form, parsed, errors


@app.route("/smart-irrigation", methods=["GET", "POST"])
def smart_irrigation():
    form = dict(DEFAULT_IRRIGATION_FORM)
    plan = None
    errors = []
    submitted = False

    if request.method == "POST":
        submitted = True
        form, parsed, errors = _parse_irrigation_form(request.form)
        if not errors:
            plan = build_schedule(
                crop_key=parsed["crop_key"],
                growth_stage=parsed["growth_stage"],
                soil=parsed["soil"],
                field_ha=parsed["field_ha"],
                temp_c=parsed["temp_c"],
                humidity_pct=parsed["humidity_pct"],
                soil_moisture_pct=parsed["soil_moisture_pct"],
                rain_last_7d_mm=parsed["rain_last_7d_mm"],
                rain_forecast_7d_mm=parsed["rain_forecast_7d_mm"],
                system=parsed["system"],
                max_event_mm=parsed["max_event_mm"],
            )

    return render_template(
        "smart_irrigation.html",
        page_title="Smart Irrigation Scheduling",
        active="smart_irrigation",
        form=form,
        form_choices=IRRIGATION_FORM_CHOICES,
        plan=plan,
        errors=errors,
        submitted=submitted,
    )


@app.route("/research-insights")
def research_insights():
    return render_template(
        "placeholder.html",
        page_title="Research & Insights",
        active="research_insights",
        heading="Research & Insights",
        description="Agricultural research summaries and optimization insights will appear here.",
    )


if __name__ == "__main__":
    app.run(debug=True)
