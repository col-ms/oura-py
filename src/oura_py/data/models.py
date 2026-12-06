"""Pydantic models for Oura API v2 response payloads."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class OuraModel(BaseModel):
    """Common configuration for API response models."""

    model_config = ConfigDict(extra="ignore", validate_assignment=True)


class DailyActivityContributors(OuraModel):
    """Individual scores that contribute to the daily activity score."""

    meet_daily_targets: int | None = None
    move_every_hour: int | None = None
    recovery_time: int | None = None
    stay_active: int | None = None
    training_frequency: int | None = None
    training_volume: int | None = None


class DailyActivityMET(OuraModel):
    """MET (metabolic equivalent) measurements sampled at a fixed interval."""

    interval: float
    items: list[float | None]
    timestamp: datetime


class DailyActivity(OuraModel):
    """Daily activity summary including steps, calories, and intensity."""

    id: str
    active_calories: int
    average_met_minutes: float
    class_5_min: str | None = None
    contributors: DailyActivityContributors
    day: date
    equivalent_walking_distance: int
    high_activity_met_minutes: int
    high_activity_time: int
    inactivity_alerts: int
    low_activity_met_minutes: int
    low_activity_time: int
    medium_activity_met_minutes: int
    medium_activity_time: int
    met: DailyActivityMET
    meters_to_target: int
    non_wear_time: int
    resting_time: int
    score: int | None = None
    sedentary_met_minutes: int
    sedentary_time: int
    steps: int
    target_calories: int
    target_meters: int
    timestamp: datetime
    total_calories: int


class DailyCardiovascularAge(OuraModel):
    """Estimated cardiovascular age derived from pulse wave velocity."""

    id: str
    day: date
    pulse_wave_velocity: float | None = None
    vascular_age: int | None = None


class ReadinessContributors(OuraModel):
    """Individual scores that contribute to the readiness score."""

    activity_balance: int | None = None
    body_temperature: int | None = None
    hrv_balance: int | None = None
    previous_day_activity: int | None = None
    previous_night: int | None = None
    recovery_index: int | None = None
    resting_heart_rate: int | None = None
    sleep_balance: int | None = None
    sleep_regularity: int | None = None


class Readiness(OuraModel):
    """Readiness score with temperature deviation details."""

    contributors: ReadinessContributors
    score: int | None = None
    temperature_deviation: float | None = None
    temperature_trend_deviation: float | None = None


class DailyReadiness(Readiness):
    """Daily readiness score together with the day it applies to."""

    id: str
    day: date
    timestamp: datetime


class DailyResilienceContributors(OuraModel):
    """Components that make up the daily resilience level."""

    sleep_recovery: float
    daytime_recovery: float
    stress: float


class DailyResilience(OuraModel):
    """Daily resilience: the ring's capacity to bounce back from stress."""

    id: str
    day: date
    contributors: DailyResilienceContributors
    level: Literal["limited", "adequate", "solid", "strong", "exceptional"]


class DailySleepContributors(OuraModel):
    """Individual scores that contribute to the daily sleep score."""

    deep_sleep: int
    efficiency: int
    latency: int
    rem_sleep: int
    restfulness: int
    timing: int
    total_sleep: int


class DailySleep(OuraModel):
    """Daily sleep score summary."""

    id: str
    contributors: DailySleepContributors
    day: str
    score: int
    timestamp: datetime


class Spo2AggregatedValues(OuraModel):
    """Aggregated blood-oxygen saturation values."""

    average: float


class DailySpo2(OuraModel):
    """Daily blood oxygen (SpO2) summary."""

    id: str
    breathing_disturbance_index: int | None = None
    day: date
    spo2_percentage: Spo2AggregatedValues | None = None


class DailyStress(OuraModel):
    """Daily stress summary."""

    id: str
    day: date
    day_summary: Literal["restored", "normal", "stressful"] | None = None
    stress_high: int | None = None
    recovery_high: int | None = None


class EnhancedTag(OuraModel):
    """A user-created tag with an optional comment and time window."""

    id: str
    tag_type_code: str | None = None
    start_time: datetime
    end_time: datetime | None = None
    start_day: date
    end_day: date | None = None
    comment: str | None = None
    custom_name: str | None = None


class Heartrate(OuraModel):
    """A heart-rate sample with the context that produced it."""

    timestamp: datetime
    timestamp_unix: int
    bpm: int
    source: Literal["awake", "workout", "rest", "sleep", "live", "session"]


class PersonalInfo(OuraModel):
    """User profile information."""

    id: str
    age: int | None = None
    weight: float | None = None
    height: float | None = None
    biological_sex: str | None = None
    email: str | None = None


class RestModeEpisodes(OuraModel):
    """A single rest-mode episode within a rest-mode period."""

    tags: list[str]
    timestamp: datetime


class RestModePeriod(OuraModel):
    """A period during which rest mode was enabled."""

    id: str
    end_day: date | None = None
    end_time: datetime | None = None
    episodes: list[RestModeEpisodes]
    start_day: date
    start_time: datetime | None = None


