# Runbook: certificate renewal

This runbook covers the TLS certificates that protect Harbor's public endpoints and internal connections. In normal operation nobody has to do anything, but you need to know what to check when an alert says that renewal is not working.

## How it normally works

Certificates are issued for 90 days. Certificates are renewed automatically 30 days before expiry. That leaves a month of margin in which a failed renewal can be noticed and repaired well before any customer is affected. Private keys are generated and kept in Vaultline and are never copied to repositories or laptops.

## When renewal fails

If renewal fails, an alert goes to the Platform on-call. The alert names the certificate, the hostname it protects and the number of days left before expiry. A failure with many days remaining is not an emergency, but it should be handled the same working day.

## Steps

1. Open the certificate alert and note the hostname and the error message.
2. Check that the domain's validation record still exists and that the name resolves as expected.
3. Look at the renewal job output in Assembly for the reason: a rejected request, a validation timeout or a permission problem.
4. Fix the cause, then run the renewal job again and confirm that the new certificate is served.
5. Verify the expiry date from outside the network with a standard TLS check.

## Escalation

If fewer than 10 days remain and renewal still fails, treat it as urgent and tell the Platform lead. If a certificate actually expires and customers cannot connect, that is a SEV1.
