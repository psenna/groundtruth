# Runbook: search index rebuild

The search service, run by the Discovery team, answers free-text and filtered queries over shipments and bookings. It is written in Python and uses OpenSearch as its datastore. Occasionally the index must be rebuilt from scratch, for example after a mapping change, a corrupted shard, or a bug that wrote malformed documents. This runbook describes how to do that without taking search offline.

## When a rebuild is needed

- A mapping change that cannot be applied to an existing index.
- Missing or duplicated results that a targeted reindex does not fix.
- Recovery after losing more than one data node.

For a handful of wrong documents, reindex those documents only; a full rebuild is the heavy option.

## Expected duration

A full rebuild takes about 2 hours for 4 million records. Plan the work for a quiet period and tell the Tracking and Bookings on-calls, because the rebuild reads heavily from their data sources and may slow their read replicas slightly.

## The rule

Rebuild into a new index and switch the alias; never rebuild in place. The search service always queries an alias, not a physical index name. Building into the live index would leave customers with partial and inconsistent results for the entire duration of the rebuild, and there would be no way back if something went wrong.

## Procedure

1. Create a new index named with the current date and a version suffix, using the updated mapping.
2. Start the rebuild job from the search admin controls, pointing it at the new index.
3. Watch the progress panel. The job reports records indexed and an estimated finish time.
4. While it runs, new changes continue to flow into the live index and are also recorded so they can be applied to the new one at the end.
5. When the job completes, compare document counts between old and new indexes. They should match within the number of changes applied during the rebuild.
6. Run a short set of known queries against the new index and compare the top results with the live one.
7. Switch the alias to the new index in a single atomic operation.
8. Keep the old index for a day in case of rollback, then delete it.

## Refresh behaviour

The index is refreshed every 5 minutes in normal operation. During a rebuild, refresh on the new index is typically disabled to speed up loading and re-enabled before the alias switch. Remember to confirm refresh is back on; otherwise new documents will not become searchable.

## Rollback

If problems appear after the switch, point the alias back to the old index. This is why the old index is retained. Report the issue to the Discovery lead, Mei Tanaka, with the index names and the time of the switch.

## Checklist before starting

- Confirm there is enough free disk on the search cluster for a second full copy of the index; the new index needs roughly the same space as the live one.
- Confirm the cluster health is green. Do not start a rebuild while shards are recovering.
- Announce the rebuild in the Discovery channel with the expected finish time.
- Make sure no deploy of the search service is planned during the window, since a restart can interrupt the job.

## Common problems

| Symptom | What to do |
|---|---|
| Job progress stalls | Check the OpenSearch bulk queue; reduce the job's batch size from the admin controls |
| Counts differ widely from the live index | Stop before switching and inspect rejected documents in the job report |
| Cluster load spikes | Pause the job and resume it outside peak hours |
