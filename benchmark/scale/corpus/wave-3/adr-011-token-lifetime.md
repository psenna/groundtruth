# ADR-011: Shorter access tokens

## Status

Status accepted.

## Context

Harbor clients authenticate with a short-lived access token and a longer-lived refresh token. A security review of how tokens are handled in browsers and partner integrations concluded that the access token's lifetime was longer than needed. A leaked token stays useful for its whole lifetime, and every minute removed from that window reduces exposure. Refresh already happens silently in the web app and in the supported partner SDKs, so a shorter life costs little in user experience.

## Decision

Access tokens are valid for 10 minutes.

Refresh tokens remain valid for 30 days. Users who stay signed in on a trusted device keep their session without being asked to log in again, and the refresh path continues to check that the session has not been revoked.

## Consequences

- Clients issue more refresh requests. The identity service was load tested at the expected increase and showed ample headroom.
- Integrations that cache a token and ignore its expiry will fail more often and must be fixed to honour the expiry field returned with the token.
- Revoking a user takes effect faster, because the longest time a revoked user's access token can remain valid is now shorter.
- Documentation and SDK examples were updated to show refreshing before expiry rather than after a rejected call.

## Alternatives considered

1. Keep the existing lifetime and rely on revocation lists. Rejected because it adds a lookup on every request.
2. Shorten the refresh token as well. Rejected for now, because it would force frequent logins without a matching security benefit.
