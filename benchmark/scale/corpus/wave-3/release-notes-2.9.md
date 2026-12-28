# Release notes 2.9

Monthly release notes for Harbor version 2.9, shipped in July. This release is about partner capacity and a tighter authentication window.

## Highlights

- Version 2.9 raised the partner rate limit to 300 requests per minute per partner.
- Access tokens now last 10 minutes instead of 15.

## Partner gateway: higher rate limit

Partners integrating through the partner gateway asked for more headroom, particularly those who poll shipment status for large fleets. The limit now applies per partner rather than per credential, which means a partner cannot multiply its allowance by creating extra credentials. The limit is 300 requests per minute per partner, and the gateway still returns a clear throttling response with a retry hint when a partner exceeds it.

Guidance for partner managers:

- Tell partners the new figure and encourage them to use webhooks instead of polling where possible.
- Partners who hit the limit regularly should be contacted before any exception is considered.
- Rate limit headers in responses show the remaining allowance, so integrators can pace themselves.

## Identity: shorter access tokens

Access tokens now last 10 minutes instead of 15. Clients that already refresh tokens on a timer or on a rejected request need no change. Clients that cache a token and assume a longer life may see more refresh calls and should review their logic. The shorter life reduces the window in which a leaked token could be used.

## Other changes

### Documentation

The partner onboarding guide and the authentication reference both show the new figures. Example code in the guide refreshes tokens at roughly three-quarters of their lifetime.

### Dashboards

A new panel shows throttled requests per partner, which helps the Integrations team see who is approaching the limit.

## Upgrade notes

| Area | Change | Action required |
|---|---|---|
| Partner gateway | Higher per-partner limit | Update partner-facing docs |
| Identity | Shorter token life | Check client refresh logic |
| Dashboards | Throttle panel | None |

## Rollout

The release followed the usual path with no downtime. Because token life is read at issuance, tokens already issued kept their original expiry and the new life took effect as users signed in again. Over the first days after release, refresh traffic rose modestly and settled.

## Known issues

- Some long-running partner batch jobs hold a single token for the whole run and will need to refresh mid-job.
- The throttle panel groups partners by display name, so renamed partners appear twice until the next day.

## Frequently asked questions

**Does the new limit apply to internal callers?** No. It applies to partners using the gateway. Internal calls use gRPC and are governed separately.

**What happens if a partner has several credentials?** All of them count towards the same allowance for that partner.

**Will existing tokens be cut short?** No. Tokens already issued keep their original expiry.

**Where can a partner see its usage?** The rate limit headers on each response show the remaining allowance, and the partner manager can share the throttle panel view on request.

## Communication plan

Partner managers sent a short email to every partner ahead of the release, covering both the new limit and the token change. The email linked to updated guides and to an example of a polite retry loop that backs off on throttling responses.
