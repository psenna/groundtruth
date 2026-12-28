# INC-110 pricing wrong currency

**Type:** Postmortem
**Service:** pricing
**Severity:** SEV2
**Status:** Closed

## Summary

Pricing returned quotes with the wrong currency for a subset of lanes. The incident was a SEV2 lasting 1 hour 5 minutes. Customers saw quotes that looked plausible but were off by the exchange rate between USD and EUR, and a small number of bookings were created from those quotes before the issue was caught.

## Timeline

All times are UTC.

| Time | Event |
|---|---|
| 09:40 | A nightly-reloaded rate table is picked up by pricing after a manual reload. |
| 10:05 | A customer success agent reports that two quotes for the same lane differ by about 8%. |
| 10:12 | The Pricing on-call engineer acknowledges the page and opens the incident channel. |
| 10:20 | The incident is classified as SEV2 (degraded). |
| 10:35 | The affected rate table is identified by comparing it with the previous version. |
| 10:45 | The previous rate table is restored and the cache is flushed. |
| 10:50 | Quotes return correct amounts again; the incident is resolved. |

## Root cause

Root cause: a rate table was loaded with USD amounts labelled EUR. The supplier file carried a currency column, but the loader trusted the label in the file header instead of validating each row. The reload therefore stored dollar amounts as euro amounts, which understated prices on the affected lanes.

## Impact

- Quotes on the affected lanes were understated until the table was restored.
- Bookings created from those quotes were identified through the booking audit trail and reviewed by the Bookings team.
- No invoices were issued from the wrong quotes, because billing recalculates amounts at invoice time.

## What went well

- The report from customer success arrived quickly and included two concrete quote ids.
- Restoring the previous table was a single command and needed no deploy.

## What went badly

- Nothing in the reload path compared the new table with the old one.
- The stale values stayed in the cache after the first fix attempt, which cost about ten minutes.

## Action items

- Action: add a currency check to the nightly reload. The check rejects any table whose currency column does not match the expected currency for the lane.
- Add a diff summary to the reload log so a large price shift is visible to the person who triggers it.
- Document the cache flush step in the pricing runbook.

The postmortem was written within the 5 working days required for a SEV2.
