# Release notes 2.4

Monthly release notes for Harbor version 2.4, shipped in February. These notes are written for engineers, support staff and partner managers who need a quick view of what changed for customers and for operators.

## Highlights

- Version 2.4 added multi-currency invoices to billing.
- Search got a filter for destination port.

## Billing

Invoices can now be issued in the currency the customer agreed on in the contract, rather than only in the company default. Each invoice carries a single currency, and the exchange rate used for conversion is recorded on the invoice at the time it is generated. Existing invoices are unchanged. Finance users will see a new currency column in the invoice list and a currency selector in the invoice detail view.

Operators should note that the nightly reconciliation job now groups totals per currency before summing, so reports that previously showed one total now show one line per currency.

## Search

Customers and support agents can narrow shipment search results by destination port. The filter accepts a port code or a port name and can be combined with the existing carrier and date filters. Result counts shown in the sidebar update with the filter. The filter is applied inside the query, so paging behaves the same as before.

## Upgrade notes

- No database migrations require downtime.
- Clients of the billing API that parse invoice totals should read the new `currency` field instead of assuming the default currency.
- Support runbooks were updated with screenshots of the new invoice list.

## Known issues

- The port filter does not yet suggest alternative spellings of port names; users must type a recognised name or code.
- Multi-currency invoices cannot be merged into a single statement. A follow-up is being scoped.

Questions about this release can be raised in the engineering announcements channel.