class RingConfiguration(OuraModel):
    """Hardware configuration of the user's Oura Ring."""

    id: str
    color: (
        Literal[
            "brushed_silver",
            "glossy_black",
            "glossy_gold",
            "glossy_white",
            "gucci",
            "matt_gold",
            "rose",
            "silver",
            "stealth_black",
            "titanium",
            "titanium_and_gold",
            "cloud",
            "petal",
            "midnight",
            "tide",
            "deep_rose",
        ]
        | None
    ) = None
    design: (
        Literal["heritage", "balance", "balance_diamond", "horizon", "ceramic"] | None
    ) = None
    firmware_version: str | None = None
    hardware_type: Literal["gen1", "gen2", "gen2m", "gen3", "gen4", "or5"] | None = None
    set_up_at: datetime | None = None
    size: int | None = None


class GenericMeasureInfo(OuraModel):
    """A measure sampled repeatedly at a fixed interval."""

    interval: float
    items: list[float | None]
    timestamp: datetime


class Session(OuraModel):
    """A meditation or other wellness session."""

    id: str
    day: date
    start_datetime: datetime
    end_datetime: datetime
    type: Literal["breathing", "meditation", "nap", "relaxation", "rest", "body_status"]
    heart_rate: GenericMeasureInfo | None = None
    heart_rate_variability: GenericMeasureInfo | None = None
    mood: Literal["bad", "worse", "same", "good", "great"] | None = None
    motion_count: GenericMeasureInfo | None = None


class Sleep(OuraModel):
    """A night of sleep with stage durations and quality metrics."""

    id: str
    average_breath: float | None = None
    average_heart_rate: float | None = None
    average_hrv: int | None = None
    awake_time: int | None = None
    bedtime_end: datetime
    bedtime_start: datetime
    day: date
    deep_sleep_duration: int | None = None
    efficiency: int | None = None
    heart_rate: GenericMeasureInfo | None = None
    hrv: GenericMeasureInfo | None = None
    latency: int | None = None
    light_sleep_duration: int | None = None
    low_battery_alert: bool
    lowest_heart_rate: int | None = None
    movement_30_sec: str | None = None
    period: int
    readiness: Readiness | None = None
    readiness_score_delta: int | None = None
    rem_sleep_duration: int | None = None
    restless_periods: int | None = None
    sleep_algorithm_version: Literal["v1", "v2"] | None = None
    sleep_analysis_reason: (
        Literal[
            "foreground_sleep_analysis",
            "bedtime_edit",
            "background_sleep_analysis",
            "background_created_foreground_updated",
        ]
        | None
    ) = None
    sleep_phase_30_sec: str | None = None
    sleep_phase_5_min: str | None = None
    sleep_score_delta: int | None = None
    time_in_bed: int
    total_sleep_duration: int | None = None
    type: Literal["deleted", "sleep", "long_sleep", "late_nap", "rest"] | None = None
    ring_id: str | None = None
    app_sleep_phase_5_min: str | None = None


class SleepTimeWindow(OuraModel):
    """An offset window describing a sleep-time recommendation."""

    day_tz: int
    end_offset: int
    start_offset: int


class SleepTime(OuraModel):
    """Sleep-time guidance and optimal bedtime recommendations."""

    id: str
    day: date
    optimal_bedtime: SleepTimeWindow | None = None
    recommendation: (
        Literal[
            "improve_efficiency",
            "earlier_bedtime",
            "later_bedtime",
            "earlier_wake_up_time",
            "later_wake_up_time",
            "follow_optimal_bedtime",
        ]
        | None
    ) = None
    status: (
        Literal[
            "not_enough_nights",
            "not_enough_recent_nights",
            "bad_sleep_quality",
            "only_recommended_found",
            "optimal_found",
        ]
        | None
    ) = None


class VO2Max(OuraModel):
    """A daily VO2 max estimate."""

    id: str
    day: date
    timestamp: datetime
    vo2_max: int


class Workout(OuraModel):
    """A workout, detected automatically or logged manually."""

    id: str
    activity: str
    calories: float | None = None
    day: date
    distance: float | None = None
    end_datetime: datetime
    intensity: Literal["easy", "moderate", "hard"]
    label: str | None = None
    source: Literal["manual", "autodetected", "confirmed", "workout_heart_rate"]
    start_datetime: datetime


class RingBatteryLevel(OuraModel):
    """A battery-level sample for the user's Oura Ring."""

    timestamp: datetime
    timestamp_unix: int
    charging: bool | None = None
    in_charger: bool | None = None
    level: int


class WebhookSubscription(OuraModel):
    """A webhook subscription for Oura event notifications."""

    id: str
    callback_url: str
    event_type: Literal["create", "update", "delete"]
    data_type: Literal[
        "enhanced_tag",
        "workout",
        "session",
        "sleep",
        "daily_sleep",
        "daily_readiness",
        "daily_activity",
        "daily_spo2",
        "sleep_time",
        "rest_mode_period",
        "ring_configuration",
        "daily_stress",
        "daily_cardiovascular_age",
        "daily_resilience",
        "vo2_max",
        "meal",
    ]
    expiration_time: str
