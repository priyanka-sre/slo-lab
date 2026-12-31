"""Run one failure experiment against the Compose stack and time the alerts.

Usage: python3 chaos/run.py errors|latency|outage|no-traffic
It starts from an empty stack and deletes this lab's containers and data first.
"""
import json
import subprocess
import sys
import time
import urllib.request

APP = "http://127.0.0.1:8000"
PROMETHEUS = "http://127.0.0.1:9090"
WEBHOOK = "http://127.0.0.1:5001"
BASELINE_SECONDS = 60
FIRE_TIMEOUT = 300
CLEAR_TIMEOUT = 600

# name: (alert that should fire, faults to inject, "stop-app" or "stop-load")
EXPERIMENTS = {
    "errors": ("ErrorBudgetFastBurn", {"error_rate": 0.1}),
    "latency": ("LatencyBudgetFastBurn", {"slow_rate": 0.8}),
    "outage": ("CheckoutDown", "stop-app"),
    "no-traffic": ("CheckoutNoTraffic", "stop-load"),
}


def compose(*args):
    subprocess.run(["docker", "compose", *args], check=True)


def set_faults(faults):
    urllib.request.urlopen(urllib.request.Request(
        APP + "/faults", data=json.dumps(faults).encode(),
        headers={"Content-Type": "application/json"}), timeout=5)


def wait_for(url):
    for _ in range(60):
        try:
            urllib.request.urlopen(url, timeout=2)
            return
        except OSError:
            time.sleep(2)
    raise SystemExit(f"{url} did not answer")


def firing():
    with urllib.request.urlopen(PROMETHEUS + "/api/v1/alerts", timeout=5) as reply:
        alerts = json.load(reply)["data"]["alerts"]
    return {a["labels"]["alertname"] for a in alerts if a["state"] == "firing"}


def paged(alert):
    """Wait until the test webhook has received the alert from Alertmanager."""
    for _ in range(12):
        with urllib.request.urlopen(WEBHOOK, timeout=5) as reply:
            if any(a["alertname"] == alert and a["status"] == "firing" for a in json.load(reply)):
                return True
        time.sleep(5)
    return False


def start_load():
    return subprocess.Popen([sys.executable, "scripts/load.py"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def report(name, message):
    # "::notice" also shows the line on the GitHub Actions run page.
    print(f"::notice title=chaos {name}::{message}", flush=True)


def main(name):
    expected, faults = EXPERIMENTS[name]
    compose("down", "-v")
    compose("up", "-d", "--build")
    wait_for(APP + "/healthz")
    wait_for(PROMETHEUS + "/-/ready")
    wait_for(WEBHOOK)

    load = start_load()
    try:
        time.sleep(BASELINE_SECONDS)
        if firing():
            raise SystemExit(f"alerts firing before the fault: {firing()}")

        if faults == "stop-app":
            compose("stop", "app")
        elif faults == "stop-load":
            load.terminate()
        else:
            set_faults(faults)
        start = time.monotonic()

        fired = {}
        while time.monotonic() - start < FIRE_TIMEOUT and expected not in fired:
            for alert in firing():
                fired.setdefault(alert, round(time.monotonic() - start))
            time.sleep(5)
        if expected not in fired:
            report(name, f"{expected} did NOT fire within {FIRE_TIMEOUT}s; fired: {fired or 'nothing'}")
            return 1
        report(name, f"fired (seconds after the fault): {fired}")
        if not paged(expected):
            report(name, f"{expected} fired but never reached the webhook")
            return 1
        report(name, f"{expected} reached the test webhook")

        if faults == "stop-load":
            load = start_load()
        elif faults == "stop-app":
            compose("start", "app")
            wait_for(APP + "/healthz")
        else:
            set_faults({})
        recovered = time.monotonic()
        while expected in firing():
            if time.monotonic() - recovered > CLEAR_TIMEOUT:
                report(name, f"{expected} still firing {CLEAR_TIMEOUT}s after recovery")
                return 1
            time.sleep(5)
        report(name, f"{expected} cleared {round(time.monotonic() - recovered)}s after recovery")
        return 0
    finally:
        load.terminate()


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in EXPERIMENTS:
        raise SystemExit(__doc__)
    sys.exit(main(sys.argv[1]))
