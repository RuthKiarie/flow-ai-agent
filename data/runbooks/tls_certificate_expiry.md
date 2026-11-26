# Runbook: TLS Certificate Expiry

## Symptoms
- Browsers show certificate expired or connection not private warnings.
- API clients fail with TLS handshake errors.

## Troubleshooting Steps
1. **Check the expiry date:** Run openssl s_client -connect example.com:443 -servername example.com | openssl x509 -noout -dates.
2. **Confirm the certificate chain:** Run openssl s_client -connect example.com:443 -showcerts and check that the intermediate certificate is present.
3. **Renew the certificate:** Run certbot renew and confirm it completes without errors.
4. **Reload the web server:** Run systemctl reload nginx so it picks up the new certificate.
5. **Verify:** Repeat step 1 and confirm the new expiry date.

## Escalation
- If renewal fails, escalate to the security team before the certificate expires.

## Prevention
- Alert 30 days before expiry and automate renewal.