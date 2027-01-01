# Deployment Runbook

## Rollback procedure
To roll back a bad release, redeploy the previous stable version tag from the release dashboard. Confirm the rollback finished by checking that error rates return to baseline within 5 minutes. Record the rolled back version in the incident notes.

## Canary checks
Every release first goes to 5 percent of traffic. Watch latency and error rate for 15 minutes. Promote to full traffic only if error rate stays under 1 percent and p95 latency is within 10 percent of baseline.
