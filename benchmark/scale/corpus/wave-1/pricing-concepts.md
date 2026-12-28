# Pricing concepts

This page explains how a Harbor quote is built, so that sales, support and engineers read a price breakdown the same way. The calculation itself is done by the pricing service.

## The shape of a quote

- A quote is a base rate plus surcharges.

The base rate comes from the rate table for the lane, meaning the pair of origin and destination ports, and depends on the container type and the quantity. Quantities are in TEU, where a 40-foot container is 2 TEU.

## Surcharges

- The fuel surcharge is 8.5% of the base rate.

It is added to every quote, and the breakdown shows it as a separate line so customers can see it.

- The peak-season surcharge is a flat 120 euros per TEU from 1 October to 15 December.

Unlike the fuel surcharge, it does not depend on the base rate. It applies only to shipments within those dates.

## Worked example

Take a lane with a base rate of 1,000 euros for the shipment. The fuel surcharge is 8.5% of that, which is 85 euros. Outside the peak season the quote is 1,085 euros. During the peak season, a shipment of 2 TEU adds 240 euros, giving 1,325 euros.

## Reading a breakdown

Every quote shows the base rate, then each surcharge on its own line, then the total. If a customer disputes a total, compare the lines against the rate table active on the quote date.

## Who owns what

The commercial team owns the rate tables and the surcharge policy. The Pricing team owns the service that applies them. If a number looks wrong, first decide whether the rule or the calculation is at fault, then contact the right group.
