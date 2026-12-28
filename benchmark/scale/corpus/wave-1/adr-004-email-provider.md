# ADR-004: Sendwave as the email provider

## Status

Status accepted.

## Context

Harbor sends transactional email to customers and partners: booking confirmations, schedule changes, invoices and account notices. The messaging team needed a provider that delivers reliably, reports bounces and complaints, and keeps customer data within the region where our customers expect it to stay. Running our own mail servers was ruled out, since deliverability work is a specialty that would distract the team.

## Decision

Email is sent through Sendwave. The notifications service is the only part of Harbor that talks to the provider; other services publish events and the notifications service turns them into messages. The provider credentials are held in Vaultline.

Sendwave was chosen for its EU data residency. Customer addresses and message content stay in the EU, which fits our commitments to customers and keeps the privacy review simple.

The contract renews every 12 months. The Messaging team reviews delivery quality, cost and support responsiveness ahead of each renewal and records the outcome, so staying with the provider is always a deliberate choice.

## Consequences

- Delivery metrics and bounce handling come from the provider and are surfaced in Lighthouse.
- The notifications service wraps the provider behind a small internal interface, so a change of provider would affect one service only.
- If the provider has an outage, queued messages are retried by the notifications service and nothing is lost.
