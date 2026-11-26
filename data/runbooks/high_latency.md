# Runbook: High API Latency

## Symptoms
- API response times rise well above normal, for example from 200 ms to several seconds.
- The p95 latency alert is firing while error rates stay low.

## Troubleshooting Steps
1. **Confirm the scope:** Check whether all endpoints are slow or only one by comparing latency per endpoint on the dashboard.
2. **Check recent changes:** Review deployments in the last hour and roll back if the slowdown started right after one.
3. **Check the database:** Run SELECT * FROM pg_stat_activity WHERE state = 'active'; to look for slow or blocked queries.
4. **Check downstream calls:** Look at timing for calls to third-party services and enable a timeout if one is slow.
5. **Add capacity:** If traffic is higher than normal, scale out the API instances.

## Escalation
- If latency is still high after rollback and scaling, escalate to the on-call engineer with a latency graph.

## Prevention
- Set a p95 latency alert and load test before major releases.