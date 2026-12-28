# Runbook: partner rate-limit complaints

Partners such as carriers and booking agents reach Harbor through the partner-gateway service, which is run by the Integrations team. When a partner says their calls are being rejected, the cause is usually the rate limiter. This runbook helps support and on-call engineers answer those complaints consistently.

## What the limit is

The rate limit is 100 requests per minute per partner. It is counted per partner account across all of that partner's API keys, not per key, so adding keys does not raise the allowance.

## What partners see

Partners get HTTP 429 with a Retry-After header. The header contains the number of seconds to wait before sending again. Well-behaved clients honour it and back off. Clients that ignore it and keep retrying tend to stay throttled, which is the most common reason for a complaint that "we are blocked for a long time".

## Triage steps

1. Identify the partner and look up their request volume on the partner-gateway dashboard in Lighthouse.
2. Check the rate of 429 responses for that partner over the last hour. A short burst after a batch job is normal.
3. Confirm whether the partner is retrying immediately on 429. Share the Retry-After guidance with them if so.
4. Check whether a partner integration changed recently, such as a new polling loop that checks shipment status every second.
5. Suggest practical alternatives: subscribe to webhooks instead of polling, spread batch jobs over time, or cache responses.

## Requests for a higher limit

Limit increases need approval from the Integrations lead. Support should gather the business reason, the expected peak volume, and the endpoints involved, and pass them to the Integrations lead, Hassan Qureshi. Do not promise an increase to the partner before approval, and do not change limits by hand on the gateway.

## When the limiter itself misbehaves

If many partners are throttled at once while their traffic looks normal, suspect the limiter rather than the partners. Check the gateway's Redis-backed counters and recent deploys, and page the Integrations on-call if counts appear stuck.

## Communication tips

Be specific with partners: quote the limit, show the times of throttled requests, and explain the Retry-After header. Avoid sharing internal dashboards or screenshots.
