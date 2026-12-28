# INC-101 pricing cache stampede

## Summary

This is the postmortem for INC-101, a SEV2 lasting 47 minutes. Quote requests were slow and some timed out while the pricing service recovered from a mass restart. Customers saw slow price displays in search and booking flows, but no booking was lost.

## Impact

- Pricing p95 latency rose far above its 120 ms target for the duration.
- Some quote calls from booking returned errors, so customers had to retry.
- The load also reached PostgreSQL 15, which slowed other pricing queries.

## Timeline

| time | event |
|---|---|
| T+0 | a configuration rollout restarts all pricing pods in one step |
| T+2 min | cache is empty; every request falls through to the full calculation |
| T+5 min | Pagerline pages the on-call engineer, who acknowledges within the 5 minute target |
| T+12 min | a second pod wave fails health checks under load, which adds more restarts |
| T+30 min | traffic is shed at the gateway and pods are restarted gradually |
| T+47 min | latency is back to normal and the incident is closed |

## Root cause

Root cause: all pricing pods restarted at once and emptied the 60-second cache. Every request then required a full calculation at the same moment, which overloaded the service and the database. The overload caused health checks to fail, which restarted more pods and made the recovery slower. This pattern is known as a cache stampede.

## What went well

- The page fired quickly and was acknowledged on time.
- Gradual restarts and traffic shedding were effective once applied.

## What went poorly

- The rollout restarted every pod simultaneously.
- Nothing prepared the cache after a restart.
- The health check treated slow responses as failure.

## Actions

- Action: add a cache warm-up step; owner Tomas Weber
- Change the rollout to restart pods in small batches
- Relax the health check so overload does not cause restart loops

A postmortem for a SEV2 is due within 5 working days, and this review was completed within that period.

## Detection and response notes

The first signal was a rise in gateway timeouts on quote calls, followed by the latency alert. The on-call engineer initially suspected the database and spent several minutes on its metrics before noticing that all pods showed the same recent start time. That observation led directly to the cache as the cause. Adding pod start times to the pricing dashboard would have shortened this step.

Traffic shedding at the gateway protected the database while pods came back. Once pods were restarted a few at a time, the cache refilled with the most popular routes first and latency dropped within minutes.

## Follow-up

Progress on the actions is tracked in the Pricing backlog and reviewed at the weekly engineering sync.

## Lessons

Restarting every instance of a cache-backed service at the same moment removes the cache and the capacity to rebuild it in one go. Rollouts of configuration should be treated like code rollouts: staged, observed between stages, and reversible. Warm-up steps matter most for services whose latency target depends on a cache.
