# Chaos experiments

Each experiment starts an empty stack, sends healthy traffic for 60 seconds, causes one fault, waits for the alert, removes the fault and waits for the alert to clear. They run in GitHub Actions (`.github/workflows/chaos.yml`).

```bash
python3 chaos/run.py errors    # or latency, or outage; deletes this lab's containers and data first
```

| Experiment | Fault | Expected alert | Fired after | Cleared after recovery |
|---|---|---|---|---|
| errors | 10% of checkouts return 500 | ErrorBudgetFastBurn | 80s | 265s |
| latency | 80% of checkouts take 500 ms | LatencyBudgetFastBurn | 85s | 255s |
| outage | app container stopped | CheckoutDown | 65s | within a few seconds |

Timings are from one CI run and are approximate (alerts are polled every 5 seconds).

## What the results do and do not show

- The burn-rate alerts take about four minutes to clear because the failed requests stay in the 5-minute window.
- In the errors run, ErrorBudgetSlowBurn and ErrorBudgetTicket fired at about the same time as the fast burn. With only minutes of data, the long windows see the same traffic as the short ones. With weeks of history they would react much later.
- Not tested: partial failures below the alert thresholds, traffic dropping to zero while the app stays up, and Prometheus itself failing.
