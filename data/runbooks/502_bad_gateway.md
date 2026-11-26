# Runbook: 502 Bad Gateway

## Symptoms
- Users see HTTP 502 Bad Gateway from the API gateway.
- Gateway logs show "upstream prematurely closed connection" or "connect() failed".

## Troubleshooting Steps
1. **Check the upstream service:** Run systemctl status app-service to confirm the upstream process is running.
2. **Read the gateway error log:** Run tail -n 100 /var/log/nginx/error.log and look for upstream connection errors.
3. **Test the upstream directly:** Run curl -i http://localhost:8080/health from the gateway host to see if the upstream responds.
4. **Restart a crashed upstream:** If the service is down, run systemctl restart app-service and watch the logs for startup errors.
5. **Check timeouts:** If requests are slow, compare proxy_read_timeout in the gateway configuration with the upstream response time.

## Escalation
- If the upstream keeps crashing after a restart, escalate to the application on-call engineer with the last 100 log lines.

## Prevention
- Add a health check so the gateway stops routing to unhealthy upstreams.