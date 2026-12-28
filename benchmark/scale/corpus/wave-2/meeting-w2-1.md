# Architecture sync, 12 March

Weekly architecture sync for service leads. Notes taken by the Bookings team.

## Attendees

Attendees included Ana Ribeiro, Tomas Weber and Priya Nair. A few engineers from the Platform team joined for the second item.

## Agenda

1. Duplicate bookings from retried requests
2. Planned maintenance window for the standby region
3. Open questions on event naming

## Discussion

### Duplicate bookings

Ana reported that support tickets about duplicate bookings are mostly traced to clients retrying after a timeout. Tomas asked whether this could be solved on the pricing side; the group agreed it is a booking concern. Priya noted that tracking would also benefit if retries stop producing extra events downstream.

The group compared a client-supplied key with server-side content matching. Content matching was rejected because two legitimate bookings can have identical content. A client-supplied key is simple and well understood.

- Decision: adopt idempotency keys for booking creation

### Standby region maintenance

The Platform team will schedule a window to rehearse switching to `eu-west`. No service changes are needed beforehand. Dates will be announced by email.

### Event naming

A short discussion confirmed that topics keep the `harbor.<service>.<event>` pattern. No changes proposed.

## Action items

- Action: Ana Ribeiro to write ADR-006 by 19 March
- Platform team to circulate the maintenance window dates

## Notes for those who missed it

The key point for anyone building a client is that retries must reuse the same key. The Bookings team will publish guidance with the ADR, including examples for partner integrations. Questions can go to the Bookings channel.
