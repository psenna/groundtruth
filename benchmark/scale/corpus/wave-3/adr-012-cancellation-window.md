# ADR-012: Free cancellation window

## Status

Status accepted.

## Context

Customers may cancel a booking without charge during a window before departure. Carriers raised a recurring complaint: when a customer cancelled close to departure, the slot could rarely be resold, so the carrier absorbed an empty space. Over a few months, account managers collected examples from several carriers and the Bookings team confirmed the pattern with cancellation data, which showed a cluster of cancellations right at the edge of the old window.

The window is a commercial promise to customers, so changing it needs to balance flexibility for shippers against the cost to carriers.

## Decision

Free cancellation is allowed up to 12 hours before departure.

After that point a cancellation is treated under the carrier's own terms, and the booking moves to `CANCELLED` with any applicable charge recorded. Bookings already in `IN_TRANSIT` cannot be cancelled through the standard flow.

The change was driven by carriers losing slots to late cancellations.

## Consequences

- The booking service evaluates the window at cancellation time, and the web app shows the remaining free time on the booking page.
- Customer support scripts and help centre articles were updated so that agents quote the right figure.
- Customers who relied on the earlier, longer window may be surprised; a notice was sent ahead of the change.
- Bookings made before the change follow the rule in force when the cancellation is requested, not when the booking was created.

## Alternatives considered

1. Keep the window and charge a small late fee. Rejected as harder to explain.
2. Make the window depend on the carrier. Rejected for now because it complicates the customer experience.
