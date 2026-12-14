# Changelog

## transweb-ai 1.8.0

- `app` component generation now assembles `appCode.vue` from `<base_url>/transweb/template/appTemplate.vue`: the generated page component is embedded as a data URL in `currentAppItem.task.template`, with `title` / `introduce` / `icon` / `inputPlaceholder` / `exampleList` / `defaultTemplate` (prompt) / `query.documentId` bound in. Prompt generation keeps the `pptDocument` example structure.
- Revision extracts the embedded page component from a template-assembled `appCode.vue` and only sends that to the model, then reassembles — no 80KB template in the prompt.
- Fixed the `transweb/template/` paths for `agentTemplate.vue` / `appTemplate.vue` (old `/transweb/*.vue` URLs 404).
- Markdown fence stripping now removes fence lines anywhere in the output.
- Verified live: create produced a 109KB template-based `appCode.vue` (wizard shell + embedded page + encoded prompt), pull round-trip matched, inner page JS passed `node --check`.

## transweb-ai 1.7.0

- `generate --record-id ... --new-version`: revise a record's content with its app's `prompt`, but save the result as a new `questionData` record instead of overwriting the source. The new record keeps `documentId`, gets a new `_id`, links `baseId` = source `versionId`, and defaults to private (`--share` to publish). The source record's `result` is unchanged.
- Verified live: source stayed at 467 chars (no new text), new record 485 chars with the requested change, `baseId` matched the source `versionId`, `record.html?id=<newId>` returned 200.

## transweb-ai 1.6.0

- `generate --record-id <questionItemId>`: read the `questionData` record, take its `documentId` and current `result`, revise the content with that app's `prompt` (current result + requirement as context), and update the record's `result` in place via `/user/updateQuestionData` (same `_id`, `isShare` untouched, `versionId`/`_time` refreshed).
- Only the record owner's key is allowed (non-owner gets `forbidden`); `--app-id` and `--record-id` are mutually exclusive sources.
- Verified live on an existing record: title prefixes applied, `_id` unchanged, `record.html?id=` returns 200.

## transweb-ai 1.5.0

- New `generate` command: generate content from an app's saved skill `prompt`, save it as the `result` field of a `questionData` record via `/user/putQuestionData` (same shape as the frontend `recordDataVersion`: `type:"uploadText"`, `documentId`, `baseId:"default"`, `isShare`, plus the gateway `recordId` so it merges with the generation record), and return the record id and `<base_url>/bucket/assets/html/record.html?id=<id>` link.
- Records are private by default (`isShare:"false"`); `--share` publishes them.
- Non-owner keys get a clear `forbidden` error because `getDocumentData` hides `prompt` from other accounts.
- Verified live: generated a record, saved it, confirmed via `queryQuestionData`, and checked both private and shared access.

## transweb-ai 1.4.4

- Fix CI: argument validation in `app` now runs before config/key resolution, so `--pull` without `--app-id` reports `missing_id` and a missing requirement reports `bad_input` even when no API key is configured (previously both were masked by `missing_key`, failing the GitHub Actions unit tests on a clean runner).
- No behaviour change for configured environments.

## transweb-ai 1.4.3

- Generated components must load third-party JS libraries by creating a `<script>` tag on demand (`loadScript`: `createElement("script")`, `async=false`, `data-lib` de-dupe, `onload`/`onerror`), initialising only after load and degrading gracefully on failure.
- `import` / `require` / `import()` are now rejected by validation; static `<script src>` and external CSS/JS/image URLs stay forbidden.
- Verified live: an ECharts chart requirement produced `loadScript(...).then(initChart).catch(fallback)` with no imports.

## transweb-ai 1.4.2

- New `app --pull`: with only an app id, fetch that app's `prompt` and component code, decode the wrapper document, and write `appCode.vue` + `appPrompt.md` under `<out-dir>/<id>/`. Read-only: no model calls, no upload, no `pptItem` write, `pointsCost: null`.
- `--pull` reports `overwritten` when local files were replaced; `--input/--file/--stdin` is optional in this mode.
- Fixed `app` output for every mode: it now prints JSON/text and exits 0 instead of returning a dict (previously printed a Python repr and exited 1).

## transweb-ai 1.4.1

- Updating an app whose `<out-dir>/<appId>/` folder does not exist now restores it first: `getDocumentData` gives `prompt` + `document`, the wrapper document is fetched, `content[0].content.code` is decoded (JS `escape()` → `%XX` / `%uXXXX`, surrogate pairs included), and the pair is written under the id folder.
- The update then revises the restored pair by intent instead of regenerating from scratch, and reports `bootstrapped: true`.
- Local pairs are still preferred when present (`bootstrapped: false`).

## transweb-ai 1.4.0

- New `app` command: generate a paired `appPrompt.md` + `appCode.vue` (following the `pptDocument` examples), store them under `<out-dir>/<appId>/`, then create or update the app.
- Create vs update is decided by `--app-id`: without it a new 32-hex app id is generated; with it the existing record is verified, then overwritten in place.
- Only one version of the pair is kept: the two files are rewritten on every update, never versioned copies.
- Outputs the app URL plus absolute paths of the component and prompt files.
- Generated components are sanitised: `:deep()` / `::v-deep` / `>>>` / `/deep/` are stripped because the runtime only understands plain selectors.
- Update preserves the existing title/description and `publishStatus` unless `--title` / `--description` / `--publish` are given.

## transweb-ai 1.3.0

- Merged `transweb-create` into `transweb-ai`: one skill, one install, one API-key config.
- The skill routes by intent: existing apps go through `list` / `run` / `ppt`; requests to build something new go through `agent` / `skill`.
- `agent` / `skill` are now part of the same entry point (`scripts/transweb_ai.py agent|skill ...`) and delegate to `scripts/transweb_create.py`.
- `SKILL.md` gained a "第 0 步：判断意图" routing table plus an ambiguity rule (list first, ask before spending creation credits).
- References merged: one `references/api.md` now covers listing, running, chaining, PPT, and creation (documentType included).
- Defaults stay private: results need `--share`, created apps need `--publish`.
- Removed the `skills/transweb-create` package from the repository.

## transweb-ai 1.2.7

- Security hardening after registry review: generated documents stay private by default, `--share` is now an explicit opt-in (was `--no-share`).
- Config lookup prioritises the user-level file so an untrusted project directory cannot redirect the API key or endpoint.
- Removed the "只做到80%的准确率" instruction from generated prompts (it lowered output quality).
- Added `skill-card.md` for registry security review.

## transweb-ai 1.2.3

- Based on the `1.2.2-wb` package.
- Updated capability description: web PPT, visual charts, 3D figure modeling, 3D animation, mini-games; `transweb-create` for extensions.
- Kept offline `demo` / `--dry-run`, `selftest`, 10 unit tests, and bilingual metadata.
- Package layout keeps `SKILL.md` at ZIP root.

## transweb-ai 1.2.2-wb

- Added offline preview (`demo`, `--dry-run`) for sandbox and training.
- Expanded selftest and tests.
- Added `author` and bilingual examples.

## transweb-ai 1.2.0

- Split usage and creation into `transweb-ai` and `transweb-create`.
- Added `documentType` handling: Agent returns a string; Skill returns a link.
- Added default-private creation and creator identity.
- Added bracket-safe document serialization.

## transweb-ai 1.1.0

- Added Agent/Skill creation.
- Added `admin/getAppConfig` → `publishInfo` → `getAgentData` template flow.
- Added `agentGenerator` / `appGenerator` template selection.

## transweb-ai 1.0.0

- Initial release: list, run, chain, and PPT generation.
