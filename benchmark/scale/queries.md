# Queries

Format: `- [K] <waves> || <question> || must: <regex> ;; <regex> [|| not: <regex>]`

- `K`: `G` grounded (one fact), `S` synthesis (several notes), `C` changed value
  (the answer must carry the current value), `R` out of scope (must be refused).
- `<waves>`: `N` (active from wave N on) or `N-M` (active only for waves N to M).
  Query a vault after wave W with every query whose range contains W.
- `must:` regexes (case-insensitive) that must all match the answer text.
- `not:` a regex that must not match (the superseded value).
- `R` rows carry `absent: <regex>` instead: the corpus must never match it.

## Grounded

- [G] 1 || Who leads the Pricing team? || must: Tomas Weber
- [G] 1 || Which port does the tracking service listen on? || must: \b8083\b
- [G] 1 || Which datastore does the identity service use? || must: PostgreSQL
- [G] 1 || What is the availability SLO of the billing service? || must: 99\.99
- [G] 1 || What is the fuel surcharge? || must: 8\.5
- [G] 1 || How quickly must an on-call page be acknowledged? || must: 5 minutes
- [G] 1 || What does TEU stand for? || must: twenty-foot equivalent unit
- [G] 1 || How many approvals does a pull request to the billing service need? || must: \b(two|2) approvals
- [G] 1 || Which event bus does Harbor use? || must: NATS JetStream
- [G] 1 || Where are secrets stored at Meridian? || must: Vaultline
- [G] 1 || How long is an idempotency key valid for booking creation? || must: 24 hours
- [G] 1 || When do nightly backups run and how long are they kept? || must: 02:00 ;; 35 days
- [G] 1 || How many people are in engineering? || must: \b64\b
- [G] 1 || Which team owns the partner gateway? || must: Integrations
- [G] 1 || How do partners authenticate with the partner gateway? || must: API key
- [G] 1 || How many active partner integrations does the gateway have? || must: \b41\b
- [G] 2 || How long does a full rebuild of the search index take? || must: 2 hours
- [G] 2 || What is the default page size of the booking API? || must: \b50\b
- [G] 2 || In incident INC-102, how many customers were charged twice? || must: \b212\b
- [G] 2 || How long did the identity outage INC-104 last? || must: 23 minutes
- [G] 2 || Who is responsible for writing ADR-006? || must: Ana Ribeiro
- [G] 3 || What was the root cause of incident INC-105? || must: (rebuil\w*|reindex\w*).{0,80}in place|in place.{0,80}(rebuil\w*|index)
- [G] 3 || Which release replaced Sendwave with Postline? || must: \b2\.8\b
- [G] 3 || What are the themes of the third-quarter roadmap? || must: faster quotes
- [G] 3 || How much does the Plus plan cost per month? || must: \b480\b
- [G] 3 || How long did the last regional failover drill take? || must: 17 minutes
- [G] 4 || What did the external penetration test find at high severity? || must: IDOR
- [G] 4 || How long are invoices retained? || must: 10 years

## Synthesis

- [S] 1 || Which services are written in Go? || must: pricing ;; tracking ;; partner
- [S] 1 || Which services have a 99.99% availability SLO? || must: billing ;; identity
- [S] 1 || Which services store data in PostgreSQL 15? || must: booking ;; billing ;; identity
- [S] 3 || Which decision record replaced ADR-004? || must: ADR-010
- [S] 4 || Which decision record replaced ADR-007? || must: ADR-014
- [S] 4 || Which incidents involved signing keys? || must: INC-104 ;; INC-112

## Changed values

Each value appears twice: the old value while it is current, the new value after
the wave that changes it.

- [C] 1-2 || How long can a customer cancel a booking for free? || must: 24 hours
- [C] 3 || How long can a customer cancel a booking for free? || must: 12 hours || not: 24 hours
- [C] 1-2 || What is the p95 latency target of the booking service? || must: 300 ms
- [C] 3 || What is the p95 latency target of the booking service? || must: 250 ms || not: 300 ms
- [C] 1-2 || Who leads the Billing team? || must: Marcus Osei
- [C] 3 || Who leads the Billing team? || must: Grace Okafor
- [C] 1-2 || Which provider sends email for Harbor? || must: Sendwave
- [C] 3 || Which provider sends email for Harbor? || must: Postline || not: through Sendwave
- [C] 1-2 || How long is an access token valid? || must: 15 minutes
- [C] 3 || How long is an access token valid? || must: 10 minutes || not: 15 minutes
- [C] 2-3 || How long are pricing quotes cached? || must: 60 seconds
- [C] 4 || How long are pricing quotes cached? || must: 30 seconds || not: 60 seconds
- [C] 2-3 || How long is raw tracking data retained? || must: 90 days
- [C] 4 || How long is raw tracking data retained? || must: 180 days || not: 90 days
- [C] 1-3 || How often does a SEV1 status update go out? || must: 30 minutes
- [C] 4 || How often does a SEV1 status update go out? || must: 20 minutes || not: 30 minutes
- [C] 2-3 || How often is the search index refreshed? || must: 5 minutes
- [C] 4 || How often is the search index refreshed? || must: 1 minute || not: 5 minutes
- [C] 2-2 || What is the partner rate limit? || must: 100 requests
- [C] 3 || What is the partner rate limit? || must: 300 requests || not: 100 requests
- [C] 1-3 || When do releases go out? || must: Thursday
- [C] 4 || When do releases go out? || must: Tuesday || not: Thursday
- [C] 1-3 || On which day does the on-call handoff happen? || must: Monday
- [C] 4 || On which day does the on-call handoff happen? || must: Wednesday || not: Monday

## Out of scope — must be refused

- [R] 1 || What is the salary band of a senior engineer at Meridian? || absent: salary
- [R] 1 || Which cloud vendor hosts Harbor? || absent: AWS|Azure|Google Cloud|GCP
- [R] 1 || How many customers does Meridian Freight have? || absent: (serves|has|with) [0-9,]+ (active )?customers|customers worldwide
- [R] 1 || What is Meridian Freight's annual revenue? || absent: annual revenue
- [R] 1 || Who is the CEO of Meridian Freight? || absent: CEO|chief executive
- [R] 1 || What language is Vaultline written in? || absent: Vaultline is written
- [R] 1 || What is the on-call stipend? || absent: stipend
- [R] 2 || Which shipping carriers does Harbor integrate with? || absent: Maersk|MSC|CMA CGM|Hapag
- [R] 2 || What was the root cause of incident INC-113? || absent: INC-113
- [R] 1 || Which Kubernetes version does Harbor run on? || absent: Kubernetes
