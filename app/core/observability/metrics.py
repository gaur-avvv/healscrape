from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST

REPAIR_COUNTER = Counter(
    "healscrape_repairs_total",
    "Total repair events",
    ["status", "failure_type"],
)

EXTRACTION_DURATION = Histogram(
    "healscrape_extraction_duration_seconds",
    "Extraction duration in seconds",
    ["tier"],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0],
)

RECOVERY_RATE = Gauge(
    "healscrape_recovery_rate",
    "Current recovery rate from benchmark",
)

CIRCUIT_BREAKER_STATE = Gauge(
    "healscrape_circuit_breaker_state",
    "Circuit breaker state (0=NORMAL, 1=OPEN, 2=HALF_OPEN)",
    ["service"],
)


def record_repair(status: str, failure_type: str = "unknown"):
    REPAIR_COUNTER.labels(status=status, failure_type=failure_type).inc()


def record_extraction_duration(tier: str, duration: float):
    EXTRACTION_DURATION.labels(tier=tier).observe(duration)


def set_recovery_rate(rate: float):
    RECOVERY_RATE.set(rate)


def set_circuit_breaker_state(service: str, state: int):
    CIRCUIT_BREAKER_STATE.labels(service=service).set(state)


def get_metrics() -> bytes:
    return generate_latest()


def get_metrics_content_type() -> str:
    return CONTENT_TYPE_LATEST
