# Release train change

## Summary

The release train is how every Harbor service reaches production. Engineering moved from a fortnightly train to a weekly one, so changes spend less time waiting. This page explains the new schedule, the freeze rules and what to do when a release goes wrong.

Releases go out every Tuesday.

All eight service teams, from booking to partner-gateway, use the same train. Assembly builds the release candidates and runs the checks; the deploy itself proceeds region by region, with `eu-west` (standby) first and `eu-north` (primary) afterwards.

## Why change

With a fortnightly train, each release carried a large bundle of changes. When something broke, finding the cause took long, and engineers held back small fixes to wait for the next train. A weekly cadence makes each release smaller and easier to reason about, and it shortens the wait for urgent but non-emergency fixes.

## Weekly schedule

| day | what happens |
|---|---|
| Monday | Code freeze, release candidates cut, final checks |
| Tuesday | Deploy window; release notes published |
| Wednesday to Friday | Normal development; hotfixes only through the emergency path |

The code freeze starts Monday at 18:00 UTC.

After the freeze, only fixes for problems found in the release candidate may be merged. Everything else waits for the following week. Teams should have their pull requests approved before the freeze: one approval for most services, two for `billing` and `identity`.

## Deploy day

On Tuesday, each team lead confirms their service is ready. The release manager of the week starts the train in Assembly. Teams watch their Lighthouse boards during and after the deploy and keep an eye on Pagerline for alerts.

Release notes list every change by service, so support can see what customers might notice.

## Rolling back

If a release causes problems, the default response is to roll back, not to fix forward under pressure.

Rollback by redeploying the previous tag takes about 6 minutes.

The team lead or the on-call engineer starts the rollback in Assembly, confirms the previous tag is running and posts in the team channel. After that, the cause is investigated calmly. If the problem is customer-facing, follow the incident process and open a SEV1 or SEV2 as appropriate.

## Emergency changes

A genuine emergency, such as a security fix, may leave outside the train. It needs the lead of the service plus the release manager to agree, and it follows the same review rules as any change. Emergency releases are reported in the next weekly notes.

## Tips for teams

- Merge small and often; do not save changes for freeze day.
- Use feature flags for work that is not ready, so unfinished code can ship safely switched off.
- Check that database migrations are backward compatible, so a rollback is always possible.

## Frequently asked questions

**What if my change misses the freeze?** It goes out on the next Tuesday. If it truly cannot wait, use the emergency path described above.

**Do all services release every week?** The train runs weekly, but a service with no changes simply skips that week. Nothing is deployed for it.

**Who is the release manager?** The role rotates between team leads, and the schedule is pinned in the engineering channel.
