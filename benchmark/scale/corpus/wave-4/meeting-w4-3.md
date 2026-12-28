# Security review, 24 September

**Attendees:** Jonas Eriksen (Identity), Ana Ribeiro (Bookings), Hassan Qureshi (Integrations), the security lead and a representative from Platform.
**Format:** Review of the external penetration test results, 60 minutes.

## Agenda

1. Walk through the findings
2. Agree on priorities and deadlines
3. Communication to partners

## Discussion

### Findings

Penetration test found 2 high and 5 medium issues. The two high findings concerned access to booking data and the way partner keys are rotated. The medium findings were spread across several services and mostly involved missing hardening or overly verbose error messages. Nothing indicated that data had been accessed improperly.

### Priorities

The group agreed that the two high findings take priority over planned feature work in the teams concerned. Ana's team will handle the booking issue, and Hassan's team will handle the partner key process. Jonas offered Identity's help with the review of any changes that affect tokens or keys.

For the medium findings, each owning team will schedule the work within its normal planning, with the security lead tracking progress.

### Partners

Hassan will prepare a short note for partners about the improved key rotation process once it is ready, without describing the weakness.

## Decisions

- High findings take priority over feature work.
- Medium findings are scheduled by the owning teams and tracked centrally.

## Action items

- Action: all high issues fixed within 14 days.
- Security lead to publish a tracking list of all findings.
- Hassan Qureshi to draft the partner note.
- Platform to confirm a retest date with the external testers.
