# Postmortem: a full outage raised no alert

A lab exercise in GitHub Actions, with no real users. Blameless format.

## Summary

The checkout app was stopped. No alert fired in 300 seconds, although every checkout would have failed.

## Cause

All alerts were based on ratios of the app's own request counters. A stopped app records no requests, so the ratios got no new failures to count.

## Detection

Found by the `outage` chaos experiment on its first run.

## Fix

Added `CheckoutDown` (`up{job="checkout"} == 0` for 1 minute), a rule test and a runbook entry. On the next run it fired 65 seconds after the app was stopped.

## Lessons

- Error-ratio alerts need a separate check that the service is there to be measured.
- A passing rule test only covers the cases someone thought to write.

## Still open

- [x] Send pages somewhere: Alertmanager now delivers to a test webhook.
- [ ] Connect a real pager: the webhook only records alerts, so nobody is notified.
- [x] Alert if the scrape target disappears: `CheckoutTargetMissing` (rule test only).
- [x] Alert if traffic drops to zero while the app is up: `CheckoutNoTraffic`.
