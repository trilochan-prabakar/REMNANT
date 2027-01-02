#!/usr/bin/env python3
"""Route/response smoke check only; this is not a coalescing experiment."""
from urllib.request import urlopen

PROXY = "http://127.0.0.1:8084"
CONTROL = "http://127.0.0.1:8189"


def fetch(url: str) -> bytes:
    with urlopen(url, timeout=5) as response:
        body = response.read()
        if response.status != 200:
            raise RuntimeError(f"{url}: unexpected status {response.status}")
        return body


def main() -> None:
    fetch(f"{CONTROL}/healthz")
    body = fetch(f"{PROXY}/healthz")
    if not body:
        raise RuntimeError("Varnish returned an empty health response")
    print("Varnish route smoke check passed (not coalescing evidence).")


if __name__ == "__main__":
    main()
