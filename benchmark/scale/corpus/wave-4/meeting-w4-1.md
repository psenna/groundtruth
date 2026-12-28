# Architecture sync, 10 September

**Attendees:** Tomas Weber (Pricing), Ana Ribeiro (Bookings), Priya Nair (Tracking), Hassan Qureshi (Integrations), and two members of the Platform team.
**Format:** Weekly architecture sync, 45 minutes.

## Agenda

1. Pricing cache behaviour and rate freshness
2. Event naming on Harbor Bus
3. Open questions from the last sync

## Discussion

### Pricing cache

Tomas reported that rate changes take longer than intended to reach customers, because cached quotes keep serving older values. Ana noted that the Bookings team sees occasional confirmations that differ slightly from the quote the customer saw earlier in the day. The group agreed that fresher data was worth the extra load on Redis and PostgreSQL, and Tomas had measured that the load increase is small.

Decision: shorten pricing cache TTL to 30 seconds.

### Event naming

Priya asked that new tracking events follow the `harbor.<service>.<event>` pattern without exception. Hassan agreed and mentioned that partner-facing documentation should show the same names. No change in direction was needed.

### Carry-over items

The question about a shared library for retry policies was postponed to the next sync, because the owners were absent.

## Decisions

- Decision: shorten pricing cache TTL to 30 seconds.
- New events follow the Harbor Bus naming pattern.

## Action items

- Action: Tomas Weber to write ADR-014.
- Ana Ribeiro to check booking confirmation flows after the change and report any surprises.
- Platform team to prepare the retry-policy proposal for discussion.
