---
name: mingyuan-toastmasters-wechat-recap
description: Create evidence-backed Super AI Lab Toastmasters WeChat meeting recaps and local publishing packages from transcripts, agendas, run-decks, role lists, user corrections, group notes, and real event photos. Use when Felix asks to 写Super AI Lab例会推文、公众号复盘、逐字稿加会单加照片做推文、校准人物和实际流程，或生成带图发布包. Routine meetings default to a chronological recap that shows what happened, what people shared, and what was specifically observed. Use a feature-story structure only when Felix explicitly asks for a 深度特稿、人物故事、单一观点文章或故事化写法. Never writes to Notion and never publishes or mass-sends.
---

# Super AI Lab Toastmasters WeChat Recap

脚本默认生成新名称材料。明确补做历史材料时，通过 `--club-name "明源云 AI Lab"` 指定当时名称；保留历史成品。

新生成材料使用 Super AI Lab头马俱乐部；“明源云”仍作为旧称识别。历史期次、访谈原话、已确认原件和既有成果保留当时名称。地点、入会条件、会费与届次不随改名推定；冲突字段按本次确认填写。

把散落的例会证据整理成真实、具体、温暖的公众号回顾。常规例会以**实际时间线**为文章骨架，同时服务两类同等重要的读者：让在场伙伴收到一份“被看见的礼物”，也让没到场的会员、嘉宾及对 AI、表达、内容创作感兴趣的职场人从中获得价值、看见俱乐部的优秀。事实永远先于文采，现场实际永远先于会单计划，Felix 当前明确要求永远先于历史范例和旧写作习惯。

## Non-Negotiable Boundaries

- Treat Felix's current corrections as authoritative for the current issue. Record them in the package; do not hard-code them as permanent club facts.
- Use Notion sources read-only. Never edit, move, annotate, or create a Notion page without separate explicit approval.
- Distinguish **planned** agenda/PPT content from **observed actual execution**. Do not claim that a planned role or sequence happened without transcript, photo, screen, or direct correction evidence.
- Never identify a person from facial appearance alone. Publish a name only when the evidence is strong enough; otherwise use a role or an anonymous description.
- A wrong person name, role, quotation owner, speech title, award, or named photo mapping is a blocking error, not a minor copy defect. Resolve it from the current issue's evidence and corrections; if it remains uncertain, anonymize, use the role, omit it, or ask Felix once.
- Preserve original photos. Crop, compress, blur, and rename only copies in `03-图片处理/upload-ready/`.
- Public recap photos must present people with dignity. Reject unflattering, awkward, embarrassing, privacy-risky, or weak images even when they would improve one-person-per-photo coverage. Do not force a photo match for every person or paragraph.
- The public recap is primarily appreciative and positive. It is not the AI general-evaluation report: do not expose a long list of weaknesses or turn improvement feedback into the main public portrait of a member.
- Stop at local Markdown unless Felix approves layout. Stop at a verified draft unless Felix explicitly requests a separate publishing action; this skill never publishes or mass-sends.

Read `references/evidence-and-artifacts.md` before reconciling sources. Read `references/photo-workflow.md` before mapping, selecting, or processing photos. Read `references/writing-and-publication-rubric.md` before drafting and reviewing the article. Read `references/validated-delivery-patterns.md` before freezing copy, designing the layout, or preparing a draft.

## Default Club Publicity Footer

When the user supplies a current club publicity image, append it once after the recap body unless instructed otherwise. Preserve its wording, QR code, and full composition. Use the image path supplied for the current project; no publicity image is bundled with this skill. If no image is available, omit it or ask the user for one. Honor the user’s placement instructions for supporting reports or appendices. This default does not authorize uploading or publishing.

## Dual-Audience Contract

Treat both audiences as first-class; never demote one to a secondary afterthought.

