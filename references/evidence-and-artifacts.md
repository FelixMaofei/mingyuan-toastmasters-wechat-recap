# Evidence and Artifact Rules

## Separate Four Kinds of Truth

Keep these categories distinct in the working files:

1. **Current correction:** Felix explicitly corrects a name, role, sequence, or interpretation for this issue.
2. **Observed actual evidence:** transcript wording, direct address, screen text captured during the segment, photo action, timestamp, or another source showing what happened.
3. **Planned evidence:** agenda, role relay, run deck, calendar, or script describing what was intended.
4. **Inference:** a conclusion based on timing, clothing, sequence, or context rather than explicit identification.

Never turn planned evidence or inference into observed fact without marking the gap.

## Resolve Evidence by Claim Type

There is no single ranking that works for every claim.

### Person identity

Use this order:

1. Felix's current explicit correction;
2. direct self-identification, direct address, or a visible name/title card from the actual segment;
3. multiple independent sources agreeing on the same person and role;
4. formal agenda/run-deck role assignment, if actual attendance is separately supported;
5. timestamp, sequence, action, clothing, or appearance inference.

Never use level 5 alone to publish a name. A photo filename and facial resemblance are not identity evidence.

### Zero-tolerance identity gate

Names and person-role mappings are a public-trust boundary. A wrong member name, role, quotation owner, speech title, award, or named photo is a blocking error, even when the rest of the article is strong.

Before drafting:

1. freeze the current issue's canonical public name, aliases/ASR variants, actual roles, speech titles, and photo labels in the factual layer;
2. do not copy a historical name or role into the current issue merely because it appeared in an old recap;
3. if identity remains below `high`, use a role or anonymous wording, omit the claim, or ask Felix one blocking question.

After any correction, search every public surface—not only the article—for stale forms: title, digest, captions, alt text, cover text, filenames, HTML, image metadata when relevant, and draft payloads. One corrected paragraph does not make the package safe if an old name survives elsewhere.

### Actual sequence and role execution

Use transcript order, photo timestamps/actions, on-screen actual segment content, and Felix's correction before planned agenda order. A run deck proves intended structure, not that each page or role happened.

### Quotations and specific advice

- A direct quote requires traceable transcript wording. Preserve meaning and mark minor cleanup; do not fabricate polished speech.
- Paraphrase when wording is uncertain, and cite the source in the ledger.
- Text visible only in slides/courseware is “the slide suggested” or “the courseware listed,” not “the speaker said,” unless speech evidence confirms it.

### Historical posts

Use old public articles only for voice, recurring brand language, and audience context. They do not prove a fact about the current meeting.

## Conflict Handling

For every conflict:

1. write both versions in `meeting-facts.md` or `unresolved.md`;
2. name each source and whether it is planned, observed, corrected, or inferred;
3. choose the public wording that the strongest relevant evidence supports;
4. note the discarded version and why;
5. ask Felix only if the unresolved difference materially changes public identity, privacy, core facts, or the explicitly requested feature angle.

Do not silently average conflicting sources.

## Confidence and Public Naming

Use these values in `person-map.tsv` and photo mapping:

- `high`: direct correction/identification or two strong independent sources agree. A public name may be used if privacy is also safe.
- `medium`: role and timing align but direct identification is missing. Use role-based or anonymous wording.
- `low`: appearance, weak timing, or a single ambiguous clue. Do not publish the identity.
- `conflict`: credible sources disagree. Resolve or anonymize.

Identity confidence and permission are separate. A correctly identified visitor may still need anonymization.

## Per-Issue Artifact Contract

```text
00-输入清单/
  source-manifest.json
  user-corrections.md
01-原始资料/
  transcript-links.md
  transcript-exports/
  agenda-and-ppt/
02-事实与选题/
  meeting-facts.md
  person-map.tsv
  actual-run-of-show.tsv
  source-ledger.tsv
  unresolved.md
  structure-plan.md
03-图片处理/
  <issue>-photo-manifest.json
  <issue>-photo-manifest.tsv
  <issue>-photo-contact-sheet.jpg
  photo-person-map.md
  photo-selection.tsv
  image-treatment-plan.tsv
  privacy-checklist.md
  upload-ready/
04-文章/
  draft-v1.md
  critic-report.md
  final.md
  layout-input.md
05-排版输出/
  layout-brief.md
  layout-qa.md
  upload-map.pending.json
06-公众号草稿/
release-config.json
workflow-state.json
QA.md
HANDOFF.md
```

Keep real transcript exports and meeting photos in the issue package, not in the reusable skill.

## Required Schemas

### `source-manifest.json`

Each source entry should contain:

- `source_id`
- `type`: correction, transcript, agenda, run_deck, role_relay, photo_dir, historical_article, or other
- `location`: URL or local path
- `availability`: available, unread, missing, partial, or inaccessible. Use `unread` when a source location is known but its content has deliberately not been inspected.
- `evidence_scope`: what this source can and cannot establish
- `sha256`: for a stable local file when practical
- `notes`

### `person-map.tsv`

```text
canonical_name	aliases	speaker_id	roles	evidence	confidence	public_name	privacy_status	notes
```

Do not put a name in `public_name` unless confidence and privacy both permit it.

### `actual-run-of-show.tsv`

```text
actual_order	planned_order	segment	person_or_role	title_or_prompt	actual_evidence	confidence	notes
```

Leave `actual_order` blank when execution is not proven.

### `source-ledger.tsv`

```text
claim_id	article_claim	source_id	location_or_time	evidence_or_quote	confidence	public_safe	notes
```

Every direct quote, named action, role, numerical detail, and causal claim actually used in public copy needs an entry. A routine recap does not need a central causal claim.

### `photo-selection.tsv`

```text
order	photo_id	placement_job	people_public_label	evidence	privacy_edits	caption	status
```

Use `status` values such as `selected`, `backup`, `reject`, or `needs_confirmation`.

### `image-treatment-plan.tsv`

```text
photo_id	source_path	placement_job	privacy_risk	edit_action	output_path	cover_use	status	notes
```

`placement_job` records which timeline point, sharing, feedback moment, or closing scene the image helps the reader see. Older packages may retain the column name `narrative_job`; treat it as the same compatibility field, not as a requirement to serve a central story. Record the exact crop, blur, compression, or exclusion decision before editing. `cover_use` should state `none`, `2.35:1`, `1:1`, or `both`. Preserve a processing script when edits involve coordinates or multiple variants.

### `layout-brief.md`

Record:

- the editorial/visual concept and why it fits this issue;
- color roles and approximate weight, not merely a palette list;
- typography, spacing, photo treatment, and component limits;
- the opening, dense-section, people-section, and ending strategy;
- visual anti-patterns to avoid;
- Felix's approval status and any quality ceiling still acknowledged.

### `layout-qa.md`

Record visible-text counts, HTML validation, compact character budget when relevant, desktop/mobile viewport checks, inspected article sections, image-load count, and remaining aesthetic or platform risks. HTML compliance and visual quality must be separate lines.

## Incremental Reuse

`workflow-state.json` tracks stage status and optional source hashes. On a later edit:

- a copy or punctuation change normally reruns editorial/public QA and downstream layout;
- a name correction reruns person map, source ledger, captions, article, privacy QA, and all downstream outputs;
- a changed transcript reruns facts and every downstream stage;
- a changed photo selection reruns privacy, image processing, layout, and draft delivery.
- a changed approved layout direction reruns the real-content samples, full layout, visual QA, compaction, and draft delivery, but not the frozen copy unless visible text changes.

Never reuse a remote draft or image mapping merely because filenames match; compare the package state and content fingerprints.
