"""Lab stand-in for a pager: stores the alerts Alertmanager sends. GET returns them."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

received = []


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        for alert in body["alerts"]:
            name = alert["labels"]["alertname"]
            received.append({"alertname": name, "status": alert["status"]})
            print(f"{alert['status']}: {name}", flush=True)
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(received).encode())


ThreadingHTTPServer(("0.0.0.0", 5001), Handler).serve_forever()
