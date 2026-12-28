# Search refresh interval change

## Summary

The Discovery team shortened how often the search service makes newly indexed documents visible to queries. The search service is written in Python, stores its data in OpenSearch and is led by Mei Tanaka.

The search index is refreshed every 1 minute.

## Motivation

Support staff and customers noticed that a booking confirmed a moment ago could take several minutes to show up in search. Screens that read straight from the booking service were accurate, but anyone using the search box saw older data. With the shorter interval, a newly confirmed booking is normally visible within about a minute.

## Trade-off

A refresh makes the latest writes searchable, but it also creates new index segments that must be merged later. Refreshing more often therefore costs more.

Query cost rose by 12%.

The Discovery team measured the increase on the Lighthouse "Search overview" board over one week and found latency still inside the service targets. The team accepted the extra cost as worth the fresher results.

## Rollout

The setting was changed through the normal release train and applied to both regions. No reindexing was needed, since the refresh interval is a live index setting.

## What to tell users

- A shipment that does not appear yet is usually waiting for the next refresh, which is now short.
- A shipment that never appears may belong to an organisation the user cannot see.

## Monitoring

Watch the indexing lag and query latency panels after any change to the interval. If latency approaches the service target, raise it with the Discovery team before adjusting anything yourself.
