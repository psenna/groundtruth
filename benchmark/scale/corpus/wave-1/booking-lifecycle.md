# Booking lifecycle

A booking in Harbor is always in exactly one state, and it moves between states only along a small set of allowed paths. This page explains the states, what triggers each move and which rules customers and support staff should know. The booking service enforces all of it.

## The states

- Booking states are DRAFT, CONFIRMED, IN_TRANSIT, DELIVERED, CANCELLED.

| State | Meaning |
|---|---|
| DRAFT | The customer is still assembling the booking. No capacity is reserved. |
| CONFIRMED | The booking is accepted, priced and capacity is reserved on a sailing. |
| IN_TRANSIT | The cargo has left on the vessel. |
| DELIVERED | The consignee has received the goods. |
| CANCELLED | The booking will not go ahead. This is a final state. |

## Transitions

1. **DRAFT to CONFIRMED.** The customer, or a partner on their behalf, confirms the booking. The service obtains a quote, reserves capacity and announces the confirmation on Harbor Bus.
2. **CONFIRMED to IN_TRANSIT.** Triggered when the carrier reports that the cargo has departed.
3. **IN_TRANSIT to DELIVERED.** Triggered when delivery to the consignee is recorded.
4. **DRAFT to CANCELLED.** Happens automatically when a draft expires, or when the customer discards it.
5. **CONFIRMED to CANCELLED.** Happens when a cancellation is accepted.

Transitions not listed here are rejected. In particular, a delivered booking never goes back, and a cancelled booking cannot be revived; the customer creates a new one instead.

## Draft expiry

- A DRAFT booking expires after 72 hours without confirmation.

Expired drafts move to CANCELLED so that abandoned bookings do not clutter customer lists. Because no capacity was reserved, nothing is released and no one is charged.

## Cancellation rules

- Only a CONFIRMED booking can be cancelled by the customer.

A draft is simply discarded, and a booking already in transit or delivered cannot be cancelled through the self-service flow.

- Free cancellation is allowed up to 24 hours before departure.

Inside that window, the customer cancels in one step and no cancellation charge applies. Closer to departure, the request goes to a support agent and the carrier's terms decide what is charged.

## Notes for support staff

- When a customer says a booking disappeared, check whether it was a draft that expired.
- The history of state changes is kept on the booking, so the date and actor of each change can be shown to the customer.
- Capacity is returned to the sailing as soon as a confirmed booking is cancelled.

## Events and downstream effects

Each important transition produces an event on Harbor Bus so that other services react without polling. Confirmation leads to an invoice line being opened, a confirmation message being sent and tracking beginning to watch the sailing. Cancellation releases capacity and notifies the customer. Delivery closes the shipment for tracking.

## Examples

A forwarder starts a booking on Tuesday and saves it as a draft. If nobody confirms it, it expires three days later. Another forwarder confirms a booking for a sailing leaving in five days; two days before departure they decide to cancel, which is still more than 24 hours ahead, so the cancellation is free and the booking becomes CANCELLED.

## Common questions

**Can a cancelled booking be reopened?** No. Create a new booking.

**Who can move a booking to IN_TRANSIT?** Only the system, based on carrier reports; support staff cannot set it by hand.
