# Customer segments

This page describes how Product and Sales group Harbor customers. The segments are used in planning, in support prioritisation and when we decide who to invite to pilots. They are a working simplification: a customer belongs to one segment at a time, based on its booking behaviour over the last twelve months.

## The three segments

| Segment | Typical behaviour | How they book |
|---|---|---|
| Enterprise shippers | Regular, high-volume bookings, often several destinations | Web app and API, with a named contact on our side |
| Mid-size shippers | A steady flow of bookings from a small logistics team | Web app, occasionally API |
| Small shippers | Occasional shipments, often a single person booking | Web app only |

## What the numbers say

Enterprise shippers are 18% of customers and 52% of revenue.

That concentration shapes our priorities. A change that annoys a handful of enterprise accounts can matter more than one that confuses many small shippers, although the small shippers generate most of the support conversations because they are less familiar with freight terms such as TEU.

Small shippers pay by card. This means they never receive a monthly invoice, so features built around invoices, such as disputes or purchase-order references, do not reach them. It also means that failed card payments are their most common billing problem, and the wording of payment errors matters more for them than for any other group.

## Implications for product work

- Enterprise features such as account managers, API access and volume reporting are justified by revenue, not by customer count.
- Small-shipper features focus on clarity: fewer fields, plain wording, and visible cargo units.
- Mid-size shippers are the main source of upgrades; they are the group most likely to move to a higher plan once their volume grows.

## Using the segments

When writing a proposal, state which segment benefits and roughly how many customers that is. If a proposal helps one segment and could harm another, say so explicitly. The segment definitions are reviewed once a year by the Product group; teams should not create their own private segments in reports without checking whether these three are enough.
