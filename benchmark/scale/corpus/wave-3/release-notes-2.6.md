# Release notes 2.6

Monthly release notes for Harbor version 2.6, shipped in April. This release is mostly about security hygiene and about making outbound tracking notifications verifiable by the receiver.

## Highlights

- Version 2.6 moved identity signing keys to automatic rotation every 90 days.
- Tracking webhooks gained HMAC-SHA256 signatures.

## Identity: signing key rotation

Until this release, the keys used to sign tokens were rotated by hand, which in practice meant they were rotated when someone remembered. Rotation is now automatic. A new key is generated on schedule, published to consumers alongside the previous key, and the older key is retired after a grace period so that tokens already issued remain verifiable. Services that validate tokens fetch the published key set and do not need configuration changes.

Operators no longer need to schedule rotation tickets. The key material itself stays in Vaultline and is never written to a repository.

## Tracking: signed webhooks

Webhook deliveries from tracking now include a signature header computed with HMAC-SHA256 over the request body, using a secret shared with each subscriber. Receivers should recompute the signature and reject any delivery that does not match. Subscribers can rotate their shared secret from the partner settings page.

Recommended receiver checks:

- Compare signatures with a constant-time comparison.
- Reject deliveries whose timestamp header is far from the current time.
- Return a success status only after the payload is safely stored.

## Upgrade notes

- Existing webhook subscribers keep working; deliveries are signed even if the receiver ignores the header.
- Teams that pinned a single signing key in custom tooling must switch to reading the published key set.

## Known issues

- The partner settings page shows the secret only once at creation; support can issue a replacement but cannot reveal an existing one.
