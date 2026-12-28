# identity API reference

The identity service, written in Kotlin and owned by the Identity team, authenticates every caller of Harbor: customers using the web application, staff using internal tools, and machine clients such as carrier systems and other Harbor services. This page documents the public REST interface for obtaining, refreshing, validating and revoking tokens, and for reading the keys needed to verify them. Internal service-to-service calls use gRPC and are documented separately.

All endpoints are under `/v1`, accept and return JSON unless stated otherwise, and are served over HTTPS only. Requests over plain HTTP are refused.

## Concepts

Harbor uses bearer tokens. A client first proves who it is, receives a short-lived access token and, for interactive users, a longer-lived refresh token, and then sends the access token in the `Authorization` header of every call to other Harbor APIs.

| Term | Meaning |
|---|---|
| Access token | Short-lived token that authorises API calls |
| Refresh token | Longer-lived token used only to obtain a new access token |
| Client | An application registered with identity, with an identifier and, for confidential clients, a credential |
| Scope | A named permission such as `bookings:read` or `invoices:read` |
| Subject | The user or machine the token represents |

## Issuing tokens

POST /v1/token issues an access token.

The endpoint takes a form-encoded or JSON body with a `grant_type` field that selects the flow. Three grant types are supported.

### Password grant for interactive users

Used by first-party applications only. The body contains `grant_type` set to `password`, the `username`, the `password`, and the `client_id`. If the account has multi-factor authentication enabled, the response is HTTP 401 with the error `mfa_required` and an `mfa_session` value. The client then calls the endpoint again with `grant_type` set to `mfa` carrying the session value and the one-time code. Multi-factor authentication cannot be skipped or disabled per request.

### Client-credentials grant for machines

OAuth 2.0 client-credentials flow is used for machine clients. The body contains `grant_type` set to `client_credentials`, the `client_id`, the `client_secret`, and optionally a space-separated `scope` list. The response contains an access token but no refresh token, because a machine can always authenticate again. Client secrets are issued once and are stored by the owner in Vaultline or an equivalent secret manager. They are never placed in source code or configuration files.

### Refresh grant

The body contains `grant_type` set to `refresh_token`, the `refresh_token` and the `client_id`. A new access token is returned together with a new refresh token. Each refresh token can be used once; using it a second time is treated as theft, and the whole token family is revoked.

### Successful response

A successful call returns HTTP 200 with this shape:

| Field | Description |
|---|---|
| access_token | The signed access token |
| token_type | Always `Bearer` |
| expires_in | Lifetime of the access token in seconds |
| refresh_token | Present for interactive grants only |
| scope | The scopes actually granted |

## Token properties

Tokens are signed with RS256. They are JSON Web Tokens with a header naming the signing key through the `kid` field, and a payload containing the subject, the client, the granted scopes, the issue time and the expiry time.

Access tokens are valid for 15 minutes. Clients should not decode the token to decide when to renew it; use the `expires_in` value from the response and renew a little before it elapses. Do not rely on the exact lifetime in your code, because the value may be tuned over time.

Refresh tokens are valid for 30 days. Each use issues a replacement and starts a new 30-day period, so a user who signs in regularly stays signed in, while one who has been away for a month must log in again. Refresh tokens are opaque strings and carry no readable data.

## Verifying tokens

Resource servers should verify tokens locally instead of calling identity for each request.

GET /v1/keys returns the JSON Web Key Set containing the public keys that can verify tokens. Each key has a `kid`, the algorithm and the public components. Fetch the set at startup, cache it, and refetch it when you see a token with an unknown `kid`. Keys rotate on a schedule and the previous key stays published for a while after rotation, so tokens signed just before a rotation continue to verify.

When verifying, check all of the following:

1. The signature is valid for the key named in `kid`.
2. The algorithm is RS256; reject any other value, including `none`.
3. The token has not expired, allowing a few seconds of clock skew.
4. The audience and issuer match the values your service expects.
5. The scopes cover the operation being attempted.

For cases that need an authoritative answer, such as checking whether a token has been revoked, call the introspection endpoint.

## Introspection

POST /v1/introspect takes a `token` field and returns `active` as true or false, plus the subject, scopes and expiry when active. Only registered resource servers may call it, and responses should not be cached for longer than a few seconds. Local verification is cheaper and is preferred for normal traffic.

## Revocation

POST /v1/revoke takes a `token` field, which may be a refresh token or an access token, and revokes it. Revoking a refresh token also revokes the access tokens issued from it where they can be tracked. The call returns HTTP 200 even if the token was already invalid, so that it can be used safely in logout code.

## Current user

GET /v1/me returns the profile of the subject of the access token: identifier, display name, email, the organisation they belong to and their roles. It requires the `profile:read` scope. Machine clients receive the client details instead of a user profile.

## Errors

Errors follow the standard OAuth 2.0 vocabulary where possible, wrapped in the Harbor envelope with a `request_id`.

| HTTP status | error | Meaning |
|---|---|---|
| 400 | invalid_request | A required field is missing or malformed |
| 400 | unsupported_grant_type | The `grant_type` is not recognised |
| 401 | invalid_client | Client identifier or secret is wrong |
| 401 | invalid_grant | Credentials, refresh token or code is invalid or expired |
| 401 | mfa_required | A second factor is needed to continue |
| 403 | insufficient_scope | The client may not request the scopes asked for |
| 429 | rate_limited | Too many attempts |

Responses to failed logins deliberately use the same message whether the username or the password was wrong, so that the API cannot be used to discover which accounts exist.

## Rate limiting and lockout

Failed password attempts are limited per account and per source address. After a series of failures, the account is temporarily locked and further attempts return HTTP 429 with a `Retry-After` header. Machine clients are limited per client identifier. Normal use will not come near these limits; if your integration is throttled during legitimate traffic, contact the Identity team rather than building retries that hammer the endpoint.

## Practical guidance for client authors

- Keep access tokens in memory. Do not write them to logs, URLs or local storage that other scripts can read.
- Treat refresh tokens like passwords. Store them only where your platform offers protected storage.
- Refresh proactively but not on every request. A single in-flight refresh per client avoids the situation where parallel refreshes invalidate each other under the single-use rule.
- On HTTP 401 from a resource server, try one refresh, then retry the original call once. If that fails, send the user back to sign in.
- Request the narrowest scopes your integration needs. Wider scopes make a leaked token more harmful and may require extra approval.
- Never include secrets in example code or tickets. Put them in Vaultline.

## Service characteristics

The identity service targets a 95th percentile latency of 150 ms for token issuance and runs with an availability objective of 99.99%. Because every other service depends on it, changes to identity need two approvals on the pull request, and incidents are treated as customer-facing as soon as sign-in is affected.

## Getting help

Questions about registering a new client, requesting additional scopes, or rotating a client secret go to the Identity team through their request queue. The team lead is Jonas Eriksen. Include the client identifier and the `request_id` from any error response, but never the secret or any token.
