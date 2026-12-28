# Runbook: PostgreSQL failover

Use this runbook when the primary of a PostgreSQL 15 database must be replaced by its replica, either because it is unhealthy or because maintenance requires it. It applies to every Harbor service that uses PostgreSQL, such as booking, billing, identity and partner-gateway.

## Before you start

- Confirm the problem on the service dashboard in Lighthouse: connection errors, a failing health check or a primary that no longer accepts writes.
- Tell the owning team's lead and post in the incident channel if there is one.
- Check that a replica exists and is healthy.

## Check replication lag

Replication lag must be below 5 seconds before failing over. A larger lag means the replica is missing recent writes, and promoting it would lose them. If the lag is higher, wait for it to fall, or, if the primary is lost entirely, ask the team lead to accept the potential data loss before going ahead. Record the lag value you saw in the incident notes.

## Perform the failover

Failover is done with the command `harborctl db failover <service>`, where <service> is the service name, for example booking. The command stops writes on the old primary, promotes the replica and reports when the new primary accepts connections. It normally completes in under a minute. Do not run it twice in a row; if it reports an error, read the message and ask for help before retrying.

## After the failover

1. After failover, update the connection alias within 10 minutes. Services reach their database through an alias, and it must point to the new primary so that new connections go to the right place.
2. Watch the service dashboard for errors and for connection counts returning to normal.
3. Build a new replica from the new primary so that redundancy is restored.
4. Confirm that the most recent backup completed. Nightly full backups run at 02:00 UTC and are retained 35 days, so a recent restore point exists even if something unexpected happens.

## Notes on the standby region

The standby region, eu-west, holds replicas that can be promoted in a regional emergency, but regional failover is a larger decision made by the incident lead and is not covered here.

## Follow-up

Open a ticket for the cause of the failover. If customers were affected at SEV1 or SEV2 level, a postmortem is due within 5 working days.
