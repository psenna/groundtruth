# Architecture sync, 25 June

Attendees: Jonas Eriksen, Ana Ribeiro, Mei Tanaka, Hassan Qureshi, and a security engineer.

## Agenda

1. Access token lifetime
2. Gateway behaviour on expired tokens
3. Open questions

## Access token lifetime

Jonas presented the case for a shorter lifetime for access tokens issued by identity. A stolen token is usable until it expires, and the current lifetime gives an attacker more time than the security engineer is comfortable with. Clients already refresh tokens in the background, so a shorter lifetime adds a few more refresh calls but should not be visible to users.

Mei raised a concern that the search web client sometimes holds a token for a long page session. Jonas answered that the client already refreshes ahead of expiry and that he would check the retry path.

Decision: shorten access tokens to 10 minutes.

## Gateway behaviour

Hassan noted that the partner gateway forwards authentication errors as received. Partners with long batch jobs will see more expired-token responses and should refresh instead of retrying. The Integrations team will update the partner documentation to say so.

## Action items

- Action: Jonas Eriksen to ship the change in version 2.9.
- Hassan Qureshi to update the partner documentation on handling expired tokens.
- Mei Tanaka to confirm the search client refresh logic against the shorter lifetime.
- Ana Ribeiro to check that the booking web flow does not lose a half-filled form when a token refresh fails.

## Notes

Because pull requests to identity need two approvals, Jonas will ask for review early so the change does not hold up the release. The security engineer asked that the change be mentioned in the next release announcement.
