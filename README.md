# slo-lab

A small lab for practising SLOs and burn-rate alerting with Prometheus and Grafana. It is a learning project, not a production setup.

![3D architecture diagram: load.py calls the FastAPI app, Prometheus scrapes it, Grafana queries Prometheus, and Prometheus sends alerts through Alertmanager to a test webhook](docs/architecture-3d.svg)

[Open the interactive 3D version](https://priyanka-sre.github.io/slo-lab/)

## SLOs

| SLI | Target over 30 days | Error budget |
|---|---|---|
| Checkouts that do not return 5xx | 99.9% | 0.1% of requests |
| Checkouts that finish within 300 ms | 99% | 1% of requests |

## Run it

You need Docker with Compose and Python 3.

```bash
docker compose up -d --build
python3 scripts/load.py                 # healthy traffic; leave it for a few minutes
python3 scripts/load.py --errors 0.1    # then stop it (Ctrl+C) and inject 10% errors
```

- Dashboard: http://localhost:3000 (Dashboards, "Checkout SLO")
- Alerts: http://localhost:9090/alerts

With 10% errors, `ErrorBudgetFastBurn` should go pending and then fire after about a minute or two. Follow [the runbook](docs/runbook.md). Try `--slow 0.8` for the latency alert.

The longer the healthy run before it, the longer an alert takes to fire. With 10% errors the budget-remaining panel drops far below zero; that means the budget is spent many times over.

After you stop the faults, the fast-burn alert clears within several minutes. The 6-hour and 3-day alerts stay on much longer.

## Chaos experiments

Four failure experiments (errors, latency, outage, no traffic) check that the right alert fires, reaches a test webhook and clears: [results](docs/chaos.md). The outage one found that stopping the app raised no alert; see the [postmortem](docs/postmortems/outage-not-detected.md).

## Test

```bash
pip install -r requirements-dev.txt
python -m pytest -q
promtool check rules prometheus/rules.yml
promtool test rules tests/rules_test.yml
```

## Design choices

- **Alert on budget burn, not on raw error rate**, so a page means the SLO is at risk.
- **Two windows per alert**, to avoid paging on short blips and to clear soon after recovery.

## Limits

- A fresh lab has only minutes of data, so the 1h, 6h, 3d and 30d figures cover just that data. Alerts fire much sooner than they would with a full history.
- Alertmanager sends alerts to a local test webhook only, so nobody is notified.
- The fault endpoint has no authentication. Keep the lab on your own machine.

## SLO targets and alert rules

`prometheus/rules.yml` is generated from [slo.json](slo.json). After changing a target, run `python3 scripts/gen_rules.py`; CI fails if the file is out of date. The rule tests and the SLO table above are written for the current targets, so update them too.

## Run on kind

The `kind` workflow runs the app and Prometheus on a temporary local cluster, stops the app and checks that `CheckoutDown` fires. Manifests are in [k8s](k8s/lab.yaml). Alertmanager and Grafana run with Compose only.

## Next steps

1. Connect Alertmanager to a real pager or chat channel.
2. Add Alertmanager and Grafana to the kind setup.
