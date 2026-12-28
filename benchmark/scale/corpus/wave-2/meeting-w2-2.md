# Architecture sync, 26 March

Weekly architecture sync for service leads.

## Attendees

Tomas Weber (Pricing), Ana Ribeiro (Bookings), Mei Tanaka (Discovery) and two members of the Platform team.

## Agenda

1. Pricing cache time to live
2. Search reindex plan
3. Review of last week's actions

## Discussion

### Pricing cache TTL

Tomas presented the current behaviour: quotes are cached in Redis and many requests are served from the cache. Ana asked whether a shorter TTL would help bookings see fresher prices. Tomas explained that a shorter TTL would raise the load on PostgreSQL 15 and push latency up, and that nobody had measured the actual hit rate recently. The group preferred measuring before changing anything.

- Decision: pricing cache TTL stays at 60 seconds for now
- The hit rate target is 92%

### Search reindex

Mei said the reindex plan is on track and will be described in a later sync.

## Action items

- Action: Tomas Weber to measure cache hit rate, due 9 April
- Mei Tanaka to share the reindex plan at a later sync

## Background

Pricing quotes are used by search results, booking forms and partner calls, so a change in cache behaviour affects several teams. For that reason the group wants evidence first. Tomas will present the measured numbers at the sync after the due date, together with a view of how often cache misses coincide with traffic bursts. Mei asked that the numbers be broken down by route so Discovery can judge the effect on search pages.

## Next meeting

The next sync is the regular weekly slot. Agenda items can be added to the shared page until the day before.
