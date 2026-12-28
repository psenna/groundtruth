# INC-108 region failover drill

## Summary

INC-108 documents the scheduled drill in which Harbor was moved from its primary region to its standby region and back. It was a planned drill, no customer impact. The exercise was run by the Platform team with observers from every service team, and its purpose was to confirm that the standby region can carry production load and that people know the procedure.

The headline result is that failover from eu-north to eu-west took 17 minutes. The target is under 15 minutes; action to speed up DNS changes, owner Platform team.

## Goals

1. Confirm that all eight services start and serve traffic correctly in the standby region.
2. Measure the end-to-end time from the decision to fail over until customers are served from the standby region.
3. Exercise the communications path, including the status page and the incident channel.
4. Find gaps in runbooks while there is no real pressure.

## Preparation

A week before the drill, the Platform team shared the plan with every service team. Teams confirmed that their on-call engineers would be available, that dashboards in Lighthouse showed the standby region, and that recent backups were in good order. Nightly full backups run at 02:00 UTC and are retained for 35 days, so the team confirmed that a recent restore point existed for each datastore.

The drill was scheduled in a low-traffic window. Customer support was told in advance and the status page carried a short notice that maintenance might occur.

## Timeline

All times are relative to the start of the failover decision, called T0.

| Time | Event |
|---|---|
| T0 | The incident commander announces the failover and starts the checklist. |
| T0 + 2 min | Writes are frozen on the primary and replication lag is confirmed to be negligible. |
| T0 + 5 min | Datastores in the standby region are promoted. |
| T0 + 8 min | Services in the standby region are confirmed healthy through readiness checks. |
| T0 + 9 min | The DNS change is submitted. |
| T0 + 17 min | Traffic is observed arriving fully in the standby region. |
| T0 + 25 min | Smoke tests pass for booking, tracking and search. |

The drill then ran for a short period in the standby region before the reverse failover returned traffic to the primary.

## Results by area

### Datastores

Promotion of the standby datastores was smooth. Replication lag stayed small throughout, and no writes were lost. The time-series data for tracking caught up within a minute of promotion.

### Services

All services passed their readiness checks in the standby region without manual intervention. One service needed a configuration value to be refreshed because a cached setting still pointed at the primary; it recovered after a restart.

### Event bus

Harbor Bus consumers reconnected on their own. A handful of consumers replayed a few messages, which the services handled correctly because their handlers are safe to repeat.

### Networking and DNS

Most of the time over target was spent waiting for DNS changes to take effect. Records carried a longer time to live than the failover plan assumed, so some resolvers kept sending traffic to the primary for several minutes after the change. The change itself was submitted promptly, but propagation delayed the point at which traffic was fully served from the standby region.

### Communications

The status page was updated on time. The incident channel was busy but orderly, and observers noted that one step in the checklist was ambiguous about who should confirm datastore promotion.

## What went well

- The checklist was followed in order and the commander kept a clear log.
- No customer impact occurred.
- Datastore promotion and service readiness were faster than in the previous drill.

## What did not go well

- DNS propagation made failover slower than the target.
- A cached configuration value still referenced the primary region.
- The checklist left one confirmation step without an owner.

## Action items

| Action | Owner |
|---|---|
| Speed up DNS changes by lowering record time to live ahead of drills and failover, and pre-staging the records | Platform team |
| Remove the cached region value or make it refresh when regions change | Platform team with the affected service team |
| Name an owner for datastore promotion confirmation in the checklist | Platform team |
| Repeat the drill after changes and compare time to target | Platform team |

## Follow-up

The Platform team will repeat the exercise once the DNS changes are in place, aiming to bring failover under the target. Results will be recorded here as an addendum. Service teams were asked to review their own runbooks for any step that assumes the primary region.

## Detailed observations

### Decision and checklist handling

The drill began with a short readiness poll. The incident commander asked each service owner to confirm that their service was ready for the exercise and that no risky change was in flight. All eight teams replied within a few minutes. The commander then read each step of the checklist aloud and waited for a confirmation before moving on. Observers liked this discipline, but pointed out that confirmations were given in the main channel, which made it hard to follow when many people answered at once. A suggestion was made to use a dedicated thread per step.

The step covering promotion of datastores named a team but not a person. Two engineers each assumed the other would confirm, which cost about a minute. This is the origin of the checklist action item.

### Replication and write freeze

Freezing writes on the primary was done through a flag that services read at request time. Most services respected the flag within seconds. Booking and billing were the most sensitive to a freeze, since they take writes from customers and partners all the time, so their teams watched error rates closely during this phase. The observed rise in client-visible errors was brief and confined to retries that succeeded afterwards. Because booking creation uses idempotency keys, retried creation requests did not produce duplicates.

### Datastore promotion

Each datastore has its own promotion procedure. The PostgreSQL instances were promoted with a scripted sequence that checks replication position, promotes, and then confirms that the new primary accepts writes. The search cluster was brought up from its latest snapshot and caught up from the source services, which is acceptable because search holds only a derived copy of shipment data. Redis-backed services warmed their caches after the move. The time-series store for tracking caught up on recent points within a minute.

### Service readiness

Services use readiness checks that are shown on a single Lighthouse panel for the standby region. This panel proved its worth: the commander could see at a glance which services were not yet ready. One service, in the Messaging group, showed as not ready for several minutes because of the cached region value described earlier. The team restarted it and it recovered.

### DNS behaviour

Failover relies on changing records so that customer traffic is directed to the standby region. The records carried a time to live that was set for everyday stability rather than for fast moves. Resolvers honour that value, so after the change was submitted, a portion of traffic kept flowing to the old region until cached answers expired. Observers measured the share of traffic arriving in the standby region at intervals, and it climbed steadily rather than flipping at once. The Platform team concluded that the change itself was quick and that the delay lay almost entirely in propagation.

Several options were discussed to address this:

1. Lower the record lifetime before any planned drill, and keep it low only for the duration of the exercise.
2. Pre-stage the standby records so that the change at failover time is a single switch rather than a creation.
3. Evaluate a traffic management layer that can steer traffic without relying on resolver caches.

The first two are quick wins and are part of the action items. The third needs more investigation and will be reported on after the repeat drill.

### Return to the primary region

After a period in the standby region, the team ran the reverse procedure. It reused the same checklist with the regions swapped. The return went more smoothly because the team had just practised the sequence, and the DNS delay was repeated but shorter, as the lowered lifetime from the first change was still in effect. No customer impact occurred.

### Smoke tests

Smoke tests exercised one representative path per service: creating a draft booking, confirming it, reading tracking events, searching for a shipment and issuing a test invoice. All paths passed. Bookings created in the drill were marked as test data and were cancelled afterwards so that no real customer was affected.

## Recovery objectives

The drill also gave the team a chance to look at the recovery objectives for a regional failure. Data loss was zero in the exercise because replication lag was negligible, but the team noted that the real figure in an unplanned event depends on the moment of failure. The Platform team will publish a table of expected data loss per datastore after the repeat drill. The time target of under 15 minutes remains the standard against which results are compared.

## Lessons for on-call engineers

If a real failover is ever needed, expect that the visible switch of traffic may lag behind the technical completion of the steps. Do not repeat DNS changes while waiting; confirm propagation using the dashboards and resolver checks in the runbook. Keep the status page updated at the cadence the incident severity requires, and hand off the incident command cleanly at the 10:00 UTC handoff time if the event spans a shift.
