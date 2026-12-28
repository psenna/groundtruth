# Data retention policy

**Owner:** Security and Platform
**Applies to:** All Harbor services and their datastores

## Purpose

This policy sets how long Harbor keeps each type of data and what happens at the end of that period. It balances customer needs, legal obligations and the principle that data we do not need should not be kept. Teams must not keep data longer than stated here, and must not delete it sooner without agreement from the data owner.

## Retention periods

| Data type | Retention |
|---|---|
| Raw tracking data | 180 days |
| Invoices | 10 years |
| Booking records | 7 years |
| Backups | 35 days |

Each period is described below.

### Tracking data

Raw tracking data is kept for 180 days. It lives in TimescaleDB and is deleted automatically by retention policies on the database. Summaries such as delivery times and carrier scorecards may be kept longer because they do not allow individual positions to be reconstructed.

### Invoices

Invoices are kept for 10 years. This follows financial record-keeping obligations. Invoices are stored by the Billing team and are not edited after issue; corrections are made through credit notes.

### Booking records

Booking records are kept for 7 years. After the booking reaches `DELIVERED` or `CANCELLED`, the record is retained for the period and then removed or anonymised. Personal details that are not needed for the record may be removed earlier on a valid customer request, as long as the financial record stays intact.

### Backups

Backups are retained for 35 days. A nightly full backup runs at 02:00 UTC. Because backups contain the same data as the live systems, a deletion made on request is complete only once the data has aged out of every backup.

## Deletion requests

Customers may ask for their personal data to be deleted. Requests go to support, which opens a ticket for the owning teams. The teams delete what the retention rules permit and tell the customer what must be kept and why.

## Responsibilities

- Service leads make sure their service enforces the periods above.
- The security team reviews compliance each quarter.
- Platform maintains the automated deletion jobs and reports failures.

## Exceptions

An exception, for example a legal hold, needs written approval from the security team and must state the data covered and an end date. Exceptions are reviewed quarterly.

## Secrets and logs

Secrets are never part of retained data because they are stored in Vaultline and not in repositories or records. Operational logs follow the retention set by the observability team and must not contain personal data beyond what is needed to diagnose problems.

## Review and audit

Retention settings are reviewed once a year by the security team together with service leads. A review checks that each datastore has automated deletion configured, that the deletion jobs ran, and that the numbers in this policy still match legal requirements. Findings are recorded and assigned like any other security finding.

## Examples

- A booking delivered in March of one year is removed or anonymised after 7 years, while its invoice remains for 10 years.
- A position reading received today is deleted from tracking storage after 180 days, but the delivery time of the shipment remains in the booking record.
- A backup taken last night is deleted after 35 days.
