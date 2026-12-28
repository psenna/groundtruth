# Local environment setup

This page explains how to run Harbor services on your own machine for development. It assumes you have Docker installed and access to the source repositories.

## Prerequisites

- Docker with the Compose plugin.
- Git, with access to the `harbor-platform` repository and the service repositories you plan to change.
- Enough memory, described below.

## Starting the stack

- Run `make dev` in harbor-platform to start the local stack with Docker Compose.

The command pulls or builds the images for all eight services and their datastores: PostgreSQL 15, Redis, TimescaleDB and OpenSearch, plus a local NATS JetStream standing in for Harbor Bus. The first start takes several minutes; later starts are quick. Use `make dev-down` to stop the stack.

## Resources

- The local stack needs 12 GB of free memory.

If your machine has less, start only the services you need by naming them in the make target, and keep dependencies such as booking's pricing calls in mind. The search service with OpenSearch is the largest consumer.

## Ports

- Local services use ports 8081 to 8088, the same as their service port.

So the booking service is on 8081 locally, just as in the platform, and partner-gateway is on 8088. If one of these ports is taken by another program on your machine, stop that program, since the services expect their usual ports.

## Local data and credentials

- The local database password is not a secret and is set in the compose file.

It only protects data on your own machine, and it must never be reused anywhere else. Real secrets are kept in Vaultline and are never needed locally.

## Working on one service

1. Clone the service repository next to `harbor-platform`.
2. Start the stack, then stop the container of the service you are changing.
3. Run your local build of that service on its usual port.
4. Call it with the sample requests in the repository.

## Troubleshooting

- If a container exits at once, check its logs; the most common reason is lack of memory.
- If a database seems empty, rerun the seed step from the platform repository.
- If images are stale, pull again before starting.

## Updating

Pull the latest `harbor-platform` regularly, since compose definitions and seed data change. After pulling, run `make dev` again so containers pick up the new definitions. If something behaves oddly after an update, stop the stack, remove local volumes and start again; this resets local data only.

## What the stack contains

| Part | Purpose locally |
|---|---|
| The eight Harbor services | The same code as in the platform, built from the main branch |
| PostgreSQL 15 | Data for booking, billing, identity, pricing and partner-gateway |
| Redis | Caches and queues for pricing and notifications |
| TimescaleDB | Position data for tracking |
| OpenSearch | The search index |

Calls between services use gRPC, as in the platform, while the public-facing endpoints are REST with JSON, so you can try them with any HTTP client.

Ask in the platform channel if a step here no longer works.
