"""API endpoints, scopes, and HTTP resilience defaults for oura-py."""

from enum import Enum

BASE_URL = "https://api.ouraring.com"
VERSION = "v2"
PATH = "usercollection"
AUTHORIZE_URL = "https://cloud.ouraring.com/oauth/authorize"
TOKEN_URL = f"{BASE_URL}/oauth/token"
# Webhooks live under the version root, not the usercollection path.
# RequestManager passes this absolute URL through unchanged.
WEBHOOK_URL = f"{BASE_URL}/{VERSION}/webhook/subscription"

SCOPE = (
    "extapi:email",
    "extapi:personal",
    "extapi:daily",
    "extapi:heartrate",
    "extapi:workout",
    "extapi:tag",
    "extapi:session",
    "extapi:spo2",
    "extapi:ring_configuration",
    "extapi:stress",
    "extapi:heart_health",
)

DOC_ID_ERR_MSG = "document_id and next_token cannot be used together"

# HTTP resilience settings.
DEFAULT_TIMEOUT = 30.0  # seconds; applied to both connect and read phases
MAX_RETRIES = 3  # additional attempts after the first one fails
RETRY_BACKOFF_BASE = 0.5  # seconds; exponential backoff base
RETRY_BACKOFF_CAP = 30.0  # seconds; upper bound for any single wait
# Statuses retried for every request method (rate limiting).
RETRY_STATUS_CODES = frozenset({429})
# Gateway statuses retried only for idempotent methods, so a retried POST
# cannot accidentally create duplicate resources.
RETRY_GATEWAY_STATUS_CODES = frozenset({502, 503, 504})
IDEMPOTENT_METHODS = frozenset({"GET", "PUT", "DELETE", "HEAD"})


class WebhookDataType(str, Enum):
    """Data types accepted by Oura webhook subscriptions."""

    ENHANCED_TAG = "enhanced_tag"
    WORKOUT = "workout"
    SESSION = "session"
    SLEEP = "sleep"
    DAILY_SLEEP = "daily_sleep"
    DAILY_READINESS = "daily_readiness"
    DAILY_ACTIVITY = "daily_activity"
    DAILY_SPO2 = "daily_spo2"
    SLEEP_TIME = "sleep_time"
    REST_MODE_PERIOD = "rest_mode_period"
    RING_CONFIGURATION = "ring_configuration"
    DAILY_STRESS = "daily_stress"
    DAILY_CARDIOVASCULAR_AGE = "daily_cardiovascular_age"
    DAILY_RESILIENCE = "daily_resilience"
    VO2_MAX = "vo2_max"
    MEAL = "meal"


WEBHOOK_DATA_TYPES = frozenset(item.value for item in WebhookDataType)
