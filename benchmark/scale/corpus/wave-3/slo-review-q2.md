# Quarterly SLO review

Review of the availability and latency objectives for the eight Harbor services, held by the engineering leads with the Platform team and the Product group. This page records what was reviewed, what was decided and what follows. It is meant to be read by anyone who owns a service, writes an alert or answers a customer question about reliability.

## Purpose and method

Every quarter the service leads review how each service performed against its objectives, look at the incidents that affected those objectives, and decide whether any target should change. The review has three inputs.

1. Availability for each service over the quarter, taken from the dashboards in Lighthouse.
2. The p95 latency of each service against its target, over the same period.
3. The list of SEV1 and SEV2 incidents with their postmortems. Postmortems are due within 5 working days of a SEV1 or SEV2, so all postmortems for the quarter were complete before the review.

The review also looks at how often each alert paged Pagerline and whether the page was actionable. A target that is never close to being missed is a candidate for tightening, and a target that is regularly missed is a candidate for investment, not for relaxing.

## Current objectives

The table below lists the objectives in force after this review. Availability is measured per month for customer-facing traffic. Latency is the 95th percentile of server-side request time.

| Service | Team | Availability SLO | p95 latency target |
|---|---|---|---|
| booking | Bookings | 99.9% | 250 ms |
| pricing | Pricing | 99.95% | 120 ms |
| tracking | Tracking | 99.9% | 200 ms |
| billing | Billing | 99.99% | 500 ms |
| notifications | Messaging | 99.5% | 800 ms |
| identity | Identity | 99.99% | 150 ms |
| search | Discovery | 99.5% | 400 ms |
| partner-gateway | Integrations | 99.9% | 600 ms |

## Decision: booking latency

The booking p95 latency target is now 250 ms.

The Bookings team, led by Ana Ribeiro, brought the proposal. Over the quarter the service had run well below the old target, and the team had no difficulty staying below the new one. The reasoning was as follows.

- Booking is the first interaction in most customer journeys. A page that waits on a slow quote or confirmation feels broken, and customers often retry, which creates duplicate drafts.
- The work already done on the database queries for the booking list and the confirmation path had removed the slowest requests. Keeping a loose target would let those gains erode unnoticed.
- The change is small enough that no new infrastructure is needed. If a regression appears, the alert fires early enough for the team to react before customers notice.

The Product group agreed because the tighter target supports the multi-leg shipment work planned for the fourth quarter, which will add calls from booking to tracking and pricing and needs headroom.

The alert thresholds in Lighthouse for booking latency are to be updated to match. Until the new alert is in place, the old threshold remains as a backstop, so no gap in coverage is created.

## Other targets

The other service targets are unchanged.

The leads looked at each one in turn. For pricing, identity and billing the targets are already strict and the quarter's results gave no reason to change them. For notifications and search, which have lower availability objectives, the leads considered whether a higher objective would be useful and decided that the cost of reaching it was not justified by customer impact at present. For tracking and partner-gateway, results were within target and no change was proposed.

## Results for the quarter

Not every service is discussed here. The review concentrated on those where the result was a point of discussion.

Billing met 99.99% availability in the quarter; search met 99.5%.

Billing's result is notable because its objective is among the strictest of the platform. The team credited the extra approval step for changes (pull requests to billing need two approvals), the nightly full backup at 02:00 UTC retained for 35 days which made it safe to practise restores, and a quiet quarter for dependencies. Search met its objective in each month of the quarter, and the Discovery team reported no pages outside working hours that were caused by the service itself.

Pricing missed 99.95% once, because of INC-101.

Pricing's objective is strict, and a single missed month is enough to appear in the review. The postmortem for INC-101 was completed within the required window. The review agreed with its conclusion that the failure was handled promptly once paged, and that the time to detect it was the main factor in the miss. Actions from the postmortem are tracked by the Pricing team, led by Tomas Weber. The review did not propose changing the pricing objective; instead, it asked for the detection improvements in the postmortem to be completed.

## Customer commitments

The review also checked the customer-facing commitments against engineering results. The customer commitment is 99.9% availability per month, with a credit of 10% of the monthly fee for each missed month. The internal objectives for the main customer-facing services sit at or above this level, so the commitment was met as a platform in each month of the quarter. Support was informed that no credits are due from this quarter's availability.

## Discussion points

### Is p95 the right measure?

Two leads raised the idea of tracking p99 in addition to p95, since a small share of very slow requests can hurt customers with large bookings. The review agreed that p99 should be displayed on dashboards but did not make it an objective. The reason is that p99 values are more volatile and a formal target would produce alerts that are hard to act on. The idea will be revisited when more data is available.

### Dependence between services

Several targets depend on other services. Booking calls pricing for quotes, so booking latency includes the time spent waiting for a quote. The review reminded service leads that the latency target of a service is for its own handling, and that a slow dependency should be solved in the dependency's team. The practical consequence is that the booking team will measure its own latency separately from the time spent in calls to other services, so the tighter target is not eroded by a slow neighbour.

### Alert quality

The Platform team reported that a handful of alerts accounted for most pages during the quarter. Some alerts fired for conditions that corrected themselves before the 5 minute acknowledgement window ended. The leads asked each team to review the alerts that paged most often and either fix the underlying cause or change the alert so that it fires on customer impact rather than on a symptom.

## Action items

| Action | Owner | Note |
|---|---|---|
| Update booking latency alert to the new target | Bookings team | Keep the old threshold until the new one is verified |
| Complete detection improvements from INC-101 postmortem | Pricing team | Report progress at the next review |
| Add p99 latency panels to service dashboards | Platform team | Display only, not an objective |
| Review the most frequent pages of the quarter | Every service lead | Fix cause or refine alert |
| Tell Support that no credits are due for the quarter | Product group | Include the quarter's availability figure |

## Next review

The next review will look at the same inputs, with attention to whether the new booking target has been comfortable to meet and whether the detection actions from the pricing incident have been completed. Teams that want to propose a change to an objective should bring the proposal with data from at least one full quarter, and should say what they will do if the change makes alerts noisier. Changes to the objectives are announced in the engineering channel and recorded on this page.

## Notes on how objectives are used

Objectives are not promises to customers; they are the engineering targets that keep the customer commitment safe. A service lead who sees a month trending toward a miss should say so early in the engineering channel, rather than waiting for the review. The error budget for a month is the difference between full availability and the objective, and teams are expected to treat a spent budget as a reason to slow risky changes until the next month starts.
