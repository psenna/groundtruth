# ADR-005: One repository per service

## Status

Status accepted.

## Context

With eight services and eight teams, we had to decide how to organise source code. The options were one repository for everything or one repository per service. We care about team autonomy, clear ownership, fast feedback from builds in Assembly, and the ability to release each service independently of the others.

## Decision

Each service lives in its own repository named harbor-<service>. The booking service is in harbor-booking, the pricing service in harbor-pricing, and so on. The owning team controls review rules, branch settings and build configuration for its repository.

A shared library repository, harbor-libs, holds common code such as logging helpers, protobuf definitions and small client utilities. Changes to harbor-libs are reviewed by the platform team, and services pick up new versions deliberately rather than automatically, so a library change never surprises a team in the middle of a release.

## Alternatives considered

A monorepo was rejected because of long CI times. Every change would have triggered builds and tests for much more code than it touched, and the build queue would have been shared by every team. Access control and ownership rules would also have been harder to express.

## Consequences

- Builds are small and quick, and each team sees only its own results.
- Cross-service changes need several pull requests, so they are agreed in advance and sequenced carefully.
- Common code must go through harbor-libs, which prevents quiet copying between repositories but adds a step when the code needs to change.
