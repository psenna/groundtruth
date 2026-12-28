# The partner-gateway service

The partner-gateway service is the controlled entrance for external companies. Carriers, freight systems and other partners use it to submit bookings, push position reports and read status, without ever touching Harbor's internal services directly.

## Ownership and technology

- The partner-gateway service is owned by the Integrations team, led by Hassan Qureshi.
- It is written in Go and stores data in PostgreSQL 15.
- It listens on port 8088.
- The code lives in the `harbor-partner-gateway` repository.

External partners see a REST API with JSON payloads. Behind the gateway, calls to internal services use gRPC.

## Service level objectives

- Availability SLO is 99.9%; p95 latency target is 600 ms.

The latency target is looser than for core services because the gateway adds authentication, validation and translation, and sometimes waits on a downstream call. Lighthouse carries a "Partner gateway overview" board and alerts page the Integrations on-call engineer through Pagerline.

## Authentication

- Partners authenticate with signed API keys.

Each partner is issued a key identifier and signing material when they are onboarded. Requests are signed, and the gateway verifies the signature and checks which operations the partner is entitled to. Signing material is stored in Vaultline on Harbor's side and shown to the partner only once, at issuance. Keys can be rotated by the Integrations team without downtime because two keys may be valid at once during a rotation.

## Partners

- The gateway has 41 active partner integrations.

They range from large carriers who push vessel positions to small forwarders who submit bookings from their own systems. Each integration has a record in the gateway database containing entitlements, contact details and the dates of key issuance. The Integrations team reviews the list regularly and retires integrations that have gone quiet.

## What the gateway does

1. Authenticates and authorises the partner.
2. Validates and normalises the payload, for example converting cargo quantities into TEU.
3. Calls the right internal service, such as booking or tracking.
4. Translates the response back into the partner-facing format.
5. Records an audit entry for the call.

## Dependencies

| Dependency | Use |
|---|---|
| PostgreSQL 15 | Partner records, entitlements, audit entries |
| booking | Partner booking submissions |
| tracking | Carrier position pushes and status reads |
| pricing | Partner quote requests |
| Vaultline | Signing material |

## Deployment

The service is built in Assembly and runs in `eu-north` (primary) and `eu-west` (standby). Releases go out on the release train, every second Thursday. Breaking changes to the partner API are never made in place; a new version is introduced and partners are given notice.

## Operating notes

- A sudden rise in rejected requests from one partner is usually a signing problem on their side; contact them through the Integrations team.
- Partners cannot reach internal services except through this gateway.
- Incidents are classed SEV1 (customer-facing outage), SEV2 (degraded) or SEV3 (minor).

Pull requests to `harbor-partner-gateway` need one approval.
