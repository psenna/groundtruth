# ADR-013: Partner rate limit

## Status

Status accepted.

## Context

The partner gateway protects Harbor from partners who send too much traffic. Large partners monitoring many shipments asked for more headroom, and the Integrations team noticed that the existing limit was low enough to push well-behaved partners into polling workarounds. At the same time, a recent overload showed that a single misbehaving client can hurt others when limits are too loose or too coarse. The team wanted a limit that is generous for steady use but still protects the gateway.

## Decision

The rate limit is 300 requests per minute per partner.

The limit applies to the partner as a whole, regardless of how many credentials the partner holds. Bursts of up to 50 requests are allowed above the limit, so short spikes, such as a partner syncing after a restart, do not trigger throttling. Sustained traffic above the limit receives a throttling response with a hint about when to retry.

## Consequences

- Partners get more room for status polling, and the documentation encourages webhooks as the better option for large fleets.
- The gateway needs a counter per partner, which is held in memory with periodic reconciliation and is cheap at current partner counts.
- Dashboards show throttled requests per partner so the Integrations team can reach out before problems arise.
- Exceptions are not granted by default. A partner with a genuine need should talk to its partner manager first.

## Alternatives considered

1. Per-credential limits. Rejected because partners could multiply their allowance by creating credentials.
2. A much higher limit with no burst allowance. Rejected as less protective for the gateway.
