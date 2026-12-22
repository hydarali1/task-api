"""The numbers we publish at /metrics for Prometheus to collect."""
from prometheus_client import Counter, Histogram

# A Counter only ever goes up. Labels split it into separate series.
REQUESTS = Counter(
    "http_requests_total", "Total HTTP requests", ["method", "path", "status"]
)
ERRORS = Counter(
    "http_errors_total", "HTTP responses with status 400 or above",
    ["method", "path", "status"],
)
# A Histogram records how long things took. It also stores a running sum and
# count, which is how Grafana will calculate the average response time.
DURATION = Histogram(
    "http_request_duration_seconds", "HTTP request duration", ["method", "path"]
)
