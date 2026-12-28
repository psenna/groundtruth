# Product roadmap, fourth quarter

Owner: Product group. Audience: all of engineering, support and partner management. This page describes what Harbor will deliver for customers and partners in the fourth quarter and why we chose it. It is a planning document, so individual dates may move by a sprint if a dependency slips; the themes should not.

## Themes

Q4 themes are multi-leg shipments and invoice disputes.

Both themes come from the same source: the requests that account managers and support have logged most often during the year. Customers who move cargo across more than one carrier currently have to create several separate bookings and stitch the tracking together themselves. Customers who disagree with an invoice currently raise the issue by email, and the answer depends on who happens to read it.

## Multi-leg shipments

A multi-leg shipment is a single customer order that travels on two or more carriers or modes, for example a sea leg followed by a rail or truck leg. Today each leg is its own booking, and the customer sees them as unrelated rows.

Multi-leg shipments are planned for November.

What customers will get:

- One order that groups its legs and shows them in sequence on the booking page.
- A single combined tracking timeline, so the customer sees one shipment moving rather than several bookings.
- Cargo quantities shown in TEU on every leg; a 40-foot container is 2 TEU, and the order total is the sum of what is booked on the first leg.
- The existing booking states (`DRAFT`, `CONFIRMED`, `IN_TRANSIT`, `DELIVERED`, `CANCELLED`) apply to each leg, and the order shows a summary derived from its legs.

What we are deliberately leaving out of the first release:

- Automatic re-routing when one leg is delayed. Customers will be notified, but they choose what to do.
- Mixed-currency orders. All legs of an order use one currency.
- Partner-created multi-leg orders through the API; partners can read multi-leg orders first and create them in a later release.

### Dependencies

The Bookings team leads the work and needs support from Tracking for the combined timeline and from Pricing for the per-leg rate quote. Notifications must be able to send one message per order instead of one per leg, otherwise customers with four legs would receive four near-identical emails.

## Invoice disputes

Invoice disputes give customers a structured way to challenge a line on an invoice from inside the product.

Planned capabilities:

1. A "dispute this line" action on each invoice line, with a reason picked from a short list and a free-text note.
2. A status for each dispute that the customer can see: received, under review, resolved or rejected.
3. A queue for the finance operations staff who decide disputes, with the original booking and tracking history attached so they do not have to search for it.
4. A notification to the customer when the status changes.

Billing owns the dispute workflow. Support will be trained before launch so that the first weeks are not handled by guesswork.

## Sequencing

| Month | Focus |
|---|---|
| October | Design review for both themes, data model changes, dispute queue prototype |
| November | Multi-leg shipments released to a pilot group of customers, then to everyone |
| December | Invoice disputes released, hardening, retrospective |

The order matters. Multi-leg shipments are released first because they change the booking model that other work builds on, and we want a month of production experience before layering new invoice behaviour over it.

## How we will know it worked

We will look at a small number of measures rather than a long dashboard:

- The share of multi-leg customers who place one order instead of several bookings.
- The number of invoice questions arriving by email versus through the dispute action.
- Support ticket volume tagged as "invoice" or "tracking confusion".

## Risks

- The combined tracking timeline depends on carrier events arriving in a sensible order; some carriers send late corrections that can reorder a timeline.
- Dispute decisions have financial impact, so the workflow needs an audit trail from the first release.
- Pilot customers may ask for features from the "left out" list; we will record those requests and review them at the end of the quarter.

## Feedback

Questions about priorities go to the Product group. Teams that believe a dependency has been missed should raise it before the October design review, not during implementation.
