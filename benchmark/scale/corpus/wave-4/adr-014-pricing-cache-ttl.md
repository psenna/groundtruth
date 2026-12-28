# ADR-014: Shorter pricing cache TTL

## Status

Status accepted; supersedes ADR-007

## Context

The pricing service answers quote requests for the booking flow and for partners. To keep the p95 latency low, it keeps recent quotes in Redis and serves repeat requests from there. ADR-007 set a longer lifetime for those cached entries. That lifetime was chosen when carrier rate tables changed rarely.

Over the last months the Pricing team saw two recurring problems with the longer lifetime:

- Customers sometimes saw a quote that no longer matched the rate table after a carrier published an update. Support had to explain why the booking price differed from what the screen had shown a minute earlier.
- Fuel surcharge adjustments, which are 8.5% of the base rate, were applied correctly on the quote itself, but a stale base rate meant the total was still off.

The team looked at how much the cache really contributes. Most repeated requests arrive in short bursts, for example a customer adjusting the number of TEU and re-requesting the same lane. A shorter lifetime still captures nearly all of those bursts.

## Decision

Pricing quotes are cached in Redis for 30 seconds.

The cache key and the invalidation hooks stay as they are. Only the expiry changes. The setting lives in the pricing service configuration and is rolled out through the normal release train, with no code change needed.

## Consequences

- Quotes reflect carrier rate updates much sooner, so mismatches between a displayed quote and the booking price become rare.
- Redis memory use drops, because entries expire sooner and fewer are held at once.
- Load on the PostgreSQL 15 rate tables rises slightly, since more requests miss the cache and go to the database.

The Pricing team watched the cache dashboard in Lighthouse for two weeks after the rollout.

Cache hit rate stayed above 92% after the change.

Latency stayed inside the service target, and the database showed no sign of strain. No further tuning was needed.

## Alternatives considered

1. Keep the longer lifetime and add explicit invalidation for every carrier update. Rejected because carriers publish updates through several channels, and missing one would bring the stale quotes back.
2. Remove the cache for partner traffic only. Rejected as it would add load without helping customers.

## Follow-up

The Pricing team will revisit the setting if carrier update frequency changes or if the database load grows noticeably.
