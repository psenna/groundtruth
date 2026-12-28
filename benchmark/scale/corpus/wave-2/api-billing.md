# billing API reference

The billing service, written in Java and operated by the Billing team, manages invoices and refunds for Harbor customers. This page describes the REST endpoints. All paths are under `/v1`, bodies are JSON unless stated, and every call needs a bearer access token. Customers can only see their own data.

## Listing invoices

GET /v1/invoices lists invoices for a customer.

Supported parameters:

| Parameter | Description |
|---|---|
| status | `open`, `paid` or `void` |
| from | Earliest invoice date |
| to | Latest invoice date |
| cursor | Pagination cursor from a previous response |
| limit | Page size |

Results are sorted by invoice date, newest first. Each entry contains the invoice number, date, currency, total, status and the identifiers of the bookings it covers.

## Getting one invoice

GET /v1/invoices/{number} returns the invoice with its line items, including the base rate, the fuel surcharge of 8.5% of the base rate and any credits.

Invoices are PDF or JSON. Choose the format with the `Accept` header: `application/json` for structured data or `application/pdf` for the printable document. If neither is requested, JSON is returned. PDF generation can take a moment for invoices with many line items.

## Refunds

Refunds are created with POST /v1/refunds and are idempotent.

Send an `Idempotency-Key` header with every refund request. Repeating the same request with the same key returns the original refund instead of creating another, which makes retries after timeouts safe. The body contains the invoice number, an amount and a reason code. A refund cannot exceed the amount paid on the invoice, and a partial refund can be followed by further refunds until the paid amount is used up.

GET /v1/refunds/{id} returns the refund and its status, which is `pending`, `completed` or `failed`.

## Credits

If a customer is entitled to an SLA credit, it appears as a credit line on the next invoice. Credits are created internally and cannot be requested through this API.

## Errors

| HTTP status | code | Meaning |
|---|---|---|
| 400 | INVALID_REQUEST | A field is missing or malformed |
| 404 | INVOICE_NOT_FOUND | No such invoice |
| 409 | REFUND_EXCEEDS_PAID | Amount is above the paid total |
| 429 | RATE_LIMITED | Too many requests |

Error responses include a `request_id`; quote it when contacting support.

## Notes

The billing service targets a 95th percentile latency of 500 ms. Changes to the API go through a review that needs two approvals on the pull request.

## Example: listing and downloading

To find a customer's unpaid invoices, call GET /v1/invoices with `status` set to `open`. To fetch the printable copy of one of them, call GET /v1/invoices/{number} with the `Accept` header set to `application/pdf`. The response includes a `Content-Disposition` header suggesting a file name based on the invoice number.

## Currencies

Invoices are issued in the currency agreed in the customer's contract, and the `currency` field on every invoice and refund states it. Amounts are returned as decimal strings with two places so they are never altered by floating point handling in the client.

## Versioning

New fields may be added to responses, so clients should ignore anything they do not recognise. Breaking changes are introduced under a new version path with advance notice.
