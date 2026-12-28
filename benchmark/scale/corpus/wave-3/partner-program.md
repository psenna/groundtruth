# Partner program

The Harbor partner program covers companies that connect their own systems to Harbor through the partner API: freight forwarders, carriers, software vendors and large shippers who book programmatically. This page explains how partners are classified, what they receive and how they get started.

## Tiers

Partners are Bronze, Silver or Gold by monthly volume.

The tier is reviewed at the start of each month using the previous month's booking count made through the partner API. A partner moves up when it reaches a threshold and moves down only after two consecutive months below the threshold, so one quiet month does not cost anyone their tier.

Gold starts at 2000 bookings per month.

Silver is for partners with a steady volume below that, and Bronze covers new or low-volume partners. The tier affects the support channel, the frequency of check-in meetings and priority for new API features; it does not change the price of a booking.

| Tier | Support channel | Check-ins |
|---|---|---|
| Bronze | Shared partner queue | On request |
| Silver | Shared partner queue with priority | Quarterly |
| Gold | Named contact in Integrations | Monthly |

## Sandbox

Partners get a sandbox environment.

The sandbox behaves like production but uses fake carriers, fake rates and test data, so a partner can create and cancel bookings without any real shipment or invoice. It is available from the day the agreement is signed, before the partner has production credentials. Booking creation in the sandbox honours the same idempotency rules as production, with keys valid for 24 hours, so partners can test their retry logic.

## Onboarding steps

1. Sign the partner agreement with Sales.
2. Receive sandbox access and API documentation from the Integrations team.
3. Build and test the integration, using the sandbox.
4. Complete a short readiness review with an Integrations engineer, covering error handling, retries and how the partner reacts to rate limiting.
5. Receive production credentials, delivered through the company secret store process rather than by email.

## Rate limits

Partners call Harbor through the partner gateway, which applies a rate limit per partner. The limit is 300 requests per minute for each partner. Partners that expect bursts, for example during a nightly sync, should spread requests out and handle the rate-limited response by waiting before retrying.

## What we expect from partners

- Keep credentials private and rotate them if staff with access leave.
- Use idempotency keys when creating bookings.
- Tell Integrations before launching a large new feature that will increase traffic.
- Report suspected problems with the API to the partner queue with request times and identifiers.

## Contact

Questions about the program go to the Integrations team, which owns the partner gateway and the partner documentation.

## Moving between tiers: an example

Suppose a forwarder starts in Bronze with a few hundred bookings a month. After a good quarter it passes the Gold threshold in March. In April it is reviewed, moved to Gold and given a named contact. If its volume then falls below the threshold in May and June, it returns to Silver in July, and the named contact hands over to the shared queue with a short note so nothing in progress is lost.

## Documentation and changes

The partner API documentation is versioned. Integrations announces changes to the API to all partners ahead of time, and breaking changes are only made with a notice period and a clear migration guide. Partners should subscribe to the announcement list so that they hear about new fields, deprecations and maintenance windows.
