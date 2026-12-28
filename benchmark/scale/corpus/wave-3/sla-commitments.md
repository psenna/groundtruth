# Customer SLA commitments

This page lists what Meridian Freight promises customers about the availability of Harbor and how quickly we respond when something breaks. It describes the customer-facing commitments. The internal engineering targets for each service are documented separately and are stricter for some services than what we promise here.

## Availability

Platform availability commitment is 99.9% per month.

Availability is measured across the customer-facing platform as a whole, from the point of view of a customer using the web app or the API. A month in which the platform meets the commitment needs no action. Planned maintenance announced in advance is excluded from the calculation.

## Service credits

Credit is 10% of the monthly fee per missed month.

The credit is applied to the next invoice. It is not paid out in cash, and it is limited to the customer's monthly platform fee, not to freight charges. Customers on the plan with no platform fee do not receive credits because there is no fee to reduce.

Credits are not automatic in every case: Support confirms the month was missed against the availability record kept by the Platform team, then Billing applies the credit. Customers should not need to prove the outage themselves.

## Support response

Support response for SEV1 is 15 minutes.

This is the time from the customer reporting a customer-facing outage to a first human response from Meridian. It is separate from the internal page acknowledgement, which is the time for an on-call engineer to acknowledge an alert. Severity levels follow the usual definitions:

| Level | Meaning |
|---|---|
| SEV1 | Customer-facing outage |
| SEV2 | Degraded service |
| SEV3 | Minor problem |

For SEV2 and SEV3 reports, Support responds in the normal queue order, with SEV2 handled ahead of SEV3. After a SEV1 or SEV2 incident, affected customers who ask can receive a summary once the postmortem is complete. Postmortems are due within 5 working days.

## What the commitments do not cover

- Problems caused by the customer's own systems or network.
- Delays by carriers or ports. Harbor reports carrier events as they arrive; it does not control them.
- Outages of third-party services that the customer connects, for example their own ERP.
- Features marked as preview or beta.

## How a customer claims a credit

1. The customer contacts Support, naming the month and describing what they saw.
2. Support checks the availability record and replies within the normal queue time.
3. If the month was missed, Support asks Billing to apply the credit.
4. The credit appears as a line on the next invoice.

## Changes to the commitments

The Product group owns this page and the commitments. Any change needs agreement from Support, Billing and the Platform team, and customers on contracts with their own terms keep those terms.

## Frequently asked questions

**Does the commitment apply to each service separately?** No. The commitment is for the platform as a customer experiences it. Engineering tracks each service against its own objective, but customers are promised the platform-level figure.

**What counts as a missed month?** A calendar month in which measured availability fell below the commitment, after excluding announced maintenance.

**Can credits be combined across months?** Each missed month earns its own credit, applied to its own invoice. Credits do not roll into a refund.
