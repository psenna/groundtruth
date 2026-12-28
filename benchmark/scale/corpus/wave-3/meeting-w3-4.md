# Security review, 9 July

Attendees: the security engineers, Jonas Eriksen, Hassan Qureshi, Mei Tanaka, and two platform engineers.

## Agenda

1. Penetration test planning
2. Internal admin tools
3. Access to production

## Penetration test

The security team described the scope for this year's external penetration test. It will cover the public web app and the partner API, and the identity flows behind both. Internal tooling is out of scope for the external testers but will get an internal review.

Penetration test planned for September.

Hassan asked that the sandbox be used for tests of the partner API where possible so that real partner traffic is unaffected. The security team agreed and will confirm the arrangements with the testing company.

## Internal admin tools

The review found that a few internal admin tools still use their own local accounts rather than the company login. This makes it harder to remove access when someone leaves and harder to see who did what.

Decision: all internal admin tools require single sign-on.

Jonas offered to help teams connect their tools to identity. Tools that cannot support it will be placed behind a proxy that does.

## Production access

A reminder of the existing rule: access to production needs a ticket and expires after 8 hours. The security team noted two cases where access was requested without a ticket reference and will remind approvers.

## Action items

- Security team to confirm the test scope and dates with the testing company.
- Every team lead to list the admin tools their team owns and say which ones lack single sign-on.
- Jonas Eriksen to publish a short guide for connecting a tool to identity.
- Mei Tanaka to check the search admin console first, as it is one of the tools in question.
