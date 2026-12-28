# Release notes 2.7

Monthly release notes for Harbor version 2.7, shipped in May. The main theme is speed on the booking path, along with a handful of operational improvements that came out of the spring review of customer-facing latency.

## Highlights

- Version 2.7 tightened the booking p95 latency target to 250 ms.
- The booking p95 latency target was 300 ms before this release.

## Booking latency

The Bookings team spent most of the spring profiling the booking service. Two changes did most of the work: the availability check now reads from a prepared view instead of assembling data on each request, and carrier lookups are batched into a single gRPC call. Measured over several weeks, the service sat comfortably under the old target, so the target itself was tightened. Dashboards in Lighthouse and the alert thresholds in Pagerline were updated to match the new figure as part of the release.

What this means in practice:

- Latency alerts for booking now fire earlier than they did before the release.
- Teams that call booking from their own services should budget for the tighter target when setting their own timeouts, but should not rely on it as a hard limit.
- The availability SLO for booking is unchanged.

## Other changes

### Operations

The deployment checklist gained a step to confirm that dashboards reflect the current targets. A short script compares the targets documented in the service catalogue with those configured in alerts and reports any mismatch before a release is approved.

### Web app

The shipment list loads its first page faster because the first request no longer waits for the filter sidebar counts. Counts arrive a moment later and update in place.

### Documentation

The service catalogue entry for booking was updated with the new target, and the on-call guide now explains how to read the latency panel.

## Upgrade notes

| Area | Change | Action required |
|---|---|---|
| Booking service | Prepared availability view | None |
| Alerts | New latency threshold | Review any local overrides |
| Catalogue | Updated target | None |

## Rollout

The release went out through the normal release train with no downtime. Rollback was prepared but not needed. The first week of data after rollout showed no increase in error rates, and the threshold has not paged outside of one brief noisy period during a carrier maintenance window.

## Known issues

- Bulk booking imports are slower than single bookings and are measured separately; they are not covered by the new target.
- Some older dashboards bookmarked by support still show the previous threshold line until they are refreshed from the saved template.

## Guidance for service owners

Owners of services that depend on booking should look at where booking sits in their own latency budget. A few practical suggestions from the Bookings team:

- Set client timeouts with some margin above the target, since the target describes the slowest five percent of calls, not the worst case.
- Use the batched carrier lookup instead of calling per carrier.
- Do not retry booking reads aggressively; a retry storm erodes the gains made in this release.

## Acknowledgements

Thanks to the Bookings team for the profiling work, to the Platform team for the load-test environment, and to support for supplying the examples of slow screens that guided the effort.
