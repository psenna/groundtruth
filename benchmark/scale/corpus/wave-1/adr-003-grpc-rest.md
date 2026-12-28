# ADR-003: gRPC internally, REST externally

## Status

Status accepted.

## Context

Harbor has two kinds of API consumers. Internal services call each other many times per request and benefit from a compact, typed, fast protocol. External customers, carriers and partners use many different languages and tools, and expect an interface they can try from a terminal or a browser. One style for both audiences would fit one of them poorly.

## Decision

Internal service calls use gRPC; external APIs use REST with JSON.

- **Internal.** Services define contracts in protobuf files, generate clients in their own languages and call each other over gRPC. The contract is the source of truth, and breaking changes are not allowed without a coordinated migration.
- **External.** Public endpoints are exposed as REST resources returning JSON, documented with an OpenAPI description. The gateway layer translates between the external and internal forms where needed.

Public API versions are expressed in the URL path, for example /v1/. A new major version gets a new path prefix, and the old one is supported for an announced period so partners have time to move.

## Consequences

- Teams maintain protobuf definitions as well as the public API description for services that appear in both.
- Internal calls get strong typing and good performance, and generated clients reduce mistakes.
- External users get an API they can explore with ordinary tools.
- Any change to a public response needs care, because the URL version promises stability to every partner who calls it.

## Alternatives considered

Using REST everywhere would have been simpler to learn, but costlier and less typed for internal traffic. Using gRPC everywhere would have forced partners to adopt tooling many of them do not have.
