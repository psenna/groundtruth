# Tracking retention extension

## Summary

This record describes a change to how long the tracking service keeps raw position and status data. The tracking service is owned by the Tracking team under Priya Nair and stores its time-series data in TimescaleDB.

Raw tracking data is now retained for 180 days.

Aggregated shipment summaries, which are small, are unaffected by this change and keep their existing lifetime.

## Background

Tracking events arrive from carriers, terminals and vessel feeds through Harbor Bus. The service stores each event as a row in a TimescaleDB hypertable. A retention policy drops chunks that are older than the configured limit. The previous limit was enough for normal customer questions such as where a container is now or when it passed a port.

Disputes are different. When a consignee and a carrier disagree about a delay or a damaged container, the evidence is often the exact sequence of events from several weeks earlier. With the shorter window, the raw events were already gone by the time a dispute reached the Meridian operations desk.

## Request

The change was requested by Freight Forwarders for dispute handling.

Freight Forwarders is a customer group that books large volumes and regularly needs to prove timelines to their own clients. Their account team raised the gap through the Integrations team, which brought it to the Tracking team. Operations confirmed that a longer window would let them answer most disputes without asking carriers for their own records.

## What changed

- The retention policy on the raw events hypertable was raised to the new limit.
- Compression of older chunks starts earlier so that the extra data stays cheap to hold.
- The Lighthouse tracking board gained a panel showing storage growth per week.

No API behaviour changes. Existing clients see the same responses; only the history that can be queried goes further back.

## Cost

Storage cost rises by about 11,000 euros per year.

The Tracking team judged this acceptable given the value for dispute handling. Compression is expected to hold the figure steady, and the team will review the real number after a full cycle of the new window has passed.

## Rollout

1. The policy change was applied in `eu-west` (standby) first, to check that storage behaved as expected.
2. It was then applied in `eu-north` (primary) during a normal deploy.
3. Because the old limit had already removed older chunks, data does not appear retroactively. The longer history builds up day by day until the new window is full.

## Operational notes

- Disk alerts for the tracking database were reviewed so that the higher baseline does not page anyone needlessly.
- Backups are unchanged: the nightly full backup runs at 02:00 UTC and is retained 35 days.
- Questions about the policy go to the Tracking team.

## Open items

- The Tracking team will publish a short note for support describing how far back raw events can now be queried, so agents do not promise more history than exists during the build-up period.
- Operations will log how many disputes are resolved using the longer history, which feeds the next review of the policy.
- If growth is higher than forecast, the team may adjust compression settings before considering any further change to the window.
