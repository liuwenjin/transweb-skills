# TransWeb Skills

**Open-source Agent Skills for [transweb.cn](https://transweb.cn/) — use and create browser-native AI workers.**

This repository contains one installable skill, `transweb-ai`, and a beginner-friendly manual. It works with any client that supports the `SKILL.md` convention, including Claude Code, OpenClaw, DSH, Codex, Cursor, and other Agent Skills-compatible tools.

[中文使用说明书](docs/transweb-ai-manual.html) · [PDF](docs/transweb-ai-manual.pdf) · [Quick start](docs/quickstart.md)

---

## Skill

| Skill | Version | What it does |
| --- | --- | --- |
| [`transweb-ai`](skills/transweb-ai/SKILL.md) | `1.8.0` | One skill, three branches: browse / run / chain the AI apps in a transweb.cn account (web PPT, charts, 3D, mini-games); turn source material or a requirement into a new Agent / Skill app; or generate a paired `appCode.vue` + `appPrompt.md` (one version per app id) and create / update the app with it |

`transweb-create` was merged into `transweb-ai` in 1.3.0: the skill decides by intent whether to **call** an existing app or **create** a new one. There is only one install and one API-key config.

### Intent routing

| The user is asking for | Branch | Command |
| --- | --- | --- |
| “Use my app / chain these skills / make a deck / chart / 3D / mini-game” | call | `list` → `run`; decks go straight to `ppt` |
| “Turn these docs into an Agent / create a skill from this requirement / give me a link” | create | `agent` / `skill` |
| “Create it, then use it” | create → call | `skill`/`agent` → `run --ids <id>` |
| “Generate a component + prompt pair / update this app” | pair | `app` (add `--app-id` to update) |

When the intent is ambiguous, the skill runs `list --query "<keywords>"` first: a match means *call*, no match means *ask before creating* (creation spends more credits).

## Features

- **Browser-native**: no client install for the generated apps; every result is a web link.
- **Agent / Skill aware**: `run` reads `documentType` and returns a string for Agent apps or a result link for Skill apps.
- **PPT routing**: requests for slides/decks go directly to the official presentation app.
- **Offline preview**: `demo` and `--dry-run` let you inspect call-side workflows without an API key, network, or credits.
- **Private by default**: generated results stay private (`--share` opts in); created apps are not published (`--publish` opts in).
- **Creator identity**: new apps store the API-key owner's display name as `creator`.
- **Bilingual metadata**: `display_name`, `display_name_en`, `description_zh`, `description_en` are present for marketplaces.
- **No bundled secrets**: this repository contains no default API key.

## Install

### skills.sh

```bash
npx skills add liuwenjin/transweb-skills --skill transweb-ai
```

### ClawHub / OpenClaw

```bash
clawhub install transweb-ai
```

### Manual

Copy the skill folder into the skills directory used by your client:

```text
<client-skills>/transweb-ai/
```

The folder must contain `SKILL.md` at its root. Do not add an extra wrapper directory when packaging a skill.

## Configuration

One API-key config serves both branches.

### 1. Get an API key

1. Sign in at [transweb.cn](https://transweb.cn/).
2. Open the account menu → **API Key** → **Manage**.
3. Enter a name, click **Add**, and copy the key immediately.
4. The full key (`ak_live_...`) is shown **only once**.

The web UI creates a key with `doc:read` + `ai:chat` by default. It may not include `account:read`; `whoami` can therefore warn about a missing scope, which does not block listing apps, running skills, generating PPT, or creating apps.

### 2. Configure locally

```bash
cd skills/transweb-ai
python3 scripts/transweb_ai.py configure --api-key-stdin
# paste the key, then Ctrl-D (macOS/Linux) or Ctrl-Z Enter (Windows PowerShell)
```

Or use an environment variable for one-off use:

```bash
export TRANSWEB_API_KEY=ak_live_...
python3 scripts/transweb_ai.py list --limit 5
```

Config lookup order:

1. `--config <path>` / `TRANSWEB_CONFIG`
2. `~/.config/transweb-ai/config.json` (user level, most trusted)
3. `~/.dsh/transweb-ai.json` (legacy)
4. `<project>/.transweb-ai.json` / `<project>/.transweb/transweb-ai.json` (fallback only)
5. `<project>/.dsh/transweb-ai.json` (legacy)

The file is written with `0600` permissions. Never commit it.

### 3. Verify without spending credits

```bash
python3 scripts/transweb_ai.py selftest --json
python3 scripts/transweb_ai.py demo --json
```

`selftest` checks the package, frontmatter, dependencies, and key leakage without network access. `demo` previews the call-side workflow without calling the API.

## Usage

### Call existing apps

```bash
# List account apps
python3 scripts/transweb_ai.py list --limit 10 --json

# Run one app
python3 scripts/transweb_ai.py run --ids <appId> --input "your request" --json

# Chain apps
python3 scripts/transweb_ai.py run --ids <id1>,<id2> --input "your request" --json

# Generate a web PPT
python3 scripts/transweb_ai.py ppt --input "topic, sections, key points" --json

# Preview without calling the API
python3 scripts/transweb_ai.py ppt --input "quarterly review" --dry-run --json
```

**Agent apps** return a string result. **Skill apps** return an archived result link. Legacy apps without `documentType` are treated as Skill-compatible.

### Create an Agent or Skill

```bash
cd skills/transweb-ai

python3 scripts/transweb_ai.py agent --file material.md --json
python3 scripts/transweb_ai.py skill --input "turn three paragraphs into one conclusion" --json
```

The create commands (`agent` / `skill` / `app`) are handled by `scripts/transweb_create.py` behind the same entry point, so one install covers them all.

### Generate content and save a record

```bash
python3 scripts/transweb_ai.py generate --app-id <appId> --input "your input" --json
```

Uses the app's saved `prompt` to generate content, saves it as `result` in `questionData` (same payload as the frontend `recordDataVersion`, merged with the gateway `recordId`), and returns the record id plus `<base_url>/bucket/assets/html/record.html?id=<id>`. Records are private by default (`isShare:"false"`); add `--share` to make them public.

Modify an existing record's `result` using the prompt of its `documentId`:

```bash
python3 scripts/transweb_ai.py generate --record-id <questionItemId> --input "add a 本周 prefix to every card title" --json
```

The record is updated in place (same `_id`, `isShare` unchanged; `versionId` / `_time` refreshed) through `/user/updateQuestionData`.

To keep the source record untouched and create a new version instead:

```bash
python3 scripts/transweb_ai.py generate --record-id <questionItemId> --new-version --input "..." --json
```

The new record gets a new `_id`, the same `documentId`, `baseId` = the source record's `versionId`, and defaults to private (`--share` to publish).


### Component + prompt pair

```bash
python3 scripts/transweb_ai.py app --input "turn a paragraph into three highlight cards" --json
python3 scripts/transweb_ai.py app --app-id <appId> --input "add an emoji per card" --json
```

`app` generates `appPrompt.md` and `appCode.vue` following the `pptDocument` examples, stores them in `<out-dir>/<appId>/` (one version, overwritten on update), then creates or updates the app and returns the URL plus both file paths. The final `appCode.vue` is assembled from `<base_url>/transweb/template/appTemplate.vue`: the generated page component is embedded as a data URL in `currentAppItem.task.template`, with `defaultTemplate` holding the prompt. New apps are **private by default** (`publishStatus=false`). Add `--publish` only when global visibility is intended.

## Documentation

- **Beginner manual (web/print)**: [HTML](docs/transweb-ai-manual.html) · [PDF](docs/transweb-ai-manual.pdf)
- **Developer quick start**: [docs/quickstart.md](docs/quickstart.md)
- **Digital-labor knowledge base**: [docs/knowledge-base.md](docs/knowledge-base.md)
- **API reference**: [skills/transweb-ai/references/api.md](skills/transweb-ai/references/api.md)

The beginner manual is designed for A4 printing and avoids terminal commands: it shows how to ask an AI assistant to configure and use the skill.

## Security

- No API key is bundled. Do not add one to this repository, issues, screenshots, or logs.
- Keep the local config at `0600`; use `configure --api-key-stdin` instead of shell history.
- Generated links stay private by default; `--share` makes a result archive publicly readable.
- `publishStatus=false` hides an app from the public marketplace but is not an absolute confidentiality boundary.
- See [SECURITY.md](SECURITY.md) for reporting vulnerabilities.

## Contributing

Issues and pull requests are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a PR.

```bash
python3 -m unittest discover -s skills/transweb-ai/tests -v
python3 skills/transweb-ai/scripts/transweb_ai.py selftest --json
python3 skills/transweb-ai/scripts/transweb_create.py selftest --json
```

## License

ISC. See [LICENSE](LICENSE).

## Acknowledgements

TransWeb Skills are independent open-source integrations for the transweb.cn platform. TransWeb and its app templates are operated by their respective owners.
