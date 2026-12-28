# Release process

This page describes how a change travels from a merged pull request to production in Harbor. All eight service teams use the same process so that releases are predictable and so that anyone on call can reason about what changed recently.

## The release train

Releases go out on a release train every second Thursday. Every service that has merged changes by the cut-off rides the same train. A team does not release on its own schedule; if a change misses the train, it waits for the next one. The only exception is a fix for an active incident, which follows the emergency path described below.

## Freeze

The code freeze for a train starts the Wednesday before at 18:00 UTC. From that moment, only fixes that are needed for the train itself may be merged to the release branch. New features go to the following train. The freeze gives the teams a full day of quiet time to run final checks in Assembly and to watch the staging dashboards in Lighthouse.

## Stages

1. **Merge.** Pull requests are merged after review (one approval, or two for billing and identity) and a green build in Assembly. The build includes a dependency scan.
2. **Tag.** At freeze, each team tags its repository with the version that will ship.
3. **Staging.** Assembly deploys the tagged versions to staging, where smoke checks run and the team confirms the main customer flows work.
4. **Production.** On release day, Assembly deploys to the standby region first and then to the primary region, one service at a time. Each step waits for health checks to pass.
5. **Watch.** The owning team watches its Lighthouse dashboard for at least an hour after its service is deployed.

## Rollback

A release can be rolled back by redeploying the previous tag; this takes about 6 minutes. Rollback is always the first option when a new release is suspected of causing an incident, because it is quick and needs no new code. Decide to roll back first and investigate afterwards. Database migrations must be written so that the previous version still works with the migrated schema, which is what makes this safe.

## Emergency changes

If a SEV1 or SEV2 needs a code fix outside the train, the on-call engineer and the team lead agree on it, and the change follows the normal review and build requirements. It is deployed through Assembly like any other release, and noted in the incident record so the postmortem can cover it.

## Communicating a release

Before release day, each team adds its notable changes to the shared release notes. After deployment, the release manager posts a short summary in #harbor-eng, including anything that was rolled back or deferred.
