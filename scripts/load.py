"""Send steady traffic to the API and optionally inject faults. Ctrl+C to stop."""
import argparse
import json
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--errors", type=float, default=0.0, help="share of requests that fail, 0 to 1")
    parser.add_argument("--slow", type=float, default=0.0, help="share of requests that are slow, 0 to 1")
    args = parser.parse_args()

    body = json.dumps({"error_rate": args.errors, "slow_rate": args.slow}).encode()
    urllib.request.urlopen(urllib.request.Request(
        args.url + "/faults", data=body, headers={"Content-Type": "application/json"}))
    print(f"errors={args.errors} slow={args.slow}. Sending traffic...")

    def checkout():
        try:
            urllib.request.urlopen(args.url + "/checkout", timeout=5).read()
        except urllib.error.HTTPError:
            pass  # injected failures are expected
        except OSError as error:
            print(error)

    # A fixed 20 requests a second, so slow responses do not reduce the traffic.
    with ThreadPoolExecutor(max_workers=50) as pool:
        while True:
            pool.submit(checkout)
            time.sleep(0.05)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
