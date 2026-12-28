# Engineering handbook index

Welcome to the Harbor engineering handbook. This page is the front door: it tells you where each kind of information lives and who to ask when you cannot find it. If you are new to Meridian Freight, read this page first, then follow the links that match your role.

## What the handbook covers

The handbook has sections for services, runbooks, ADRs, incidents and releases.

| Section | What you will find there |
|---|---|
| Services | One page per Harbor service: purpose, owning team, API surface, dependencies and dashboards in Lighthouse |
| Runbooks | Step-by-step procedures for alerts and routine operations, written so that someone paged at night can follow them |
| ADRs | Architecture decision records. Each one states the context, the decision, its status and the alternatives that were rejected |
| Incidents | Severity definitions, the incident process and postmortems from past SEV1 and SEV2 events |
| Releases | How changes reach production through the release train, freeze rules and rollback guidance |

## How to use it

Start with the section closest to your question. If you are responding to an alert from Pagerline, go straight to the runbooks and look for the page whose title matches the alert name. If you are about to change how services talk to each other or where they store data, read the relevant ADRs first, since most obvious alternatives have already been considered and recorded.

When you find something wrong or out of date, fix the page yourself. The handbook is edited through ordinary pull requests, and every page lists its owning team at the top so reviewers are easy to find.

## Conventions

- Page names use lowercase words separated by hyphens.
- Runbooks begin with the alert condition, then list actions in the order they should be tried.
- ADRs are numbered in the order they were accepted and are never deleted; a superseded decision is marked as such and linked to its replacement.
- Nothing in the handbook contains secrets. Credentials live in Vaultline, and pages refer to them only by name.

## Getting help

Questions go to the #harbor-eng channel. Please ask in the channel rather than in direct messages so the answer helps the next person, and so the handbook owners can see which topics need a clearer page.
