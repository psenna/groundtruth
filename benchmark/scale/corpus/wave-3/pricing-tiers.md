# Pricing tiers

This page explains the customer-facing plans for Harbor, what each plan is meant for, and how the plan relates to the per-shipment charges calculated by the pricing service. It is written for sales, support and engineers who need to explain a plan to a customer.

## Overview

Three plans: Basic, Plus and Enterprise.

The plan sets the monthly platform fee and the set of features a customer can use. It does not set the freight rate for an individual shipment; that comes from the quote at booking time and is calculated by the pricing service from the carrier rate, the route and the cargo size.

## Plan summary

| Plan | Intended for | Monthly fee | Notable features |
|---|---|---|---|
| Basic | Small shippers booking occasionally | Free of platform fee | Web app, email notifications, standard support |
| Plus | Mid-size shippers with a regular flow | 480 euros per month | API access, shipment reporting, priority support queue |
| Enterprise | Large shippers with many users and destinations | Negotiated per contract | Everything in Plus, plus the items below |

Plus costs 480 euros per month.

Enterprise includes a named account manager.

Enterprise customers also get single sign-on for their own users, volume reporting by destination and a review meeting each quarter. The contract fee depends on expected volume and is agreed by Sales.

## Charges that apply on every plan

Some charges do not depend on the plan:

- The fuel surcharge is 8.5% of the base rate. It is shown as its own line on the quote so the customer can see it.
- Cargo is measured in TEU (twenty-foot equivalent unit). A 40-foot container is 2 TEU.
- Idempotency keys for booking creation are valid for 24 hours, which matters to customers on Plus and Enterprise who create bookings through the API and retry on timeouts.

## Choosing and changing plans

A customer starts on Basic unless Sales has arranged otherwise. Moving from Basic to Plus is self-service from the account page and takes effect immediately for features, with the fee starting from the next billing date. Moving to Enterprise always goes through Sales because it involves a contract.

Downgrades take effect at the end of the current billing month. Features that depend on a higher plan, such as API access, stop working on that date, so support should remind customers to check their integrations first.

## Questions support often gets

**Does a higher plan reduce my freight rates?** No. Rates come from the quote. Larger customers may have negotiated carrier rates which are reflected in the quote, but that is a commercial arrangement, not a plan feature.

**Can I pay for Plus by card?** Plus is invoiced monthly. Customers who prefer card payment stay on Basic.

**Who do I contact if I am an Enterprise customer?** Your named account manager. Support can look up the name in the account record.

## Ownership

The Product group owns the plan definitions. Billing implements the fee collection. Any change to a plan price needs notice to customers in advance and a note in the release announcement.
