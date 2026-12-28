# Runbook: failed invoice run

**Owner:** Billing team
**Service:** billing

The invoice run is the monthly job that turns completed bookings and agreed surcharges into customer invoices. It is the most visible job billing owns, so a failure needs a prompt and calm response.

## Schedule

The invoice run starts at 04:00 UTC on the 1st. It processes customers in batches and writes each invoice as it goes. A normal run finishes well before the working day starts, and the run summary is posted to the Billing channel.

## Symptoms

- No run summary appears in the Billing channel after the expected time.
- The run dashboard in Lighthouse shows a stalled batch or a rising error count.
- Pagerline sends a page for the invoice job.

## Safety property

A failed run can be restarted safely because invoices are idempotent. Each invoice is identified by customer and billing month, and writing it a second time returns the existing invoice instead of creating a duplicate. This is why the first reaction to a failed run is to restart it, not to clean up by hand.

## Procedure

1. Acknowledge the page within 5 minutes.
2. Open the run dashboard and note which batch failed and what the error was.
3. Decide whether the cause is transient (a database failover, a timeout calling pricing) or persistent (bad data for one customer).
4. For a transient cause, restart the run from the admin tool. It skips invoices that already exist and continues with the rest.
5. For a persistent cause, restart with the failing customer excluded, so the other customers are not delayed, and open a ticket for the excluded one.
6. Check that the final count of invoices matches the number of customers with billable activity.
7. Post the result in the Billing channel.

## Communication

Finance must be told within 2 hours of a failed run. Send a short message to the Finance contact with the time of failure, the number of customers affected and the expected completion time. Update them when the run completes. If the failure has customer impact beyond late invoices, follow the incident process and classify it as a SEV2 or SEV3 as appropriate.

## Things not to do

- Do not delete partially written invoices by hand.
- Do not change amounts in the database to make a run pass.
- Do not skip the Finance message because the restart worked; they still need to know.

## Follow-up

Record the cause in the run log and, for repeated failures, add a work item to the Billing backlog. Billing changes need two approvals on their pull request, including fixes made after a failed run.

## Verification checklist

After any restart, confirm the following before closing the page:

- The run summary shows zero failed batches.
- The count of invoices equals the count of customers with billable activity.
- Sample three invoices from different batches and check totals against the booking records, including the 8.5% fuel surcharge on the base rate.
- The Finance contact has acknowledged the message.

## Contacts

The Billing on-call engineer is paged through Pagerline. The Billing team lead is the escalation point for decisions about skipping a customer or delaying the run, and the Finance contact is listed in the Billing channel topic.
