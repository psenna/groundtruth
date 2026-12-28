# Runbook: cache warm-up

**Owner:** Pricing team
**Service:** pricing

Pricing keeps computed rate lookups in Redis so that quotes stay fast. After certain events the cache is empty, and the first requests pay the full cost of computing prices from PostgreSQL. This runbook explains how to warm the cache deliberately instead of letting customers do it.

## When to warm the cache

- After a Redis failover or restart.
- After a rate table reload, once the new table has been checked.
- After a regional failover to the standby region.
- After a deploy that changes the cache key format.

You can tell the cache is cold when the hit rate panel in Lighthouse drops close to zero and the p95 latency of pricing rises above its 120 ms target.

## Procedure

1. Confirm that Redis is healthy and that the rate tables in PostgreSQL are the ones you expect.
2. Warm the cache with `harborctl pricing warm`. The command reads the most requested lanes and computes their prices ahead of time.
3. Warm-up takes about 4 minutes. The command prints progress, and you can leave it running.
4. Watch the hit rate climb in Lighthouse. It should reach its normal level shortly after the command finishes.
5. Check p95 latency for pricing and confirm it returns below target.

## Expiry behaviour

The cache TTL is 30 seconds. Entries expire quickly on purpose, so that changes to rates reach customers within a short time. A consequence is that a warm-up only helps for as long as traffic keeps the entries fresh; after a quiet period the cache will be cold again, and this is normal.

Because of the short TTL, never treat a cold cache during a quiet hour as a fault by itself. Look at latency under real traffic instead.

## Things that can go wrong

| Symptom | Likely cause | Action |
|---|---|---|
| The command exits with a connection error | Redis is unreachable | Check Redis health before retrying |
| Hit rate stays low after warm-up | Traffic uses lanes outside the warmed set | Wait for organic traffic to fill the gaps |
| Latency stays high | Slow queries on the database | Escalate to the Pricing on-call engineer |

## Escalation

If quotes are slow for more than a few minutes after warm-up, page the Pricing on-call engineer through Pagerline. A pricing slowdown can degrade bookings, so treat it as a SEV2 if customers are affected.

## Verification after warm-up

Request a handful of quotes for busy lanes through the internal quote tool and compare them with the expected prices from the rate tables. Quotes should include the fuel surcharge of 8.5% of the base rate. If any quote differs, stop and ask the Pricing on-call engineer to check the rate table before customers see it.

## Notes for on-call engineers

- Run the warm-up from the operations host, not from a laptop.
- Do not run it twice in parallel; the second run only adds load.
- Record the time of the warm-up in the incident or change ticket.

## Related documents

The rate table reload procedure and the pricing alert descriptions are kept with the Pricing team's other runbooks. Read them if the warm-up was triggered by a reload, because a bad table should be fixed before it is cached.
