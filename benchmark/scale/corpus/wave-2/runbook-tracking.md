# Runbook: tracking ingest backlog

The tracking service receives position and status events from carrier feeds, normalises them, and writes them to TimescaleDB. Events pass through an ingest queue before they are processed by a pool of ingest workers. When workers fall behind, customers see stale shipment positions and webhook deliveries to partners are delayed. This runbook covers diagnosis and recovery of a growing backlog.

## Alert

Alert fires when the ingest queue is older than 15 minutes. The measurement is the age of the oldest unprocessed message, not the queue length, because a long queue of tiny events can drain quickly while a short queue of stuck events cannot.

The alert pages the Tracking on-call through Pagerline. Acknowledge it promptly and open the tracking ingest dashboard in Lighthouse.

## Step 1: find out why the queue is growing

Look at three graphs side by side:

| Graph | What it tells you |
|---|---|
| Inbound event rate | Whether a carrier is sending an unusual burst |
| Worker processing rate | Whether workers are slow or crashed |
| Database write latency | Whether TimescaleDB is the bottleneck |

Typical causes:

- A carrier replayed a large historical file, producing a burst far above normal volume.
- A worker version has a bug that makes it retry the same event repeatedly.
- The database is under disk or compression pressure, so writes are slow. In that case follow the time-series disk pressure runbook instead.

## Step 2: add capacity

If the inbound rate is high and workers are healthy but saturated, add workers. Scale ingest workers with `harborctl tracking scale-ingest <n>`, where n is the desired total number of workers, not the number to add. Increase in steps of about 50% and wait a few minutes between steps, because each new worker needs time to claim partitions and warm its connection pool.

Do not scale beyond what the database can absorb. If write latency rises as you add workers, stop scaling; more workers will only slow everything down.

## Step 3: handle bad events

If a single event or carrier is repeatedly failing, the worker logs will show the same event identifier over and over. Quarantine the carrier feed from the dashboard so its messages stop blocking others, then tell the Integrations team so they can contact the carrier.

## Replaying missed data

Carrier feeds are replayed from a 24-hour buffer. If workers were down or events were dropped, ask for a replay of the affected window from the feed controls. Replays are idempotent per event, so duplicates are discarded rather than shown twice. For gaps older than the buffer, the only option is to ask the carrier to resend, which is handled by the Integrations team.

## Returning to normal

Once the oldest message age is below a couple of minutes, scale workers back down gradually. Leave a note in the incident channel with the worker count before, during and after. If customers saw stale positions for more than a short while, post a status update using the status page process.

## Follow-up

If the backlog reached SEV2 or higher, a postmortem is due within the standard window. Useful questions: was the burst predictable, did autoscaling react, and did the alert fire early enough? The Tracking team lead, Priya Nair, reviews all backlog postmortems.
