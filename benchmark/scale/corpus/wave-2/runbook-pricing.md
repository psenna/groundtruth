# Runbook: pricing cache stampede

This runbook is for the on-call engineer who has been paged because the pricing service is slow after a cache event. The pricing service is owned by the Pricing team and keeps hot rates in Redis, with PostgreSQL 15 behind it as the source of truth. A stampede happens when many cached rate entries expire or are flushed at nearly the same moment and every request falls through to the database at once.

## Recognising the problem

Symptom is p95 latency above 1 second on /v1/quotes.

You will usually see the following together in Lighthouse:

- The cache hit ratio on the pricing dashboard drops sharply, often from above 90% to below 30%.
- PostgreSQL connection usage for pricing climbs toward its pool limit.
- Quote requests from booking start to time out, which shows up as elevated errors in the booking service as well.

If latency is high but the hit ratio is healthy, this is not a stampede. Look instead at a slow query or a noisy neighbour on the database host, and use the general latency runbook.

## Background

Cached rates are written with a fixed expiry. The cache TTL is 60 seconds. Because rate entries are often loaded in bulk after a deploy or a Redis failover, they can all carry the same expiry time, and they all expire together one minute later. That synchronised expiry is the usual root cause. A Redis restart, an eviction burst caused by memory pressure, or a bulk rate import from the rate-management tool can all trigger the same pattern.

## Immediate actions

1. Acknowledge the page within the standard acknowledgement window and open an incident channel if the customer-facing impact is more than a few minutes.
2. Confirm the diagnosis on the pricing dashboard: hit ratio, database connections, and request rate.
3. Check whether a deploy or rate import happened in the last 15 minutes. If a deploy is still rolling, pause it.
4. Warm the cache with `harborctl pricing warm`; it takes about 4 minutes.
5. While the warm-up runs, watch the hit ratio climb. Latency usually recovers when the ratio passes roughly 80%.

The warm command reads the most requested lanes first, so customers see improvement before the command finishes.

## What not to do

Do not restart all pricing pods at once. A full restart empties the in-process memoisation layer as well as forcing every pod to reconnect to the database at the same moment, which turns a partial incident into a complete one. If a pod must be restarted because it is unhealthy, restart one, wait until it reports ready and its latency is normal, then continue with the next.

Also avoid flushing Redis by hand. A manual flush recreates the exact condition you are trying to fix.

## If warming does not help

- Check the Redis memory graph. If memory is near its limit, entries are being evicted as fast as they are loaded. Escalate to the platform on-call to resize the node.
- Check the database for long-running queries from the rate import job. Cancel the import if it is holding locks.
- If the database is saturated, temporarily reduce incoming load by asking the booking on-call to enable quote request shedding.

## Follow-up

After recovery, record the time of the first latency alert, the time the warm command completed, and the trigger if known. A postmortem is required only if the event reached SEV1 or SEV2. A common preventive action is to add a small random jitter to expiry times when bulk-loading rates, so entries no longer expire in lockstep.

## Escalation

The Pricing team lead, Tomas Weber, is the escalation point for anything involving rate data correctness. For infrastructure problems with Redis or PostgreSQL, page the platform on-call through Pagerline.
