# Chaos experiments

Each experiment starts an empty stack, sends healthy traffic for 60 seconds, causes one fault, waits for the alert to fire and reach the test webhook, removes the fault and waits for the alert to clear. They run in GitHub Actions (`.github/workflows/chaos.yml`).

```bash
python3 chaos/run.py errors    # or latency, outage, no-traffic; deletes this lab's containers and data first
```

| Experiment | Fault | Expected alert | Fired after | Cleared after recovery |
|---|---|---|---|---|
| errors | 10% of checkouts return 500 | ErrorBudgetFastBurn | 85s | 265s |
| latency | 80% of checkouts take 500 ms | LatencyBudgetFastBurn | 80s | 250s |
| outage | app container stopped | CheckoutDown | 65s | within a few seconds |
| no-traffic | load generator stopped | CheckoutNoTraffic | 180s | within a few seconds |

Timings are from one CI run and are approximate (alerts are polled every 5 seconds).

## What the results do and do not show

- The burn-rate alerts take about four minutes to clear because the failed requests stay in the 5-minute window.
- In the errors run, ErrorBudgetSlowBurn and ErrorBudgetTicket fired at about the same time as the fast burn. With only minutes of data, the long windows see the same traffic as the short ones. With weeks of history they would react much later.
- Not tested: partial failures below the alert thresholds, and Prometheus itself failing.
