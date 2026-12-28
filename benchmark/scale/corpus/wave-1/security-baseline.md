# Security baseline

This page sets out the minimum security rules that apply to all Harbor engineering work. Individual services may add stricter rules, but none may fall below this baseline. The rules are intentionally short so that everyone can remember them.

## Secrets

Secrets are stored in Vaultline and never in repositories. That includes API keys, database passwords, signing keys and tokens of any kind. Code reads secrets at runtime from Vaultline, and configuration files refer to a secret by its name only. This applies equally to example files, test fixtures, build scripts and documentation.

If you suspect that a secret has been committed or pasted somewhere it should not be, tell your team lead and the security contact straight away, and rotate the secret in Vaultline. Removing the commit is not enough on its own, because history and clones may still hold the value.

## Production access

Access to production needs a ticket and expires after 8 hours. The ticket states the reason, the system and the person who approved it. When the access expires, it must be requested again if the work is not finished. Access is never shared between people, and engineers do not keep standing access to production data.

## Identity of staff

Multi-factor authentication is mandatory for all staff. This covers the single sign-on portal, the source hosting service, Vaultline, Lighthouse, Pagerline and Assembly. Hardware keys are preferred; authenticator apps are acceptable. Text message codes are not accepted for any system holding production access.

## Dependencies and builds

Dependencies are scanned on every build in Assembly. A build that reports a high-severity finding in a dependency fails, and the owning team must upgrade or replace the package, or record a short-lived exception approved by the team lead and the security contact. Teams keep dependencies current so that scans stay quiet and upgrades stay small.

## Code review

Every change is reviewed before merge. Pull requests to billing and identity need two approvals; all others need one. Reviewers check for security issues such as missing authorization checks, unsafe handling of input and sensitive data in logs.

## Data handling

- Do not copy production data to laptops or to non-production systems.
- Do not write personal data or customer details into logs.
- Use the least privilege that lets the work get done.

## Reporting

Report anything suspicious in #harbor-eng, or privately to the security contact if the details are sensitive.
