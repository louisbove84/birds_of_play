# Did the same bird return?

[Session handoff](README.md) · [Capture and recovery](capture.md)

## One visit, two tracks

Imagine a second cardinal landing while the first is still eating. The feeder stays occupied, so there is **one visit**. Following each bird gives **two tracks**. If the feeder clears and a cardinal comes back, that starts another visit. Its species alone cannot tell us which bird returned.

The [counting rules](../PLAN.md#how-we-count-visits) and [identifier guide](../DATA.md#tracking-identifiers) keep these questions separate. A track can end when the view is blocked. Leave identity unknown until there is independent evidence.

## Why compare whole images before parts?

[PR #8](https://github.com/louisbove84/birds_of_play/pull/8) explores a reusable way to compare individuals. Its [matching design](https://github.com/louisbove84/birds_of_play/blob/34b632eda013c30dc9d0722176ff95f8417f6994/ARCHITECTURE.md#user-content-re-identification) starts with a frozen DINOv2 Small encoder.

1. Rank verified individuals by overall appearance. Keep up to five distinct candidates.
2. Check whether matching local markings improves that ranking. The same encoder provides patches, so this comparison needs no named body parts.
3. Leave close or conflicting matches unknown. A reviewer needs [independent evidence](https://github.com/louisbove84/birds_of_play/blob/34b632eda013c30dc9d0722176ff95f8417f6994/DATA.md#identity-evidence) to confirm a return.

DINOv3 is a proposed comparison. Rebuild the reference gallery for each encoder and compare the same visits at the same false-match limit. The [worked numbers](https://github.com/louisbove84/birds_of_play/blob/34b632eda013c30dc9d0722176ff95f8417f6994/ARCHITECTURE.md#user-content-worked-example) are illustrative.

## What would make the result useful?

A convincing test needs known individuals returning on separate visits and newcomers absent from the gallery. Without verified bird identities, we can show visually similar photos but cannot measure recognition accuracy.

Cattle with known identities could help test the method. Vessels could test whether it transfers. Neither example establishes demand for a product or expands the [indoor MVP](../PLAN.md#indoor-mvp). Before pursuing another application, identify who would act on a match and what they would do differently.
