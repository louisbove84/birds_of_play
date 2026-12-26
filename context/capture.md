# Why capture comes first

[Session handoff](README.md) · [Visits and identity](identity.md)

## Why keep an empty burst?

A bird can sit still while branches move. A motion trigger can miss the bird and save the branches. Starting with a timer gives us examples of both and a way to count missed arrivals against independent observations.

The [indoor plan](../PLAN.md#indoor-mvp) keeps capture independent of inference and Wi-Fi. If empty bursts consume too much storage, [compare filtering with the timer](https://github.com/louisbove84/birds_of_play/issues/6) using both writes avoided and extra arrivals missed.

## What counts as a successful save?

One `event_id` identifies one burst. The [storage design](../ARCHITECTURE.md#2-local-storage) writes the JPEGs first and publishes the manifest last. After a restart, [validate the record](../DATA.md#validate-the-record) and reopen every listed photo. A missing file leaves the burst incomplete. An empty feeder is a valid image.

## Can two events mean one visit?

Yes. The [replay example](../DATA.md#worked-example) has two motion intervals separated by a gap. A motionless bird could have stayed through the gap. Only observations of the feeder can resolve that question. See [how visits are counted](identity.md#one-visit-two-tracks).
