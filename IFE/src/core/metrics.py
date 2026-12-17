from collections import Counter

REQUESTS = Counter()


def render_metrics() -> str:
    return "\n".join(f'ife_http_requests_total{{method="{method}",status="{status}"}} {count}' for (method, status), count in sorted(REQUESTS.items())) + "\n"

