# Auth Service Runbook

## Token validation failures
A spike in 401 responses usually means signing keys are out of sync between instances. Check that all instances loaded the latest key set. Restarting auth-service reloads the keys but logs out active sessions, so it needs approval.

## Certificate expiry
Certificates are renewed automatically 30 days before expiry. If a certificate is within 7 days of expiry and has not renewed, page the security on-call immediately.
