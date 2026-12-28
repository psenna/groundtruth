# Developer onboarding checklist

Welcome to Meridian Freight. This checklist covers what a new engineer does in the first two weeks. Your manager and your onboarding buddy will help with any step; ask early and often.

## Before you start

Your manager makes sure a laptop is ordered and accounts are requested. You should not need to do anything before your first morning.

## Day 1

- Laptop and accounts are ready on day 1; production access is requested only after week 2.

On the first day you will:

1. Sign in to the laptop and set up multi-factor authentication.
2. Join your team's channel and the general engineering channel.
3. Meet your manager and your onboarding buddy.
4. Get access to the source repositories, Assembly and Lighthouse.
5. Read the platform overview and the glossary of freight terms.

## Your buddy

- Every new engineer is assigned an onboarding buddy for 4 weeks.

Your buddy is a teammate who answers practical questions, pairs with you on early work and introduces you to people. They are not your reviewer of record, so feel free to ask the questions you think are obvious.

## First pull request

- The first pull request should be merged within the first 5 working days.

It can be small, such as a documentation fix or a minor cleanup. The goal is to walk through the whole path: branch, review, Assembly checks, merge. Follow the git workflow page for branch names and review rules.

## Week 1 and 2

- Set up the local environment following the local setup page.
- Read your team's service overview and runbooks.
- Attend your team's regular meetings.
- Look at the Lighthouse boards for your service.

## On-call

- New engineers shadow one on-call shift before joining the rotation.

During the shadow shift you follow the on-call engineer, read the pages as they arrive and see how they are handled. Pages are acknowledged within 5 minutes, and handoff happens at 10:00 UTC.

## Production access

Access to production needs a ticket and expires after 8 hours. As noted above, you request it only after week 2, once you understand the systems.

## Who to ask

- Your manager: priorities, expectations and anything about your role.
- Your buddy: day-to-day questions and introductions.
- The platform channel: tooling, access and environment problems.

## End of week 2

By the end of the second week you should have a working local environment, a merged first pull request, a view of your team's dashboards and a plan with your manager for the weeks ahead. Share what was confusing in this checklist so it can be improved.

## Tools you will use

| Tool | What it is for |
|---|---|
| Assembly | Building, testing and releasing code |
| Lighthouse | Dashboards and logs for every service |
| Pagerline | Paging for on-call engineers |
| Vaultline | Storing secrets; nobody keeps secrets in repositories |

Take a short tour of each in your first week. Your buddy can show you the boards your team looks at most often.

If you get stuck, ask your buddy before spending long on it.
