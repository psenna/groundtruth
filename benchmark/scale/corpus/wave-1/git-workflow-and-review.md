# Git workflow and code review

All Harbor code is reviewed before it merges. This page covers how to name branches, how many approvals you need and how changes are merged.

## Branches

- Branches are named <team>/<ticket>-<slug>.

The team is your team's short name, the ticket is the tracker identifier and the slug is a few words describing the change. A slug should be lowercase and separated by hyphens. Keep branches short-lived and rebase on the main branch before asking for review.

## Reviews

- Pull requests to billing and identity need two approvals; all others need one.

The stricter rule exists because these two services handle money and credentials. Authors should describe what changed and why, how it was tested, and any rollout concerns. Reviewers check correctness, tests and operational impact.

Assembly must pass before a pull request can merge.

## Merging

- Commits are squashed on merge.

The result is one commit per pull request on the main branch, with the pull request title as the message. This keeps history easy to read and makes reverting a change simple.

## Releases

Merged changes go out through the release train, every second Thursday. Check with your team lead before merging a risky change just before the train.

## Example

A Pricing engineer working on ticket 482 to adjust a rounding rule might name the branch `pricing/482-fix-rounding`. They open a pull request, get one approval, wait for Assembly to pass and merge; the commits are squashed into one.

## Tips for authors

- Keep pull requests small enough to review in one sitting.
- Link the ticket and describe how you tested.
- Respond to review comments promptly, and ask for a call if a thread goes round in circles.