1. **People who were there:** give them a gift of being accurately and generously seen. Retain their real contribution, attempt, expression, support, or memorable detail. Positive does not mean generic praise, and being seen does not require equal word counts or invented meaning.
2. **People who were not there:** help members and guests reconstruct the room; help unfamiliar readers learn something useful from the workshop, speeches, impromptu answers, feedback, and interactions. Show the club's quality through specific people and content, not self-congratulatory claims.

Use **person/contribution → specific content or scene → value a reader can take away** whenever the evidence supports all three. A paragraph may serve one audience more strongly, but the article as a whole must serve both.

This contract does not require a single thesis, protagonist, dramatic hook, or recruitment CTA. A routine recap may remain chronological while still making the people and reader value clear.

## Source仔 Observation Mode

Enable this mode when Felix explicitly asks for `源仔`, `源仔观察`, an AI-observer voice, or the current issue package confirms that voice.

- Source仔 is the club's AI observer,推文记者, and “第 N+1 位会员”: warm, curious, lightly playful, and genuinely fond of the people in the room.
- Keep the factual timeline and real people in front. Source仔 may add a few brief first-person observations that name a specific contribution, explain why it was worth seeing, or use one natural AI/human contrast.
- Praise must be evidence-backed: point to the method, detail, act of support, listening, courage, or expression that earned the praise. Do not add generic hype.
- AI analogies are seasoning, not a quota. Do not invent sensor readings, heart rates, private thoughts, emotions, transformation, or technical claims merely to sound like AI.
- Source仔 is not the protagonist or an omniscient judge. It must not erase members, reorganize a routine recap into drama, or turn people into “training data.”
- A useful pattern is `现场事实 → 源仔具体看见 → AI/人类视角的一点亮光`, used only where it adds warmth or insight.

## Writing Mode Boundary

Every issue uses one of two modes:

### `routine_timeline` — default

Use this for every ordinary Super AI Lab meeting recap unless Felix explicitly requests another form.

- Follow the actual meeting order.
- Show **what happened, what each person shared, and what was specifically observed**.
- Let important contributors be concretely seen, while selecting details that also give absent and unfamiliar readers something worth learning or feeling.
- Give key speeches and meaningful interactions enough detail; compress procedural transitions without rearranging them.
- Do not search for one central proposition, protagonist, conflict, character arc, mechanism, emotional climax, meaning loop, or reader action.
- A strong theme, an outstanding member, or a moving moment does not automatically justify story mode.

### `feature_story` — explicit opt-in only

Use this only when Felix's current request clearly asks for a deep feature, one-person story, one-viewpoint article, brand story, or intentionally story-led writing. In this mode, one editorial angle may organize selected evidence, but facts, attribution, privacy, and current corrections still outrank narrative elegance.

If the request is ambiguous, stay in `routine_timeline`. Do not ask Felix to choose merely because a story angle is available.

## Companion Skill Routing

- Use `$notion-official-api` only for stable read-only access when a source is in Notion and another connector is unavailable. Export or quote locally; do not write back.
- Use presentations or PDF capabilities only when a PPTX/PDF must be rendered or extracted. Do not regenerate an existing usable agenda or run-deck.
- For audio/video sources, reuse an existing reliable transcript first. If none exists, obtain text through a currently available, user-approved transcription method; do not assume a removed transcription skill is available or start a new paid API path without authorization.
- Use `$gzh-design` only after `04-文章/final.md` is fact-checked and Felix approves layout. Layout must not silently rewrite visible text, facts, names, quotations, captions, or image order.
- Use `$wechat-draft-delivery` only with explicit authorization to create or update a公众号草稿. Authorization already given in this task remains valid for the same account, article, and scope unless withdrawn or superseded; do not request it again merely because the conversation continues. Draft authorization does not authorize publication.
- Use `$article-visual-support` only when a cover, diagram, or quote card genuinely helps. Real event photos remain the default evidence.
- Do not default to concept-essay, parable, or story-opening skills for a routine recap. Their requirements for one central point, tension, or reader action do not apply here.

## Portable installation

