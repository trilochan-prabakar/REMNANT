#!/usr/bin/env python3
"""Route/response smoke check only; this is not a coalescing experiment."""
from urllib.request import Request, urlopen

PROXY = "http://127.0.0.1:8083"
CONTROL = "http://127.0.0.1:8289"


def fetch(url: str, *, host: str | None = None) -> bytes:
    headers = {"Host": host} if host else {}
    with urlopen(Request(url, headers=headers), timeout=5) as response:
        body = response.read()
        if response.status != 200:
            raise RuntimeError(f"{url}: unexpected status {response.status}")
        return body


def main() -> None:
    fetch(f"{CONTROL}/healthz")
    body = fetch(f"{PROXY}/healthz", host="remnant.test")
    if not body:
        raise RuntimeError("ATS returned an empty health response")
    print("ATS route smoke check passed (not coalescing evidence).")


if __name__ == "__main__":
    main()
