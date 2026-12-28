# The identity service

The identity service decides who is calling Harbor. It authenticates customers, staff and internal services, issues the tokens that other services check, and holds the model of organisations, users and roles.

## Ownership and technology

- The identity service is owned by the Identity team, led by Jonas Eriksen.
- It is written in Kotlin and stores data in PostgreSQL 15.
- It listens on port 8086.
- The code lives in the `harbor-identity` repository.

## Service level objectives

- Availability SLO is 99.99%; p95 latency target is 150 ms.

Almost every request in Harbor touches identity in some way, so an outage here is felt everywhere. This is why it shares the strictest availability objective with billing and has the tightest latency target of the core services. Lighthouse carries an "Identity overview" board, and burn-rate alerts page the Identity on-call engineer through Pagerline.

## Tokens and sessions

When a user signs in, the service issues a short-lived access token and a longer-lived refresh token.

- Access tokens are valid for 15 minutes.
- Refresh tokens are valid for 30 days.

Services validate access tokens locally using published verification material, so a normal request does not need a round trip to identity. When an access token expires, the client uses its refresh token to obtain a new one. Signing out, or an administrator disabling an account, revokes the refresh token so no further access tokens can be obtained.

The short access token lifetime limits how long a stolen token is useful, while the refresh token keeps customers from having to sign in repeatedly.

## Staff accounts

- Multi-factor authentication is mandatory for staff accounts.

Staff sign in with a second factor in addition to their password. Customer accounts can enable it optionally, and organisation administrators can require it for their own users.

## Roles and organisations

Every user belongs to an organisation, and each organisation has one or more administrators. Roles determine what a user can do; for example, a booking agent can create bookings but cannot see invoices. Internal services authenticate to each other with service identities issued by this service.

## Dependencies

| Dependency | Use |
|---|---|
| PostgreSQL 15 | Users, organisations, roles, refresh tokens |
| Vaultline | Signing material and credentials |
| notifications | Password reset and sign-in alert messages |

## Deployment

The service is built in Assembly and runs in `eu-north` (primary) and `eu-west` (standby). Deploys use the release train, every second Thursday. Pull requests to billing and identity need two approvals; all others need one, so every change to `harbor-identity` needs two approvals.

## Operating notes

- Nightly full backups run at 02:00 UTC and are retained for 35 days.
- Signing material is never stored in the repository; it lives in Vaultline.
- A spike in failed sign-ins is reported to security and handled as at least a SEV3.

## Signing in, step by step

1. The client sends credentials to the identity service over the public edge.
2. The service checks the password against its stored verifier and, for staff, requires the second factor.
3. On success it returns an access token and a refresh token.
4. The client attaches the access token to every call; other services validate it locally.
5. When the access token expires, the client presents its refresh token and receives a new access token.

Failed attempts are counted per account and per source address. After repeated failures the account is temporarily locked and the owner is notified by email through the notifications service.

## Service identities

Internal services do not use passwords. Each one is issued a service identity and short-lived credentials from Vaultline. This lets the Identity team say exactly which service made which call, and rotate credentials without touching service code.

## Support questions

- A user who cannot sign in should first use the password reset flow; support can trigger it but cannot see passwords.
- Support cannot disable multi-factor authentication for staff; staff recovery goes through the Identity team and a ticket.
- Organisation administrators manage their own users through the web application.
