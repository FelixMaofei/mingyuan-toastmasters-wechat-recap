# Photo Workflow

## Principle

A photo is evidence, a gift of being seen, and an editorial placement choice—not decoration or a coverage quota. Inventory first, identify from context second, select for the article timeline and dignified portrayal third, and edit only copies.

## 1. Preserve Originals

- Keep the raw photo directory unchanged.
- Run `build_photo_manifest.py` against the raw directory and write analysis to the issue package.
- Copy selected images into `03-图片处理/upload-ready/` before cropping, blurring, compressing, or renaming.
- Retain the manifest's SHA-256 so an edited copy cannot be confused with its source.

The inventory script records file data, dimensions, hashes, and capture-time clues. It never performs face recognition or assigns names.

## 2. Read the Contact Sheet as a Sequence

Use the sheet to find clusters and transitions:

- room/setup and opening;
- speaker at screen or stage;
- interaction or exercise;
- evaluator/feedback moment;
- award, welcome, or closing.

Timestamps and adjacent frames can support sequence but do not prove identity. A filename timestamp may be the save/export time rather than the camera capture time; retain its source label.

## 3. Map Identity from Evidence

For each selected or candidate photo, record:

```text
photo_id | observed action | screen text | time/sequence | candidate role/person | evidence | confidence | public label
```

Use explicit corrections, actual-segment screen text, direct transcript naming, and consistent action/sequence. Do not name someone from facial similarity, clothing alone, or an old candidate map. If confidence is medium, use a role label. If low or conflicting, omit the name or the image.

Distinguish “the person in the image is X” from “this image belongs to the segment where X was scheduled.” Only the first supports a named caption.

## 4. Give Every Selected Image a Job

Default to 5–8 non-redundant images for a normal article. Useful jobs include:

- establish the room and meeting theme;
- show the room, opening, or role setup;
- support a quoted or paraphrased example;
- show feedback, participation, or a concrete response;
- show welcome/contribution/closing honestly.

Reject near-duplicates, weak screenshots, decorative images that interrupt reading flow, and images that require a long disclaimer to be safe.

Do not force one photo per person, one photo per paragraph, or equal visual coverage. If the only available image of a contributor is awkward, unflattering, embarrassing, privacy-risky, or visually weak, see the person properly in the writing and choose a stronger image for the article. Fewer dignified images are better than comprehensive but hurtful coverage.

Captions should say only what the evidence proves. “Award photo” is safer than “all participants” when not everyone is present. Avoid emotional mind-reading such as “overcame fear” unless the person said so.

Before editing, write `image-treatment-plan.tsv` for every selected image. The plan must connect:

```text
source photo → timeline placement/evidence job → privacy/presentation risk → exact edit → upload-ready output → body/cover use
```

This prevents “looks good” edits from drifting away from the article's evidence and makes later revisions reproducible.

## 5. Privacy and Presentation Review

Inspect every chosen image at full resolution for:

- QR codes, attendee lists, meeting IDs, phone numbers, email, chat, calendar, or internal documents;
- browser tabs/address bars, system notifications, filenames, and desktop icons;
- identifiable visitors or children without appropriate public-use permission;
- vulnerable moments, closed eyes, unflattering expressions, or embarrassing context;
- mid-blink or distorted speech frames, awkward posture, strained facial expressions, poor crops, or a moment the person would reasonably dislike seeing in a public article;
- cropped limbs, half faces, residual bystanders, and distracting table clutter;
- repeated screens or projected content whose reuse rights are unclear.

Crop or blur only an upload-ready copy. If the privacy edit damages the meaning of the image, choose another image.

Before final selection, apply the gift test: “If this person receives the article, will this image feel like respectful recognition?” If not, reject it. Never repair an ugly portrait with generative face changes; select another real frame instead.

### Reproducible edit rules

- Prefer crop, blur, scale, and compression over filters or generative retouching.
- Keep documentary color and texture unless a correction is necessary for legibility.
- Write exact crop/blur coordinates into a script when the edit is non-trivial.
- Common legitimate removals include QR codes, chat sidebars, attendee data, browser chrome, local paths, notifications, the Dock, excessive ceiling/table clutter, and residual bystanders.
- Inspect the processed file at full resolution. A thumbnail can hide readable private text or a poor crop.
- Record the source and output hashes when practical; never let an upload-ready filename masquerade as the original.
- After layout, confirm that every processed image still performs its placement/evidence job at 390px mobile width.

## 6. Cover Selection

The cover should carry the article's promise and still work at 2.35:1 and 1:1. Prefer a clean, energetic real scene with enough safe crop room. Do not choose a technically beautiful image that misrepresents the article's subject.

Before handoff, record both crop intentions, confirm no important face/text is cut off, and ensure the cover's people and moment are publicly safe. When one source image must support both ratios, keep a compliant cover-source copy and record normalized crop coordinates for `2.35:1` and `1:1`; do not assume the platform's center crop will reproduce a separately designed square preview.

## 7. Upload Boundary

Local photo preparation does not authorize network upload. Body-image and permanent-cover uploads are external writes handled by `$wechat-draft-delivery` only after explicit draft-delivery approval.
