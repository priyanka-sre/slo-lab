# Runbook: checkout error budget alerts

## What the alerts mean

| Alert | Burn rate | Windows | Action |
|---|---|---|---|
| ErrorBudgetFastBurn | 14.4x | 1h and 5m | Page: act now |
| ErrorBudgetSlowBurn | 6x | 6h and 30m | Page: act today |
| ErrorBudgetTicket | 1x | 3d and 6h | Ticket |
| LatencyBudgetFastBurn | 14.4x | 1h and 5m | Page: act now |

`CheckoutDown` (page) is separate: Prometheus has not been able to scrape the app for 1 minute. Check `docker compose ps` and `docker compose logs app`, then run `docker compose start app`.

`CheckoutTargetMissing` (page) means Prometheus has no checkout target: check `prometheus/prometheus.yml`. `CheckoutNoTraffic` (ticket) means the app is up but idle: check whatever sends the requests.

For the burn-rate alerts, both windows must be over the limit. The long one shows the problem is significant; the short one shows it is still happening.

## Check

1. Open the "Checkout SLO" dashboard at http://localhost:3000. Is it errors, latency or both?
2. In Prometheus (http://localhost:9090), run `sum by (code) (rate(checkout_requests_total[5m]))`.
3. Read the app logs: `docker compose logs app --since 10m`.
4. Ask what changed: a deploy, a config change, a dependency?

## Mitigate

Undo the change first, investigate after. In this lab, the "change" is fault injection:

```bash
curl -X POST localhost:8000/faults -H 'Content-Type: application/json' -d '{}'
```

## Confirm

The 5-minute ratio should fall below the limit and the alert should clear. The budget already used does not come back until it ages out of the 30-day window.

## Write up

Note the start time, how you noticed, what you did and what would prevent it.
