# Runbook: billing reconciliation mismatch

The billing service reconciles the charges it has recorded against the shipment and booking data it receives from other Harbor services. A reconciliation job compares totals and flags any difference. This runbook explains what to do when the job reports a mismatch, who must be involved, and how to unblock invoicing safely.

## When the job runs

Reconciliation runs daily at 05:00 UTC. It reads the previous day's confirmed bookings, applied surcharges and credits, and compares them with the ledger. The result is written to the reconciliation report and published on the Harbor Bus so that dashboards can display it.

Normal runtime is short. If the job has not finished well after it started, treat that as a separate problem and check the job logs before looking at numbers.

## Thresholds and effects

A mismatch above 0.01% blocks invoice generation. This is deliberate: sending customers incorrect invoices is more costly than sending them late. Below the threshold, the job records the mismatch in the report and invoicing continues as normal.

When invoicing is blocked, the job posts an alert to the Billing on-call through Pagerline and marks the day as held. No invoices are produced for the held day until the block is released.

## Investigating

Work through these checks in order.

1. Open the reconciliation report and note the size of the difference and which currency and customer segments it affects.
2. Check whether the fuel surcharge of 8.5% of the base rate was applied consistently. Surcharge mismatches are the most common cause, usually from a booking amended after the pricing snapshot was taken.
3. Look for bookings that moved to `CANCELLED` after the ledger entry was written. A late cancellation can leave a charge without a matching booking.
4. Compare event counts for the day on the Harbor Bus against the ledger entry count. A missing event means a consumer fell behind or dropped a message.
5. Check for rounding differences in conversion between euros and US dollars. Differences concentrated in a single currency often point here.

## Correcting a mismatch

Most mismatches are fixed by replaying the missing events, which is safe because the billing consumers are idempotent. If replay does not resolve the difference, a manual ledger correction is needed.

Finance must approve any manual correction. The on-call engineer prepares the proposed entry with a written explanation and the affected booking identifiers, and sends it to the finance approver. Nobody in engineering applies a correction on their own authority, even for a small amount, and every correction is recorded with the approver's name.

## Releasing the block

After the difference falls to or below the threshold, rerun reconciliation for the held day from the job controls. Confirm the report is clean and then release the hold. Invoice generation for the held day then runs automatically. Let customer support know if invoices were delayed by more than a day.

## Follow-up

Write a short note in the incident channel with the cause and the number of invoices delayed. If the delay caused customer-visible impact classed as SEV2 or higher, a postmortem is due within 5 working days. The Billing team lead owns the follow-up actions, and changes to the billing service require two approvals on the pull request.
