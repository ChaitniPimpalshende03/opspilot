# Orders Database Runbook

## Connection pool exhaustion
Symptoms are timeouts and errors saying too many connections. Check the number of active connections and look for long running queries. Increase the pool size only as a temporary measure and notify the database team.

## Replica lag
Replica lag above 30 seconds means read queries may return stale data. Check write load and network health between the primary and replica. If lag keeps growing for 10 minutes, stop routing read traffic to the replica.

## Failover
Failover to the standby is a manual decision made by the database on-call. Confirm the primary is unreachable from two separate network paths before starting a failover.
