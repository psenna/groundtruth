# Release notes 2.8

Monthly release notes for Harbor version 2.8, shipped in June. This release changes how Harbor sends email and tidies up a few messaging details.

## Highlights

- Version 2.8 replaced Sendwave with Postline as the email provider.
- SMS segments stay at 160 characters.

## Email provider

The notifications service now hands outgoing email to Postline. Templates, sender addresses and unsubscribe handling are unchanged, so customers should not notice a difference apart from faster delivery. The switch was made behind a configuration flag and moved over gradually, so that a rollback to the previous path stayed possible until the migration was complete.

Support notes:

- Bounce and complaint reports now arrive through the new provider's feed, and the support dashboard reads from it.
- Delivery receipts in the admin view use the new provider's status names, which are mapped to the existing labels.
- Credentials for the provider are held in Vaultline and were rotated as part of the cutover.

## SMS

Nothing changes for text messages. SMS segments stay at 160 characters, so message length and cost per segment are the same as before. Longer messages are still split into multiple segments, and templates that approach the limit should be reviewed as usual.

## Upgrade notes

- No API changes for clients of the notifications service.
- Teams with custom email templates should send a test message after the release to confirm rendering.

## Known issues

- A small number of older bounce records still show the previous provider's reason codes in the admin view.
