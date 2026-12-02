# Z6JT — One standard parity image set for all exporters, from CC BY images of COCO val2017

**Status:** accepted, 2026-12-02 (user: "I want to define a standard set of images to use for all exporters, using appropriately licensed COCO ones until we can get a dedicated FreeMoCap created set").

## Decision

1. **One set.** [`parity-images.yaml`](../../model-sidecars/model-addition-workflow/parity-images.yaml)
   is the standard parity image set. Each exporter uses it, for each model role. A top-down pose
   model takes its person boxes from the COCO annotation file that the list names.
2. **Licence.** The set holds only images of COCO val2017 with the licence CC BY 2.0. The list
   gives the licence and, for each image, its Flickr address as the attribution.
3. **No other dataset image.** An exporter runs each image of the set and no other dataset image.
   For a branch that no image of the set reaches, it makes an image from images of the set
   ([Parity](../../model-sidecars/model-addition-workflow/parity.md#parity) step 2). When also no
   made image reaches the branch, a new image of the set needs a decision entry.
4. **The pick.** [`z6jt_parity_image_set.py`](../scripts/z6jt_parity_image_set.py) picks the
   images. It goes through its cases in order. When an image that it already picked meets a case,
   the case names that image. If not, it picks the image with the lowest ID in the pool that meets
   the case. The list gives the cases of each image.
5. **Use.** The set is for the parity run and its reference files. It is not the data of a
   score-map fit or of an accuracy report.
6. **Stop-gap.** Each image keeps `stop_gap: true`. A set of frames that freemocap records
   replaces the list as a new version of the file. The format of a manifest does not change.

This replaces one rule of step 2 of Parity: "Choose the test images". The branch rule of that step
stays.

## Reason

- The licence of each image is then checked one time, not by each exporter. Of the 20 images of
  the old lists of OpenMMLab-Exporter, 11 have a licence with no commercial use, and 5 of these
  also permit no derivative. A made image is a derivative.
- CC BY has no condition other than attribution. CC BY-SA puts a condition on a made image.
- The results of two exporters are on the same images.
- A list from a script can be made again and checked. Each image has its reason.

## Consequences

- An exporter cannot pick a photo for a branch. It makes an image or asks for a new image of the
  set.
- The parity results of an exporter that used other images are not on this set. A new bundle
  version gives the new run.

## Evidence

- The script ran on 2026-12-02 on the file `person_keypoints_val2017.json` of COCO 2017 (version
  1.0) and the image files of val2017, with opencv-contrib-python of the group `specs`.
  - The pool: 857 of 5,000 images have the licence "Attribution License".
  - The result: 13 images for 22 cases.
  - A case "14 or more persons" had no image in the pool. It is not in the script.
- The licence counts of val2017, from the same file: 1,431 CC BY-NC-SA, 1,414 CC BY-NC-ND, 857
  CC BY, 630 CC BY-NC, 417 CC BY-SA, 246 CC BY-ND, 5 with no known restriction.

## Alternatives rejected

- **Each exporter picks its images** (the rule before). Each exporter must then check each
  licence.
- **The image lists of the old OpenMMLab-Exporter.** They hold images with the licences NC and ND.
- **CC BY and CC BY-SA.** 417 more images, with a share-alike condition on each made image. The
  CC BY pool gave an image for each case that stays.
- **A list picked by hand.** A reader cannot make it again.

## Open work

See [open-work.md](../open-work.md).
