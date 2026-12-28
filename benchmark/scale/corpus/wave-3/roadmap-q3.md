# Product roadmap, third quarter

This page summarises what Product and Engineering plan to deliver in the third quarter. It is a planning document, so dates and scope may move as we learn more. Items are ordered by theme, not by priority within a theme.

## Themes

Q3 themes are faster quotes, partner self-service and carrier scorecards.

### Faster quotes

Customers tell us that waiting for a quote is the most irritating part of booking. We want the quote screen to feel instant for the most common routes. Work planned this quarter:

- Pre-compute rates for the busiest lanes so the pricing service can answer from fast storage.
- Show an indicative price while the full quote is calculated.
- Reduce the number of calls the booking form makes before it can display a result.
- Publish quote response times on a dashboard so the whole organisation can see progress.

Success will be measured by quote response time as seen by customers, and by the share of bookings that begin from a quote.

### Partner self-service

Partners currently rely on their partner manager for routine changes such as adding credentials or updating webhook addresses. This slows everyone down. The goal is for partners to manage the routine things themselves.

Partner self-service portal is planned for September.

Features in the portal:

1. Create and revoke API credentials.
2. Register and test webhook endpoints, including seeing recent delivery attempts.
3. View usage against the partner's rate limit.
4. Download recent request logs for troubleshooting.

The Integrations team will start with a small group of friendly partners in August, collecting feedback before a wider release. Documentation and onboarding guides will be refreshed alongside the portal.

### Carrier scorecards

Customers choose carriers on price, but we hold a lot of information about reliability that is not shown to them. Carrier scorecards will summarise on-time performance, cancellation behaviour and responsiveness in a way that is fair and easy to read.

Planned steps:

- Agree the metrics with carrier representatives so that they trust the numbers.
- Build an internal view first, for account managers.
- Add a customer-facing summary later in the quarter if internal feedback is positive.

## Dependencies and risks

| Item | Dependency | Risk |
|---|---|---|
| Faster quotes | Capacity in fast storage | Costs may grow with lane coverage |
| Partner portal | Identity changes for partner users | Security review may take longer than planned |
| Carrier scorecards | Agreement from carriers | Metrics may be contested |

## Not in scope this quarter

- New regions or new modes of transport.
- Changes to pricing rules beyond what faster quotes require.
- Redesign of the customer dashboard.

## How we will track progress

Each theme has a lead from the relevant team, and progress is reviewed at the monthly product review. Slipping items are flagged early so that stakeholders can adjust. Feedback on this roadmap is welcome in the product channel.
