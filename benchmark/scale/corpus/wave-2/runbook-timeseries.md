# Runbook: disk pressure on the time-series database

The tracking service stores shipment events in TimescaleDB. Event data grows continuously, so disk usage is something the Tracking team watches closely. This runbook covers the alert, safe ways to recover space, and what to avoid.

## Alert

Alert fires at 80% disk usage. It pages the Tracking on-call through Pagerline. At this level the database is still healthy, but ingest could stall if the disk reaches full, so act the same day rather than waiting.

## Understanding the growth

TimescaleDB stores data in chunks, one per time interval. Older chunks are compressed to save space. Compression runs nightly at 01:00 UTC. If compression failed overnight, uncompressed chunks pile up and disk usage rises faster than expected, so the first check is the compression job history.

Other contributors to unexpected growth:

- A carrier replaying a large historical file, which writes many old events at once.
- Write-ahead logs not being archived because of a backup problem.
- A retention job that is not running.

## Recovery steps

1. Open the database dashboard and note the current usage, its trend over the last week, and the largest tables.
2. Check the compression job. If it failed, fix the cause and run it manually; compressed chunks often free a large share of space.
3. Check the retention job and confirm it ran and removed chunks past the retention period.
4. If space is still short, ask the Tracking lead whether the retention window can be enforced earlier or whether storage should be expanded. Storage expansion is requested through the platform team.
5. Remove old chunks only through the supported command.

## Never delete chunks manually

Never delete chunks manually; use `harborctl tracking drop-chunks`. Manual deletion bypasses catalog bookkeeping and can leave the hypertable inconsistent or break queries. The supported command checks the retention policy, drops whole chunks cleanly, and writes an audit record.

## After the incident

Record the usage before and after, the action taken and the time to recover. If disk usage regularly crosses the alert line, raise a capacity task with the platform team rather than relying on cleanup.