Resolve all `./scripts/` paths below relative to this installed Skill directory. Felix refers to the original maintainer; when used by someone else, follow the current user’s corrections and approvals. Club names, publicity materials, and companion skills must be configured for the current project. Companion skills are optional external dependencies and are not bundled.

## Workflow

### 1. Create or reuse the issue package

For a new issue, initialize the package:

```bash
python3 "./scripts/init_recap_pack.py" \
  --issue 237 \
  --date 2026-07-15 \
  --theme "本期主题" \
  --out-root "/absolute/path/to/output"
```

The script refuses to overwrite a non-empty package. Use `--merge` only to add missing scaffold files without replacing human work.

Record every source in `00-输入清单/source-manifest.json`, including its location, availability, evidentiary use, and limits. Put Felix's current corrections in `00-输入清单/user-corrections.md`. Missing material is an explicit fact, not an invitation to invent.

### 2. Build the factual layer

Before writing prose, complete:

- `02-事实与选题/meeting-facts.md` for stable meeting facts and conflicts;
- `person-map.tsv` for names, aliases, actual roles, evidence, confidence, and public naming;
- `actual-run-of-show.tsv` for planned versus observed sequence;
- `source-ledger.tsv` for public claims, quotes, and details;
- `unresolved.md` for uncertainty and its safe public treatment.

Resolve evidence claim by claim. Transcript, actual screen/photo evidence, and Felix's current correction prove execution; an agenda proves only the plan. Ask at most one concise blocking question when unresolved identity or privacy would materially alter the public article. Otherwise anonymize or omit and continue.

Before drafting, freeze the current issue's public names, aliases, roles, speech titles, award wording, and photo identity labels in the factual layer. After every name correction, scan the article, captions, alt text, cover text, filenames, and downstream visible outputs for stale aliases or old names.

### 3. Inventory, map, and process photos

Generate a reproducible inventory and contact sheet without identity inference:

```bash
python3 "./scripts/build_photo_manifest.py" \
  "/absolute/path/to/raw-photos" \
  --output-dir "/absolute/path/to/package/03-图片处理" \
  --prefix "237"
```

Select 5–8 non-redundant images when the material supports them. In routine mode, each image should help the reader see a real point in the timeline: the room/opening, a key sharing, an interaction or feedback moment, or the closing. Record its placement/evidence job, privacy risk, exact edit, output path, and cover use. Preserve originals and inspect processed copies at full resolution.

### 4. Choose the writing mode and build the structure

For a new package, write `02-事实与选题/structure-plan.md`.

For `routine_timeline`, record:

- `writing_mode: routine_timeline`;
- the actual sequence of sections;
- which major speeches/interactions need fuller treatment;
- which procedural segments can be brief;
- the facts, shares, and observations worth retaining;
- how the article gives present participants a concrete moment of being seen;
- what absent or unfamiliar readers can take away from the major sections;
- privacy omissions and uncertain material;
- a plain, truthful title direction.

Do not create angle candidates or a one-sentence proposition for routine mode. Existing older packages may retain `angle-candidates.md` and `selected-angle.md`; use them only as historical files or record the current mode there rather than creating duplicate content.

For `feature_story`, record the explicit Felix instruction that triggered it, then document the chosen angle, supporting evidence, and omissions. A feature angle must never be inferred merely because one seems attractive.

### 5. Draft along the actual meeting timeline

Write `04-文章/draft-v1.md` from the actual run-of-show, source ledger, and structure plan.

For `routine_timeline`:

1. A direct opening with date, issue, theme, and a light description of the room is valid. Do not force a tense scene or a quotation opening.
2. Follow actual order. A normal sequence is opening roles → guest/new-member welcome → prepared speeches → table topics → evaluations and function reports → general evaluation/sharing → awards and closing.
3. Use **fact → sharing → observation** as the paragraph unit:
   - fact: who did what in which segment;
   - sharing: what the person actually said, illustrated, or chose;
   - observation: a concrete, evidence-backed detail worth remembering.
   When appropriate, extend this to **person/contribution → specific sharing → reader value**. Do not remove the person in order to extract a generic lesson, and do not mention a person without showing what was worth seeing.
