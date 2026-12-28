# Product and engineering sync, 23 July

Attendees: Product group, Hassan Qureshi, Ana Ribeiro, Tomas Weber, and Support representatives.

## Agenda

1. Partner usage and limits
2. Booking volume
3. Roadmap questions

## Partner limits

Hassan reported that several partners with legitimate nightly synchronisation jobs had been hitting the rate limit of the partner gateway, and that Integrations had received repeated requests to raise it. He had looked at the traffic and found that the gateway and its database could take the extra load without changes. Tomas confirmed that the pricing service, which receives quote requests from partners, had headroom too.

Decision: raise the partner limit to 300 requests per minute.

Hassan will update the partner documentation and tell the partners who asked. Support will mention the new limit in its reply to open tickets.

## Booking volume

Ana presented the latest figures from the booking service.

Booking volume grew 9% month over month.

She said most of the growth came from existing customers rather than new accounts, and that the partner API accounted for a larger share than in the previous month. The booking service was comfortable with the extra traffic, with latency within target.

## Roadmap questions

Product asked engineering to confirm the effort estimate for multi-leg shipments before the next planning round. Ana will provide a first estimate with the Tracking and Pricing leads. No commitment was made in this meeting.

## Action items

- Hassan Qureshi to update partner documentation and notify requesting partners.
- Ana Ribeiro to produce the estimate for multi-leg shipments.
- Support to add the new limit to the partner FAQ.
