# Runbook: regional failover

Owner: Platform team. This runbook explains how to move Harbor from one region to the other when the active region cannot serve customers. It is written to be followed under pressure, so the steps are short and each states what to check. Read it before you are on call, not during an incident, and take part in the drills.

## Regions

Primary region is eu-north; standby is eu-west.

Customer traffic is normally served from eu-north. The standby region holds replicated data and a smaller footprint of running services that can be scaled up when needed. Datastores are replicated continuously to the standby, and the nightly full backup at 02:00 UTC, retained for 35 days, is a separate protection against data loss and does not replace replication.

Failing back to eu-north once it is healthy uses the same steps in the opposite direction, but it is a planned operation and should not be rushed.

## Who decides

The decision to fail over is made by the incident lead.

The on-call engineer who notices the problem does not fail over alone. They page the incident lead through Pagerline, and the incident lead decides after hearing from the on-call engineers of the affected services. A failover is a customer-visible event, it can lose a small amount of recent data, and it should be used when waiting for recovery is clearly worse than moving.

Typical reasons to fail over:

- A regional outage at the cloud provider that affects several services at once.
- A network partition that leaves the primary region unreachable for customers.
- A failure of a shared dependency, such as the event bus or the main datastores, that cannot be restored in the region within a reasonable time.

Reasons not to fail over:

- A fault in a single service. Roll back or restart that service instead.
- A slow dependency that is recovering. Wait and watch.
- A fault caused by a bad deployment. Use the release train rollback.

## Before you start

Check these items. If a check fails, tell the incident lead, who may still decide to proceed.

1. Open an incident with the right severity. A regional failure is normally SEV1, a customer-facing outage. Under SEV1, status updates go out on the regular cadence for the incident.
2. Confirm the standby region is healthy in Lighthouse: services are running, replication lag is shown, and the standby datastores are reachable.
3. Record the replication lag for each datastore. This tells you how much recent data may be missing after the move.
4. Make sure access to production is available for the people who will run the steps. Access needs a ticket and expires after 8 hours, so for a long incident someone must renew it.
5. Announce in the incident channel that a failover is being prepared and who is running each step.

## Steps

### 1. Freeze changes

Pause deployments from Assembly and stop any release in progress. Nothing new should be rolled out in either region until the failover is complete.

### 2. Stop writes in the primary

If the primary region is still partly reachable, put the services into read-only mode so writes stop and replication can catch up. If it is not reachable, skip this step and accept that the last writes may be missing.

### 3. Promote the datastores in the standby

Promote each datastore replica in eu-west, in this order: identity, booking, billing, pricing, partner-gateway, tracking and search. The identity datastore comes first because other services need to authenticate requests. Check each promotion before moving on and write the replication lag you see in the incident channel.

### 4. Scale up services in the standby

Scale the services in eu-west to the production size. Start with identity, then booking, pricing, tracking and billing, and then notifications, search and partner-gateway. Wait until each service reports healthy before continuing.

### 5. Switch the event bus

Harbor Bus in eu-west takes over from the mirrored streams. Confirm that consumers are connected and that there is no growing backlog on the main streams.

### 6. Change DNS

Point the public names of the web app and the API to eu-west. DNS time-to-live is 60 seconds, so most clients should follow the change within a couple of minutes, though some resolvers hold on to old answers for longer. Do not wait for every client; watch traffic arriving in eu-west instead.

### 7. Verify

- A test booking can be created and read back, and its state moves from `DRAFT` to `CONFIRMED` as expected.
- Tracking events arrive and show on a test shipment.
- A token can be issued and verified.
- Email notifications leave the platform.
- Alerts show healthy status for each service.

### 8. Communicate

Tell Support that the failover is complete and that customers may see a short interruption and, in rare cases, missing very recent changes. Update the status page. Continue regular updates until the incident is resolved.

## Timing and drills

The last drill took 17 minutes against a target of 15.

The target counts from the incident lead's decision to the point where the verification list is complete. In the last drill, the datastore promotion and the wait for services to scale were the slowest parts, and the team noted that several people were waiting for permissions that could have been requested in advance. The drill findings are:

| Area | Finding | Follow-up |
|---|---|---|
| Access | Several engineers needed production access during the drill | Request access when the incident is opened |
| Scaling | Services were scaled one after another | Start independent services in parallel |
| Verification | The checklist was kept in several places | Use this page as the single list |

The drills are run regularly, and the incident lead role rotates between engineers so that more people have practised the steps. A drill should always end with a short review, and any change to the runbook is made on the same day while memories are fresh.

## After the failover

1. Keep the incident open until the platform is stable in eu-west and the team has checked data for gaps.
2. Compare the data in the standby with the replication lag you recorded. If writes were lost, work with the service leads to identify them and tell affected customers through Support.
3. Plan the recovery of the original region. Do not fail back during the incident.
4. Write the postmortem. Postmortems are due within 5 working days of a SEV1 or SEV2.

## Common problems

**Services start but cannot reach their datastore.** Check that the promotion completed and that the service configuration points at the regional address. Do not edit configuration by hand in production; use the normal configuration path.

**Consumers on Harbor Bus show a backlog.** Check that consumers are connected, and give them time to catch up. If the backlog keeps growing, tell the owning team.

**DNS appears not to change.** Check that the record was updated and the time-to-live is 60 seconds. Check from more than one network. Some corporate resolvers hold records longer.

**Customers report old data.** This is expected if replication lag was non-zero at the moment of the failover. Share the recorded lag with Support so they can answer consistently.

## Keeping this runbook current

The Platform team reviews this runbook after every drill and every real failover. Changes that affect the order of steps are announced in the platform channel. Service leads should tell the Platform team when a service changes its datastore or its dependencies, because the promotion and scaling order depends on them.

## Roles during a failover

- **Incident lead:** decides, coordinates, and approves each phase. Does not run commands.
- **Platform engineer:** runs the datastore promotion, scaling and DNS steps.
- **Service on-call engineers:** confirm their own service is healthy after scaling and run its part of the verification.
- **Communications owner:** writes status updates and keeps Support informed.

Keeping these roles separate stops the incident lead from being pulled into command-line work and keeps one person responsible for each step.