4. For every major speech, normally include the title, what it talked about, and one memorable detail or expression. Do not replace content with generic praise.
5. Attribute evaluations to the evaluator. A live evaluation or AI report is a feedback source, not a factual ruling on the speech. Before adopting its judgment as the article's own observation, return to the original speech and independently verify it. If the speech contradicts the evaluation, the original speech controls.
6. End where the meeting ended—with sharing, awards, thanks, a verified quotation, a group photo, or the club signature. Do not force a lesson, call to action, recruitment invitation, or emotional elevation.

Positive and warm means seeing specific people clearly: what they tried, what they shared, what others remembered, and how people supported the meeting. It does not mean adding praise adjectives or interpreting ordinary actions as inner transformation. Keep detailed criticism in the general-evaluation artifact; in the public recap, include an improvement point only when it is essential, attributed, gentle, and does not overwhelm the person's contribution.

For `feature_story`, follow the explicitly approved angle while preserving attribution, chronology where relevant, and privacy. Do not silently switch a routine draft into feature mode during revision.

### 6. Run three review gates

Document the review in `04-文章/critic-report.md`:

1. **Blocking facts and attribution:** every public name, role, quote, sequence, number, speech title, award, caption, and named photo mapping is traceable; planned and actual are not conflated; evaluator judgments are not repeated as facts without checking the original speech. Any unresolved identity, wrong-name residue, or person/photo mismatch blocks handoff.
2. **Dual audience and human quality:** in routine mode, the timeline is easy to follow; important contributors receive a concrete moment of being seen; absent and unfamiliar readers receive useful content rather than internal roll call; observations are positive, specific, and evidence-backed; public criticism does not dominate; no protagonist, story arc, central thesis, mechanism, or elevation has been forced. In feature mode, the explicitly requested angle is supported without distorting the meeting.
3. **Public and portrait safety:** visitor anonymity, vulnerable material, flattering and dignified portrayal, screens/QR/browser information, captions, title, digest, address, date, and any invitation are safe and current. Do not use an ugly or embarrassing photo merely to fill a coverage slot.

Revise into `04-文章/final.md`. Status remains `正文待审` until Felix approves the copy and selected photos. Once approved, freeze visible text in `04-文章/layout-input.md`; downstream layout work must not silently rewrite it.

### 7. Layout and optional draft delivery

After copy approval, write `05-排版输出/layout-brief.md` before invoking `$gzh-design`. Keep layout quality and WeChat compatibility as separate gates:

1. approve a written direction or real-content samples when the direction is new;
2. verify visible-text identity, captions, image references, and HTML validation;
3. inspect desktop and 390px mobile views at the opening, densest section, people/photo section, and ending, and confirm every image loads.

Use restrained editorial rhythm: warm or white reading space, hierarchical brand colors, documentary photos without decorative frames, and few strong visual anchors. A technically valid layout is not automatically visually strong.

Only after explicit authorization may `$wechat-draft-delivery` upload images or create/update a draft. Require body-image preflight, compact-HTML checks, and remote draft readback. A verified draft is still not publication.

## Completion Contract

A complete local recap delivery includes:

- source manifest, user corrections, factual ledger, person map, actual run-of-show, and unresolved list;
- a writing-mode/structure plan; older packages may use their existing angle files as the compatibility location;
- photo inventory, verified mapping, selection, privacy review, and reproducible processing record when photos are included;
- draft, critic report, and final Markdown;
- frozen layout input, layout brief, visible-text check, desktop/mobile visual QA, and image-load result only when layout is authorized;
- upload map, compact-HTML preflight, draft record, and remote verification only when draft delivery is authorized;
- `QA.md` and `HANDOFF.md` with verified state, remaining uncertainty, and the next approval.

Do not report “complete” merely because prose exists. At the authorized boundary, completion means the public facts are traceable, actual sequence is clear, major sharing is accurately presented, observations are concrete and humane, privacy is safe, and no downstream state is overstated.
