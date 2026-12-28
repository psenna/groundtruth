# Team structure and ownership

This page describes how Harbor engineering is organized and which team owns which service. Use it to find the right people when something breaks, when you need a review, or when you want to propose a change to a service you do not work on.

## Overview

Engineering has 64 people in 8 teams, one per service. Each team owns its service end to end: design, code, deployment, on-call and the quality of its dashboards in Lighthouse. There is no separate operations group that takes over after release; the team that builds a service runs it.

Each service lives in a repository named harbor-<service>, so the booking service is in harbor-booking and the search service is in harbor-search. Shared code is kept apart from the services themselves, and ownership of a repository always matches ownership of the service.

## Teams and leads

| Team | Service | Lead |
|---|---|---|
| Bookings | booking | Ana Ribeiro |
| Pricing | pricing | Tomas Weber |
| Tracking | tracking | Priya Nair |
| Billing | billing | Marcus Osei |
| Messaging | notifications | Lucia Fernandes |
| Identity | identity | Jonas Eriksen |
| Discovery | search | Mei Tanaka |
| Integrations | partner-gateway | Hassan Qureshi |

## What ownership means

An owning team is responsible for the following:

- Keeping the service within its availability and latency targets.
- Reviewing and approving pull requests to its repository. Most repositories need one approval; billing and identity need two.
- Staffing its own on-call rotation and responding to pages.
- Writing and maintaining the service page and runbooks in the handbook.
- Answering questions from other teams that depend on the service.

## The Integrations team

The Integrations team owns partner-gateway and the partner onboarding process. That means it is the first contact for carriers and partners who connect to Harbor through the API, and it handles the technical steps of bringing a new partner live: credentials, sandbox access, test traffic and the final switch to production. If a partner reports a problem, the report goes to Integrations first, and Integrations pulls in the owning team of any other service involved.

## Working across teams

When a change needs work from another team, open a request in that team's channel and name the service in the title. Do not edit another team's repository without a review from one of its members, even for a small fix. For anything that crosses several services, such as a new event on Harbor Bus, agree the design in an ADR so the decision is recorded.

## Finding the right person

If you are unsure who owns something, check the service page in the handbook first. If that does not help, ask in #harbor-eng and mention the service name; a lead or a delegate will answer.
