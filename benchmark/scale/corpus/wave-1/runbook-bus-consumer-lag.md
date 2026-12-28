# Runbook: Harbor Bus consumer lag

Harbor Bus is the event backbone of the platform, built on NATS JetStream. A consumer is a service component that reads events from a stream. When consumers fall behind, other services see stale data: tracking positions arrive late, notifications are delayed, and booking states can look out of date. This runbook explains what to do.

## Alert

Alert fires when lag exceeds 10000 messages for 10 minutes. The page goes to the on-call engineer of the team that owns the consumer. If the owner is not clear, the platform on-call takes it first and then hands it over.

## Diagnose

1. Open the Harbor Bus dashboard in Lighthouse and find the consumer that is behind. Note its lag, its processing rate and when the lag began.
2. Compare the incoming message rate with the processing rate. A sudden jump in incoming messages suggests a busy period or a replay; a drop in processing rate suggests a problem in the consumer.
3. Look at the consumer's logs for repeated errors, slow calls to a database or a dependency, or restarts.
4. Check whether a recent release of the consuming service coincides with the start of the lag. If so, consider a rollback first.

## Scale the consumers

If the consumer is healthy but simply overloaded, add capacity. Scale consumers with `harborctl bus scale <consumer> <n>`, where <consumer> is the consumer name and <n> is the number of instances. Increase in modest steps, wait a few minutes and watch the lag graph before going further. Remember that the datastore behind the consumer must be able to handle the extra load, so check its connection usage as well.

## Poison messages

If one message keeps failing, it can block progress or cause repeated retries. A dead-letter stream called harbor.dlq collects messages that fail 5 times. Messages in the dead-letter stream are not lost, and they do not block the main stream any more. Once the consumer is working again, inspect the dead-letter messages, find out why they failed, fix the cause and have the owning team replay them.

## Recovery

The alert clears once lag stays below the threshold. After that, scale back to the usual number of instances, record what happened in the handoff notes and open a ticket if the capacity needs permanent adjustment. Remember that messages are retained on the bus for 7 days, which is the limit for any replay.
