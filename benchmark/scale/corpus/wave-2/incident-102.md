# INC-102 billing double charge

## Summary

This is the postmortem for INC-102, a SEV1 lasting 2 hours 10 minutes. During the incident, the billing service charged some customers a second time for the same invoice. Because the incident affected customer money directly, it was classified as SEV1, and the billing and finance teams worked on it together until all affected customers were identified and refunded.

The billing service is written in Java, uses PostgreSQL 15, and is led by Marcus Osei. It has the strictest availability target on the platform, 99.99%, and changes to it need two approvals on every pull request. None of that prevented this failure, because the defect sat in the interaction between payment retries and a slow payment provider, not in a single reviewed change.

## Impact

- 212 customers were charged twice
- The duplicate charges were all for monthly invoices created in the same billing run.
- Customer support received a spike of contacts and handled them with a prepared message.
- The incident counts against the availability target for billing for the month.
- No customer was charged more than twice for the same invoice.

## Timeline

All times are relative to the start of the incident.

| time | event |
|---|---|
| T-30 min | the payment provider begins responding slowly to charge requests |
| T+0 | the first duplicate charge is recorded; no alert fires |
| T+25 min | a support agent reports two customers with double charges |
| T+35 min | Pagerline pages the Billing on-call engineer, who acknowledges within 5 minutes |
| T+50 min | SEV1 is declared and the incident channel is opened |
| T+1 h 05 min | the retry job is identified as the source of duplicates |
| T+1 h 20 min | the retry job is disabled, and no new duplicates appear |
| T+1 h 45 min | the list of affected customers is produced from the payment ledger |
| T+2 h 10 min | the provider is back to normal latency and the incident is closed |

## Root cause

Root cause: a payment retry ran while the first attempt was still pending. When the provider was slow, a charge request did not return before the retry timer fired. The retry job treated "no answer yet" as "failed" and issued a new charge request for the same invoice. The provider eventually completed both requests, so the customer was charged twice.

Three conditions combined:

1. The retry timer was shorter than the slowest legitimate provider response.
2. The retry job only checked the invoice status, which stays unpaid while a charge is pending.
3. The charge request carried no key that would let the provider recognize a repeat of the same request.

## Detection

The incident was detected by customer support, not by monitoring. There was no alert on the rate of charges per invoice or on the share of invoices with more than one charge. Latency alerts for the provider call existed, but they were set to page only after a longer period than the slowdown lasted at first.

## Response

The response had four steps.

1. **Stop the damage.** After the cause was identified, the retry job was disabled by a configuration change. Normal first-attempt charging continued.
2. **Find affected customers.** Billing engineers compared the payment ledger with invoices to find invoices with more than one successful charge.
3. **Refund.** Finance and Billing prepared refunds for the second charge of each affected invoice.
4. **Communicate.** Support sent each affected customer a message explaining the double charge, the refund and the expected timing.

Refunds were completed within 3 working days. Customers received a confirmation message when their refund was issued. A small number of customers needed their bank to process the return, and support followed up with those customers individually.

## What went well

- The page was acknowledged within the 5 minute target.
- The ledger made it possible to produce an exact list of affected invoices.
- Finance and Billing coordinated refunds without delay.
- Support had a clear message to send, which reduced repeat contacts.

## What went poorly

- No monitoring covered the number of charges per invoice, so the problem ran for 25 minutes before anyone noticed.
- The first 25 minutes of investigation focused on the provider, since its latency looked abnormal, and the retry job was only suspected later.
- The retry job could not be switched off quickly, and the configuration change needed manual steps.
- There was no documented procedure for refund campaigns.

## Where we got lucky

The slowdown happened outside the busiest hour of the billing run, so fewer invoices were affected than could have been. A longer slowdown would have increased the number of customers charged twice.

## Actions

- Action: add an idempotency check to payment retries; owner Marcus Osei
- Add an alert on invoices with more than one charge, owned by the Billing team.
- Make the retry job switchable by a single flag in the standard configuration.
- Lengthen the retry timer and make it depend on the provider's observed response time.
- Write a short runbook for refund campaigns, with finance review steps.
- Review all other retry loops in billing for the same pattern.

## Follow-up

A postmortem for a SEV1 is due within 5 working days, and this review was completed within that period. Progress on the actions is tracked in the Billing backlog and reviewed at the weekly engineering sync until every item is closed. The Billing team will report back when the idempotency check has shipped and when the new alert has been tested against a replay of the incident.

## Lessons

Retries are only safe when the operation they repeat can be recognized as the same operation. The idempotency approach the Bookings team adopted for booking creation applies equally to money movement, and billing should be at least as careful as bookings. A pending operation is not a failed operation, and any retry logic must be able to tell the two apart.

## Appendix: investigation notes

### Ledger comparison

To find affected customers, Billing engineers joined invoices to ledger entries and looked for invoices with two or more successful charges. They then checked each match by hand against the provider's records before preparing a refund, since a refund to the wrong customer would add a second problem. The comparison was run twice, once at the time the retry job was disabled and again after the provider returned to normal, to catch charges that completed late. The second run found no additional customers.

### Why the first diagnosis was wrong

Early on, the team saw high latency on the provider calls and assumed the provider was double-processing requests on its side. The retry job was only examined after an engineer noticed that the number of charge requests sent was larger than the number of invoices in the billing run. A dashboard showing requests per invoice would have made that obvious in minutes.

### Communication log

- The incident channel was opened when the SEV1 was declared, and status updates were posted there at the regular cadence for SEV1.
- Support was briefed once the cause was known, and the prepared customer message was reviewed by finance before sending.
- Executives received a short summary when the number of affected customers was confirmed.

### Refund process

Refunds were issued in batches by finance, starting with the largest amounts. Each batch was reconciled against the ledger before the next one began. Customers whose cards had expired or been replaced needed manual handling, which accounted for most of the time between the first and last refund. A customer-facing note explained that the refund might take several days to appear on a statement, depending on the bank.

### Questions the review asked

1. Could the payment provider have rejected the second request? Only if the request had carried a key that identifies a repeat. It did not, which is the gap the idempotency check in the actions closes.
2. Could an existing alert have caught it? No alert looked at charges per invoice, which is why one is on the action list.
3. Could the retry job have been switched off sooner? Only with a single flag, which does not exist yet and is also on the action list.

### Design notes for the fix

The idempotency check will create a stable key for each invoice and attempt before any request is sent. The key is stored with the invoice in PostgreSQL 15. A retry first looks up the key and the state of the earlier attempt. If the earlier attempt is still pending, the retry waits and asks for its result instead of sending a new charge. Only a confirmed failure allows a new attempt, and the new attempt gets a new key linked to the earlier one. The same key is sent to the payment provider, so the provider can also recognize a repeat on its side.
