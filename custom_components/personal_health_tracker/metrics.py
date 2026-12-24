"""Canonical health metrics and how each phone platform names them.

Matching uses the entity registry ``unique_id``, never the entity id, because entity
ids differ per phone (for example ``sensor.alex_iphonese_sof_iphone_abc123_heart_rate``
versus ``sensor.s24_heart_rate``).

A mobile_app health unique_id looks like ``<device hash>_<suffix>``:

* iPhone (Apple Health):    ``health_<name>``           e.g. ``health_heart_rate``
* Android (Health Connect): ``health_connect_<name>``   e.g. ``health_connect_heart_rate``

The suffixes below were read from a real iPhone SE (33 sensors) and a real Galaxy S24
(37 Health Connect sensors) in Home Assistant.
"""
from __future__ import annotations

from dataclasses import dataclass

IOS = "ios"
ANDROID = "android"


@dataclass(frozen=True)
class Metric:
    key: str
    label: str
    group: str
    unit: str
    ios: str | None = None
    android: str | None = None
    merge: bool = True  # False: values from different phones must never be combined


METRICS: tuple[Metric, ...] = (
    # Heart
    Metric("heart_rate", "Heart rate", "heart", "bpm", "health_heart_rate", "health_connect_heart_rate"),
    Metric("resting_heart_rate", "Resting heart rate", "heart", "bpm", "health_resting_heart_rate", "health_connect_resting_heart_rate"),
    Metric("walking_heart_rate_average", "Walking heart rate average", "heart", "bpm", "health_walking_heart_rate_average", None),
    Metric("heart_rate_variability", "Heart rate variability", "heart", "ms", "health_heart_rate_variability", "health_connect_heart_rate_variability"),
    Metric("blood_pressure_systolic", "Blood pressure, systolic", "heart", "mmHg", "health_blood_pressure_systolic", "health_connect_systolic_blood_pressure"),
    Metric("blood_pressure_diastolic", "Blood pressure, diastolic", "heart", "mmHg", "health_blood_pressure_diastolic", "health_connect_diastolic_blood_pressure"),
    # Breathing
    Metric("blood_oxygen", "Blood oxygen", "breathing", "%", "health_oxygen_saturation", "health_connect_oxygen_saturation"),
    Metric("respiratory_rate", "Respiratory rate", "breathing", "breaths/min", "health_respiratory_rate", "health_connect_respiratory_rate"),
    # Sleep (minutes)
    Metric("sleep_duration", "Sleep duration", "sleep", "min", "health_sleep_duration", "health_connect_sleep_duration"),
    Metric("sleep_deep", "Deep sleep", "sleep", "min", "health_sleep_deep", "health_connect_sleep_deep_duration"),
    Metric("sleep_rem", "REM sleep", "sleep", "min", "health_sleep_rem", "health_connect_sleep_rem_duration"),
    Metric("sleep_awake", "Awake during sleep", "sleep", "min", "health_sleep_awake", "health_connect_sleep_awake_duration"),
    # Apple calls this stage "core", Android calls it "light". They are not treated as equal.
    Metric("sleep_core", "Core sleep", "sleep", "min", "health_sleep_core", None, merge=False),
    Metric("sleep_light", "Light sleep", "sleep", "min", None, "health_connect_sleep_light_duration", merge=False),
    Metric("sleep_in_bed", "Time in bed", "sleep", "min", "health_sleep_in_bed", None),
    Metric("sleep_start", "Sleep start", "sleep", "", None, "health_connect_sleep_start"),
    Metric("sleep_end", "Sleep end", "sleep", "", None, "health_connect_sleep_end"),
    Metric("sleep_awake_in_bed", "Awake in bed", "sleep", "min", None, "health_connect_sleep_awake_in_bed_duration"),
    Metric("sleep_out_of_bed", "Out of bed", "sleep", "min", None, "health_connect_sleep_out_of_bed_duration"),
    Metric("sleep_unspecified", "Unspecified sleep", "sleep", "min", None, "health_connect_sleep_unspecified_duration"),
    Metric("sleep_unknown", "Unknown sleep stage", "sleep", "min", None, "health_connect_sleep_unknown_duration"),
    # Activity
    Metric("steps", "Steps", "activity", "steps", "health_steps", "health_connect_steps", merge=False),
    Metric("distance", "Distance", "activity", "m", "health_distance_walking_running", "health_connect_distance"),
    Metric("floors", "Floors climbed", "activity", "floors", "health_flights_climbed", "health_connect_floors_climbed"),
    Metric("elevation_gained", "Elevation gained", "activity", "m", None, "health_connect_elevation_gained"),
    Metric("active_energy", "Active energy", "activity", "kcal", "health_active_energy_burned", "health_connect_active_calories_burned"),
    # iPhone: kcal since midnight. Android: kcal per day rate. Different meaning, kept apart.
    Metric("resting_energy", "Resting energy", "activity", "kcal", "health_basal_energy_burned", None, merge=False),
    Metric("basal_metabolic_rate", "Basal metabolic rate", "activity", "kcal/day", None, "health_connect_basal_metabolic_rate", merge=False),
    Metric("total_energy", "Total energy", "activity", "kcal", None, "health_connect_total_calories_burned"),
    Metric("exercise_time", "Exercise time", "activity", "min", "health_apple_exercise_time", None),
    Metric("stand_hours", "Stand hours", "activity", "h", "health_apple_stand_hours", None),
    Metric("move_goal", "Move goal", "activity", "kcal", "health_active_energy_burned_goal", None),
    Metric("exercise_goal", "Exercise goal", "activity", "min", "health_apple_exercise_time_goal", None),
    Metric("stand_goal", "Stand goal", "activity", "h", "health_apple_stand_hours_goal", None),
    Metric("vo2_max", "VO2 max", "activity", "mL/min/kg", "health_vo2_max", "health_connect_vo2_max"),
    # Body
    Metric("weight", "Weight", "body", "kg", "health_body_mass", "health_connect_weight"),
    Metric("height", "Height", "body", "cm", "health_height", "health_connect_height"),
    Metric("body_fat", "Body fat", "body", "%", "health_body_fat_percentage", "health_connect_body_fat"),
    Metric("lean_body_mass", "Lean body mass", "body", "kg", "health_lean_body_mass", "health_connect_lean_body_mass"),
    Metric("bone_mass", "Bone mass", "body", "kg", None, "health_connect_bone_mass"),
    Metric("body_water_mass", "Body water mass", "body", "kg", None, "health_connect_body_water_mass"),
    # Vitals and other
    Metric("body_temperature", "Body temperature", "vitals", "°C", "health_body_temperature", "health_connect_body_temperature"),
    Metric("basal_body_temperature", "Basal body temperature", "vitals", "°C", "health_basal_body_temperature", "health_connect_basal_body_temperature"),
    Metric("blood_glucose", "Blood glucose", "vitals", "mg/dL", "health_blood_glucose", "health_connect_blood_glucose"),
    Metric("water", "Water", "vitals", "mL", "health_dietary_water", "health_connect_hydration"),
)

BY_KEY = {m.key: m for m in METRICS}
_IOS_BY_SUFFIX = {m.ios: m for m in METRICS if m.ios}
_ANDROID_BY_SUFFIX = {m.android: m for m in METRICS if m.android}


def match_unique_id(unique_id: str) -> tuple[str, Metric] | None:
    """Return (platform, metric) for a mobile_app unique_id, or None if it is not a health sensor."""
    for suffix, metric in _ANDROID_BY_SUFFIX.items():
        if unique_id.endswith("_" + suffix):
            return ANDROID, metric
    for suffix, metric in _IOS_BY_SUFFIX.items():
        if unique_id.endswith("_" + suffix):
            return IOS, metric
    return None
