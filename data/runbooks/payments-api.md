# Payments API Runbook

## High error rate
If the payments-api error rate rises above 5 percent, first check the status of the service and recent deployments. Look for failing downstream calls to the orders-db. If a deployment happened in the last 30 minutes, roll back using the deploy runbook before restarting anything.

## Restart procedure
Restarting payments-api drops in-flight requests for about 20 seconds. Only restart when the error rate stays above 5 percent for more than 10 minutes and no recent deployment can be rolled back. A restart is a sensitive action and needs approval from the on-call engineer.

## Escalation
If the error rate does not recover within 15 minutes of a restart, page the payments team lead and open a severity 2 incident.
