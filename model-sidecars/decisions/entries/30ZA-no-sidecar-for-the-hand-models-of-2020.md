# 30ZA — No sidecar is made for the hand models of 2020

**Status:** accepted, 2026-12-26 (user: item 1; PR: pending). On 2026-12-26 the user accepted item 2, which a session chose (user: "Otherwise yes to R1-6", to the question "R6 - Version and scope details. This covers refusing files from older test versions with a clear error, and which Google file and size the hand models come from (`hand_landmarker.task`, full size, with its own image scaling). Do you accept these?"; the question lists item 2 of this entry; PR: pending). It stays accepted: no absorb document states item 1, which is a decision on two sidecars that are not made.

## Decision

This entry supersedes [ADR-59Y4](59Y4-input-range-of-the-palm-detector.md) in full. The rule
of ADR-59Y4 does not apply while its exporter is out of scope: the user said "for now".

1. The user said "completely drop the Qualcomm exporter for now", and answered "71 agree." to
   this question: "Q71: remove the spec features that only the 2020 hand models needed." Thus
   no sidecar is made for the palm detector and the hand model of the hand graph of MediaPipe
   of 2020, which Qualcomm-Exporter converts. The rule of ADR-59Y4 on the input range of that
   palm detector has no sidecar.
2. To confirm: the sidecar of each hand model of the scope list
   ([ADR-RJ1Y](RJ1Y-the-hand-models-of-mediapipe-exporter-join-the-scope-list.md)) takes its
   normalization from the hand landmarker of MediaPipe 1.2.2. Its intake gives the values and
   their source.

## Reason

- ADR-59Y4 decided one value of one sidecar. That sidecar is not made.
- The palm detector of 1.2.2 is another file with another input range. The answer of the user
  to the question of ADR-59Y4 named the graph of 2020 and does not apply to it.

## Evidence

- Secondary: the comparison script of MediaPipe-Exporter-v2 ADR-JFX7 divides the input of the
  two models by 255 (commit `78e0584a04b9dddda9041de3d9e81dd182f687ca` of its branch `v2`, which
  is local). This session read the script and did not run it. No primary source of the range
  was read: the graph of 1.2.2 takes it from the metadata of the model file.

## Consequences

- The list of the steps of the graph of 2020 that the sidecar steps do not have leaves the
  open work. It compared a sidecar that is not made.

## Open work

- The user confirms item 2 ([Points that wait for the user](../open-work.md#points-that-wait-for-the-user)).
