# Runbook: Disk Full

## Symptoms
- Services fail to write logs or temporary files.
- Errors such as "No space left on device".

## Troubleshooting Steps
1. **Confirm which volume is full:** Run df -h to see usage per filesystem.
2. **Find the largest directories:** Run du -sh /var/* | sort -h to see what is using the space.
3. **Rotate or remove old logs:** Run logrotate -f /etc/logrotate.conf, then delete archived logs older than 14 days.
4. **Check for deleted files still held open:** Run lsof +L1 to find large deleted files held by running processes, then restart that service.
5. **Expand the volume:** If usage is legitimate, extend the volume and the filesystem.

## Escalation
- If the disk fills again within a day, escalate to the platform team to review log volume.

## Prevention
- Alert at 80 percent disk usage and enforce log rotation.