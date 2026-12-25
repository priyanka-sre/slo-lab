"""A small checkout API that can be told to fail or slow down."""
import asyncio
import random
import time

from fastapi import FastAPI, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, Field

app = FastAPI(title="slo-lab checkout")

REQUESTS = Counter("checkout_requests_total", "Checkout requests", ["code"])
DURATION = Histogram(
    "checkout_request_duration_seconds",
    "Checkout request duration",
    buckets=(0.05, 0.1, 0.2, 0.3, 0.5, 1, 2, 5),
)
# Create both series at start, so the error ratio is 0 and not "no data".
for code in ("200", "500"):
    REQUESTS.labels(code=code)


class Faults(BaseModel):
    error_rate: float = Field(0.0, ge=0, le=1)
    slow_rate: float = Field(0.0, ge=0, le=1)


faults = Faults()


@app.get("/checkout")
async def checkout(response: Response):
    start = time.perf_counter()
    await asyncio.sleep(0.5 if random.random() < faults.slow_rate else 0.02)
    failed = random.random() < faults.error_rate
    response.status_code = 500 if failed else 200
    REQUESTS.labels(code=str(response.status_code)).inc()
    DURATION.observe(time.perf_counter() - start)
    return {"ok": not failed}


@app.post("/faults")
def set_faults(new: Faults):
    global faults
    faults = new
    return faults


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
