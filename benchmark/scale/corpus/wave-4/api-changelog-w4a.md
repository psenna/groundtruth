# API changelog, first half

This page lists changes to the public Harbor REST API for the first half of the year. Internal gRPC changes are tracked elsewhere. Partners should read it together with the partner onboarding guide.

## Version 2.10

Version 2.10 added the carrier scorecard endpoint. It returns, for a given carrier, on-time performance, average delay and the share of shipments with complete tracking data over a chosen period. It is read-only and available to partners that have been granted carrier access.

Request example:

```
GET /v2/carriers/{carrier_id}/scorecard?period=90d
```

Response fields:

| Field | Meaning |
|---|---|
| carrier_id | Identifier of the carrier |
| period | The period the figures cover |
| on_time_rate | Share of shipments delivered on time |
| average_delay_hours | Mean delay of late shipments |
| tracking_coverage | Share of shipments with complete tracking |

## Removal of deprecated paths

The deprecated /v0/ paths were removed on 1 September. Requests to them now return 410 Gone, with a body that points to the matching /v2/ path. Partners that still used them were contacted in advance by the Integrations team.

Migration notes:

- /v0/bookings maps to /v2/bookings, and the booking states are unchanged.
- /v0/quotes maps to /v2/quotes and now requires a cargo size in TEU.
- Responses in /v2/ use ISO 8601 timestamps everywhere.

## Rate limits

Partner rate limit is 300 requests per minute per partner. Requests above the limit receive 429 with a `Retry-After` header. Partners that need more should contact their Integrations account owner rather than retrying aggressively.

## Smaller changes

- Error responses now include a stable `code` field next to the message.
- The booking list endpoint accepts a `state` filter using the existing booking states.
- Pagination uses cursors on every list endpoint.
- Documentation examples now use TEU for all cargo sizes.

## Compatibility

Changes in this period were additive except for the removal of /v0/. Existing /v2/ clients need no change. Subscribe to the partner mailing list to receive notices before future removals.

## Deprecation policy

Public endpoints are deprecated with at least one release cycle of notice. Deprecated endpoints return a `Deprecation` header and are listed in the partner portal. Removal dates are announced on the partner mailing list and repeated in this changelog.

## Support

Questions about any change can be sent to the Integrations team through the partner support channel. Include the request id from the response headers to help diagnose problems quickly.
