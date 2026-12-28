# API changelog, second half

This page lists changes to the public Harbor REST API for the second half of the year. For earlier changes, see the first-half changelog.

## Version 2.11

Version 2.11 added multi-leg shipment support in tracking. A shipment can now consist of several legs, for example a sea leg followed by a rail leg, and the tracking endpoints return each leg with its own status, carrier and position history. Single-leg shipments behave as before and appear as a shipment with one leg.

New and changed resources:

| Resource | Change |
|---|---|
| GET /v2/shipments/{id}/legs | Lists the legs of a shipment in order |
| GET /v2/shipments/{id} | Now includes a `legs` array |
| POST /v2/shipments/{id}/legs | Adds a leg to a shipment that is not yet delivered |

Each leg carries an `order` number starting at 1. Legs must form a continuous chain, so the destination of one leg is the origin of the next.

## New error code

Error code LEG_ORDER_INVALID was added. It is returned when a request would give two legs the same order, leave a gap in the numbering, or break the chain between consecutive legs. The response is a 422 and names the leg that caused the problem.

Example:

```
{ "code": "LEG_ORDER_INVALID", "message": "Leg 3 does not start where leg 2 ends" }
```

## Compatibility notes

- Existing clients that ignore unknown fields need no change.
- Clients that read only the top-level position of a shipment continue to receive the position of the active leg.
- Webhook payloads for tracking events include the leg order, and the field is absent for single-leg shipments.
