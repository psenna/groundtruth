# Notifications API quick guide

A condensed guide to calling the notifications service. It belongs to the Messaging team, led by Lucia Fernandes, and is written in Node.js on top of Redis. It listens on port 8085, and its repository is `harbor-notifications`. The target is 99.5% availability with a p95 latency of 800 ms. Outside callers use REST with JSON, while other Harbor services talk to it over gRPC.

## What it does

It converts events into messages for customers and partners. Most messages start from Harbor Bus events, but internal tools and approved partners can also send one directly with `POST /v1/notifications`. Available channels are email, sms and push. Templates are versioned and addressed by id.

## Authentication

Send a bearer token from the identity service. No valid token gives `401`. A token without the notifications scope gives `403`.

## Sending

One call sends one message and answers `202 Accepted` once it is queued. That only means it is waiting for delivery, not that anyone has received it.

Fields you can set:

- `channel`, `recipient` and `template_id` are required.
- `template_version` is optional and defaults to the newest published version.
- `variables` fills in placeholders in the template.
- `reference` is free text, such as a booking reference, that comes back when you check status.

A message uses exactly one channel. To reach a customer by two channels, make two calls.

Recipient rules by channel:

- email needs a valid address.
- sms needs a number in international format, and long bodies are split by the provider.
- push needs a device reference registered by the mobile app; unknown ones get `422`.

## Templates

Changing a template creates a new version and keeps the old ones. If you name a version, exactly that version is used. If a required variable is missing, rendering fails with `422`. Templates are maintained by the Messaging team in an internal tool, not through this API.

## Checking status

`GET /v1/notifications/{id}` returns one of these states: queued, sent, delivered or failed. A failed message carries a `reason`. Sms and push confirmations can come late, so avoid tight polling and prefer events.

## Errors

| status | meaning |
|---|---|
| `400` | bad JSON or unknown channel |
| `401` | missing or invalid token |
| `403` | no notifications scope |
| `404` | unknown message or template id |
| `422` | template cannot render, or recipient invalid for the channel |
| `429` | too fast; wait for `Retry-After` |
| `503` | load shedding; retry with backoff |

Error bodies contain `code` and `message`. Queue depth and delivery rates are on the Lighthouse boards, and alerts page through Pagerline.
