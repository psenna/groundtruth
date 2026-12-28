# The billing service

The billing service turns confirmed bookings into invoices and collects payment for them. Because it handles money, it is run more conservatively than any other Harbor service: it has the strictest availability objective, an extra review requirement on every change, and a hard rule about who may touch its data.

## Ownership and technology

- The billing service is owned by the Billing team, led by Marcus Osei.
- It is written in Java and stores data in PostgreSQL 15.
- It listens on port 8084.
- The code lives in the `harbor-billing` repository.

## Service level objectives

| Objective | Target |
|---|---|
| Availability | 99.99% |
| p95 latency | 500 ms |

- Availability SLO is 99.99%; p95 latency target is 500 ms.

The latency target is more relaxed than for customer-facing lookups because most billing work is asynchronous. The availability target is demanding because a billing outage can block customers from paying and can delay revenue recognition. Lighthouse carries a "Billing overview" board, and alerts page the Billing on-call engineer through Pagerline.

## Responsibilities

1. Opening an invoice line when a booking is confirmed. The service consumes the `harbor.booking.confirmed` event from Harbor Bus to do this.
2. Generating invoices on the billing calendar.
3. Taking payment and retrying failed payments.
4. Issuing credit notes, including service credits.
5. Exposing invoice history to the web application and to finance staff.

It does not decide prices. Amounts come from the quote stored on the booking, which the pricing service produced. A quote is a base rate plus surcharges, and billing copies the figures rather than recomputing them, so an invoice always matches what the customer was shown.

## Invoicing schedule

- Invoices are generated on the 1st of each month at 04:00 UTC.

The run covers all confirmed bookings of the previous month for each customer organisation. It is deliberately scheduled after the nightly backup window (02:00 UTC), so a full backup always exists before the large monthly write burst. The run is idempotent per organisation and period: if it is restarted halfway, organisations already invoiced are skipped.

The invoice documents include one line per booking, the quantity in TEU, the base rate, the fuel surcharge of 8.5% of the base rate, and any seasonal surcharge.

## Payment collection

When an invoice is issued, the service attempts to collect payment using the method the customer has on file.

- Payment retries happen 3 times, 24 hours apart.

If the third retry also fails, the invoice moves to a manual collection queue worked by the finance operations team, and the notifications service informs the customer. The service never retries more aggressively than this, because repeated rapid attempts can trigger fraud controls at payment providers and annoy customers.

Each attempt is recorded with its outcome and the provider's reason code, which lets finance see whether failures are card-related or caused by a provider outage.

## Data ownership

- The billing database is never written to by another service.

This is a platform rule, not a convention. Other services that need billing information call the billing API or consume its events. The reasons are practical: billing data is subject to audit, and the only way to reason about its correctness is to know that exactly one codebase can change it. Read-only reporting extracts are taken from a replica and are reviewed by the Billing team before anyone relies on them.

Nightly full backups run at 02:00 UTC and are retained for 35 days. Restore drills are carried out by the Billing team on a regular schedule.

## Service credits

- Customer-facing SLA credit is 10% of the monthly fee per missed 99.9% month.

When the platform misses its customer-facing 99.9% availability commitment in a month, the customer is owed a credit of 10% of that month's fee. The finance team identifies qualifying months from availability reports and asks the billing service to create the credit note, which is then applied to the next invoice. Credits are created through an internal API that requires an authorised finance user, and each one records the reason and the month it relates to.

## Dependencies

| Dependency | Use |
|---|---|
| booking | Source of confirmed bookings, via Harbor Bus |
| identity | Authenticates finance users and API callers |
| notifications | Sends invoices, receipts and failure notices |
| PostgreSQL 15 | System of record |
| payment providers | External card and bank payment processing |

## Deployment

The service is built and tested in Assembly. It runs in both regions, `eu-north` (primary) and `eu-west` (standby). Deploys go out on the release train, every second Thursday. Because of the 99.99% objective, the Billing team avoids deploying in the days before the monthly invoicing run unless a change is required for it.

Provider credentials and database passwords are read from Vaultline. Nothing secret is stored in the repository.

### Change control

Pull requests to billing and identity need two approvals; all others need one. For billing this means one reviewer from the Billing team plus a second reviewer who may come from any team. Database migrations additionally need a written rollback plan in the pull request description, and migrations that rewrite large tables are run outside invoicing days.

## Operating the service

### Alerts worth knowing

- Invoice run not started by 04:15 UTC on the 1st.
- Payment failure rate above its normal band.
- Event consumer lag on the booking confirmation stream.
- Database replication lag to the standby region.

### Incident handling

Incidents use the standard levels: SEV1 for a customer-facing outage, SEV2 for degradation and SEV3 for minor problems. Any billing incident that touches money, even a SEV3, is reported to the finance lead the same day. Postmortems are due within 5 working days of a SEV1 or SEV2.

### Reconciliation

Each morning a reconciliation job compares payments reported by the providers with payments recorded in billing. Differences are listed on a board in Lighthouse and worked by finance operations. The Billing team investigates any difference that cannot be explained by timing.

## Working with the team

Marcus Osei leads the Billing team. Questions about invoice content or credits go first to finance operations; questions about the service itself go to the Billing team channel. For urgent problems, page the on-call engineer through Pagerline and acknowledge within 5 minutes of a page being raised.

Access to production needs a ticket and expires after 8 hours. For billing the ticket must name the specific invoices or organisations being investigated.

## Month-end calendar

The Billing team keeps a simple calendar around the invoicing run so that nobody is surprised by it.

| When | What happens |
|---|---|
| Last working day of the month | Freeze on non-essential billing changes; the team confirms the invoicing job configuration. |
| 02:00 UTC on the 1st | Nightly full backup completes before the run. |
| 04:00 UTC on the 1st | Invoice generation starts. |
| Morning of the 1st | The on-call engineer checks that every organisation has been invoiced and that invoice emails are queued in notifications. |
| Following days | Payment attempts begin and the retry schedule runs its course. |

If the run fails part-way, the on-call engineer restarts it rather than editing data. Because the run skips organisations that are already invoiced for the period, restarting is safe and is the documented first response.

## Invoice documents

Each invoice shows the customer organisation, the billing period, one line per booking and a total. A line gives the booking reference, the quantity in TEU, the base rate, the fuel surcharge and any seasonal surcharge. Amounts are shown in euros. Invoices are stored as documents in the billing database alongside their structured data, so an invoice a customer downloaded last year can be reproduced exactly as it was issued, even if rate tables have changed since.

Corrections are never made by editing an issued invoice. Instead the service issues a credit note that references the original invoice, and, where needed, a replacement invoice. This keeps the audit trail intact and lets finance explain every figure.

## Testing and quality practices

- Every change must include unit tests, and changes to money calculations also need property-style tests covering rounding.
- Amounts are held as integer cents internally. Floating point is never used for money.
- A staging environment replays an anonymised month of bookings so that a full invoicing run can be rehearsed before large changes.
- Contract tests protect the events and APIs that other teams rely on.

## Frequently asked questions

**Can another team add a column to a billing table?** No. Ask the Billing team; they will make the change and add a migration.

**Why is an invoice line missing?** Usually the booking was not yet confirmed when the run started. It will appear on the next invoice.

**How do I request a service credit?** Contact finance operations, who check the month's availability and ask billing to issue the credit note.
