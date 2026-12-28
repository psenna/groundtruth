# notifications API reference

This page documents the REST API of the notifications service, owned by the Messaging team under Lucia Fernandes. The service is written in Node.js, keeps its queue state in Redis and listens on port 8085. External callers use REST with JSON; other Harbor services reach it over gRPC. The service targets 99.5% availability and a p95 latency of 800 ms.

## Overview

The notifications service turns events into messages for customers and partners. Most messages are triggered by events on Harbor Bus, but the REST API lets internal tools and approved partners send a message directly.

- POST /v1/notifications sends a message
- Channels are email, sms and push
- Message templates are versioned and referenced by id

All requests and responses use JSON. Authentication uses a bearer token issued by the identity service. Requests without a valid token receive `401`; tokens without the notifications scope receive `403`.

## Sending a message

`POST /v1/notifications` accepts one message per call and returns `202 Accepted` once the message is queued. Delivery is asynchronous, so a `202` does not mean the recipient has received anything yet.

| field | type | required | notes |
|---|---|---|---|
| `channel` | string | yes | one of `email`, `sms`, `push` |
| `recipient` | string | yes | address, phone number or device reference, depending on channel |
| `template_id` | string | yes | id of a message template |
| `template_version` | integer | no | defaults to the latest published version |
| `variables` | object | no | values substituted into the template |
| `reference` | string | no | free text such as a booking reference, echoed in status calls |

Example request:

```json
{
  "channel": "email",
  "recipient": "customer@example.com",
  "template_id": "booking-confirmed",
  "variables": { "booking_ref": "BK-1042", "teu": 2 }
}
```

Example response:

```json
{
  "id": "msg-88123",
  "status": "queued",
  "channel": "email"
}
```

## Channels

Channels are email, sms and push. Each channel has its own recipient format and its own size limits.

- **email**: the recipient must be a syntactically valid address. Subject and body come from the template.
- **sms**: the recipient must be in international format. Bodies longer than one segment are split by the provider.
- **push**: the recipient is a device reference registered by the mobile app. Unknown references are rejected with `422`.

A message is sent on exactly one channel. To notify a customer on two channels, make two calls.

## Templates

Message templates are versioned and referenced by id. A template holds the text for one kind of message, for example a booking confirmation or a delivery notice, with placeholders for variables.

- Publishing a change to a template creates a new version; older versions stay available.
- A request that names `template_version` is rendered with exactly that version. A request without one uses the latest published version.
- Rendering fails with `422` if a required variable is missing.

Templates are managed by the Messaging team through an internal tool and are not editable through this API.

## Message status

`GET /v1/notifications/{id}` returns the current state of a message.

| status | meaning |
|---|---|
| `queued` | accepted and waiting for delivery |
| `sent` | handed to the delivery provider |
| `delivered` | provider confirmed delivery (where the channel supports it) |
| `failed` | delivery failed; the `reason` field explains why |

Push and sms confirmations can arrive late, so clients should poll sparingly or rely on events instead of tight loops.

## Errors

Errors use a common JSON body with `code` and `message` fields.

| http status | when |
|---|---|
| `400` | malformed JSON or unknown channel |
| `401` | missing or invalid token |
| `403` | token lacks the notifications scope |
| `404` | unknown message id or template id |
| `422` | valid JSON, but the template cannot be rendered or the recipient is not valid for the channel |
| `429` | the caller is sending too fast; retry after the interval in the `Retry-After` header |
| `503` | the service is shedding load; retry with backoff |

## Operational notes

Dashboards for queue depth and delivery rates live in Lighthouse, and alerts page through Pagerline. The repository is `harbor-notifications`. Questions go to the Messaging team.
