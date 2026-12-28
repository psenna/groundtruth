# Security review, 16 April

Monthly security review with the Identity team and service leads.

## Attendees

Jonas Eriksen (Identity), the Platform security contact, and several service leads.

## Agenda

1. Signing key management
2. Status of audit findings
3. Production access tickets

## Discussion

### Signing keys

Keys used to sign tokens are currently rotated by hand, and the timing has drifted between rotations. The group agreed that a fixed schedule plus automation is safer than relying on someone remembering. Keys are held in Vaultline, and the rotation job should read and write only there.

- Decision: rotate signing keys every 90 days

### Audit findings

Two medium findings were open from the last audit. Both have owners and are scheduled for the next sprint. No high findings are open.

### Production access

Access to production continues to need a ticket and expires after 8 hours. No change proposed.

## Action items

- Action: Jonas Eriksen to automate rotation by 30 April
- Owners of the two medium findings to report progress at the next review

## Notes

The automation will log each rotation to the audit trail and alert if a rotation fails. Consumers of tokens must accept both the old and the new key during an overlap period, so that rotation does not cause failed validations. The Identity team will document the overlap window in its runbook.

## Next steps

The next security review will cover progress on the automation and the two open findings.

Minutes were shared with all attendees the same day.
