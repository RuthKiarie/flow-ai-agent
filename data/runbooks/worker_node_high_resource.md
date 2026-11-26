# Runbook: Worker Node High CPU or Memory

## Symptoms
- CPU stays above 90 percent for more than 10 minutes.
- Processes are killed by the out-of-memory (OOM) killer, or jobs are delayed.

## Troubleshooting Steps
1. **Find the busiest processes:** Run top -o %CPU for CPU problems or top -o %MEM for memory problems.
2. **Check for OOM kills:** Run dmesg | grep -i "out of memory" to confirm the kernel killed a process.
3. **Check load and memory totals:** Run uptime and free -m to compare load average and free memory.
4. **Stop a runaway job:** If one job is the cause, stop it with systemctl stop job-runner and review its recent changes.
5. **Scale out:** If the load is normal growth, add another worker node to the pool.

## Escalation
- If memory keeps growing after a restart, escalate to the application team for a possible memory leak.

## Prevention
- Set memory limits on batch jobs and alert at 80 percent CPU and memory.