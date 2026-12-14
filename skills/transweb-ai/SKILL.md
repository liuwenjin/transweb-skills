---
name: transweb-ai
description: "Use when the user wants to call transweb.cn AI apps (list / run / chain, web PPT, charts, 3D figure modeling, 3D animation, mini-games) OR create a new Agent / Skill app from source material or a requirement and get an agent.html?id=... / skill.html?id=... link. 需要 transweb.cn API Key（ak_live_...）。调用和创建是同一个技能的两个分支，先按语义判断意图再选命令。"
whenToUse: "当用户说“用 transweb 做…”“调用我的某个技能”“把几个技能串起来”“做个 PPT/图表/3D 动画/小游戏”，或说“把这些资料做成 Agent”“把这份文档变成智能体”“根据这个需求生成一个 AI Skill”“创建一个技能并给我链接”时。先做第 0 步的意图判断：调用已有应用走 list/run/ppt，创建新应用走 agent/skill。"
display_name: "TransWeb 应用助手（调用 + 创建）"
display_name_en: "TransWeb AI Apps & Creator"
description_zh: "一个技能覆盖两件事：调用 transweb.cn 账号里已有的 AI 应用（含网页版 PPT、可视化图表、3D 手办建模、3D 动画、小游戏），以及把资料或需求做成新的 Agent / Skill 应用并返回链接。"
description_en: "One skill for both sides of transweb.cn: run and chain the AI apps already in the account (web PPT, visual charts, 3D figure modeling, 3D animation, mini-games), or turn source material / a requirement into a new Agent / Skill app and return its link."
version: 1.8.0
author: "TransWeb"
examples_zh:
  - "用 transweb 帮我做一份季度汇报 PPT"
  - "把这些 Kubernetes 文档做成一个运维 Agent"
  - "根据这个需求生成一个会议待办卡片 Skill，给我链接"
  - "先创建一个写大纲的技能，再用它生成 PPT"
examples_en:
  - "Make a quarterly report deck with my transweb apps"
  - "Turn these docs into a Kubernetes ops agent"
  - "Create a meeting-actions skill from this requirement and give me the link"
  - "Create an outline skill first, then use it to build the deck"
metadata:
  openclaw:
    requires:
      bins:
        - python3
    primaryEnv: TRANSWEB_API_KEY
    envVars:
      - name: TRANSWEB_API_KEY
        required: false
        description: transweb.cn API Key（ak_live_...）；也可用 config 文件保存。
      - name: TRANSWEB_CONFIG
        required: false
        description: 自定义配置文件路径。
      - name: TRANSWEB_PROFILE
        required: false
        description: 选择 API Key profile。
      - name: TRANSWEB_BASE_URL
        required: false
        description: 覆盖 transweb.cn 服务地址。
      - name: TRANSWEB_API_NAME
        required: false
        description: 覆盖模型供应方 apiName。
      - name: TRANSWEB_MODEL
        required: false
        description: 覆盖模型名。
    emoji: "🧩"
    homepage: https://github.com/liuwenjin/transweb
---

# TransWeb 通用 AI Skill（调用 + 创建）

适用于任何支持 `SKILL.md` 的 Agent Skills 客户端；只依赖 `python3`，不绑定特定宿主。
创建应用时要上传代码，另需系统 `curl`。

一个技能覆盖两条路，**不要把它们当成两件事**：

| 用户想干的活 | 分支 | 命令 |
| --- | --- | --- |
| 用账号里已有的应用干活（做 PPT、图表、3D、小游戏、串联多个技能） | 调用 | `list` → `run`；做 PPT 直接 `ppt` |
| 把资料或需求变成一个新应用（Agent / Skill，要一个可打开的链接） | 创建 | `agent` / `skill` |

创建出来的应用可以直接回到调用分支：`skill --json` 拿到 `id` 后，`run --ids <id>` 就能跑。

> 命令约定：下文命令以本 Skill 的 base directory 为工作目录；宿主加载 Skill 时会提供该目录的绝对路径。

## 第 0 步：先判断意图（每个请求都先做这一步）

| 用户的原话 / 诉求 | 意图 | 直接走 |
| --- | --- | --- |
| “用我的 XX 技能做…” “调用我账号里的…” “把几个技能串起来” | 调用已有应用 | `list` / `run` |
| “做个 PPT / 幻灯片 / 演示文稿 / 路演材料” | 调用（固定演示文稿应用） | `ppt` |
| “做个图表 / 3D 手办 / 3D 动画 / 小游戏” | 调用 | `list --query` → `run` |
| “列出我账号里能用的应用” | 调用（只探查） | `list` |
| “把这些资料做成 Agent” “把这份文档变成智能体” | 创建 Agent | `agent` |
| “根据这个需求生成一个 AI Skill” “创建一个技能并给我链接” “做一个能…的小应用” | 创建 Skill | `skill` |
| “先做一个…再用它…” | 先创建后调用 | `skill`/`agent` 拿 `id` → `run --ids <id>` |
| “按组件+提示词生成/更新应用” “更新这个应用（给 ID）” | 组件+提示词模式 | `app`（带 `--app-id` 即更新） |
| “用这个 skill 的提示词生成内容” “把结果存成记录给我链接” | 调用（生成并保存） | `generate --app-id <id> --input "..."` |
| “按我描述的需求修改某条作品记录的结果（给记录 ID）” | 调用（修改记录） | `generate --record-id <记录ID> --input "修改要求"` |
| “基于这条作品记录生成一个新版本（新记录）” | 调用（新版本） | `generate --record-id <记录ID> --new-version --input "修改要求"` |

判定要点：

- 出现「我的 / 账号里 / 现成的 / 已有的 / 调用 / 串起来 / 用它」→ **调用**。
- 出现「做成 / 变成 / 生成一个 / 创建 / 根据这份资料 / 根据这个需求 / 给我一个链接」→ **创建**。
- “做一个能生成 PPT 的应用”是**创建**；“帮我做一份 PPT”是**调用**（`ppt`）。区别在产物是「应用」还是「文档」。
- 两者都可能、又没有明确线索时：先 `list --query "<需求关键词>" --limit 10`。命中就直接用；没命中就问一句“要调用现成应用，还是按这个需求创建一个？”——不要猜着创建（创建会消耗更多积分）。
- 明确要 `.pptx` 文件时不要走本技能的 `ppt`（它返回网页链接），改用 `office-pptx` 技能。

一句话路由：

```text
要“用”已有能力  → list / run / ppt
要“造”新能力    → agent / skill
造完立刻要用     → 创建拿 id → run --ids <id>
```

## 配置（两条分支共用一份 Key）

技能包**不包含默认 API Key**，也不会读取其他技能的 Key。检查：

```bash
python3 scripts/transweb_ai.py config show
```

- `configured: true`：可直接用。
- 否则让用户提供 transweb.cn API Key（`ak_live_...`），或在自己的终端运行：

```bash
python3 scripts/transweb_ai.py configure --verify
```

Key 需要的 scope：

| scope | 用途 |
| --- | --- |
| `doc:read` | `list` 调用 `/user/getLoginedData` 等标注接口时校验 |
| `ai:chat` | `run` / `ppt` / 创建走 `/gpt/aiGatewayRequest` 时校验 |
| `account:read` | 可选，`whoami` 调用 `/user/getUserData` 时校验 |

注意：当前只有显式声明 `requiredScope` 的接口会校验 scope。`getPublishedList`、`getDocumentData`、`getAgentData`、`publishPptItem`、`setDocumentStatus`、bucket 上传等不校验 scope；`doc:write` 目前没有接口使用，不能当作写权限边界。创建应用同样只需要读 Key + `ai:chat` 的账号积分。

配置文件位置（权限 `0600`，按优先级从高到低）：

- 自定义：`--config <path>` / `TRANSWEB_CONFIG`（最高优先级）
- 用户级：`~/.config/transweb-ai/config.json`（遵循 `XDG_CONFIG_HOME`）
- 旧版用户级兼容：`~/.dsh/transweb-ai.json`
- 项目通用：`<项目>/.transweb-ai.json` 或 `<项目>/.transweb/transweb-ai.json`（仅当无用户级配置时使用）
- 旧版项目兼容：`<项目>/.dsh/transweb-ai.json`

配置文件支持多个 Key profile，调用和创建共用同一份。

### 换 API Key / 多账号切换

```bash
# 替换当前 profile 的 Key（最常用）
python3 scripts/transweb_ai.py configure --api-key ak_live_NEW --verify

# 新建一个 profile 并切过去
python3 scripts/transweb_ai.py configure --profile work --api-key ak_live_WORK --verify

# 查看所有 profile（Key 已脱敏）
python3 scripts/transweb_ai.py config list

# 切换当前 profile
python3 scripts/transweb_ai.py config use work

# 删除非当前 profile
python3 scripts/transweb_ai.py config remove work

# 只对单次命令使用某个 profile，不改全局 active
python3 scripts/transweb_ai.py run --profile work --ids <id> --input "..."
python3 scripts/transweb_ai.py skill --profile work --input "..."
```

- 默认 profile 名为 `default`；旧版扁平配置（`{apiKey, baseUrl}`）会自动识别为 `default`。
- `configure` 不带 `--profile` 时更新**当前 active** profile；带 `--profile` 时创建/更新该 profile 并设为 active。
- 单次命令的 `--api-key` / `TRANSWEB_API_KEY` 优先级最高。
- `TRANSWEB_PROFILE=work` 可在环境变量层指定 profile。
- `config path` 显示当前实际读取的配置文件。

## 调用分支

### A. PPT 需求：自动映射

用户**明确要求演示文稿**（“做个 PPT”“把这份报告做成幻灯片”“做份路演材料”“生成演示文稿”）时直接用 `ppt`，不要先 `list`：

```bash
python3 scripts/transweb_ai.py ppt --input "主题、章节、每页要点或完整需求描述" --json
```

- 固定使用官方「演示文稿」应用 `76f7de9504bad022a8978e9fe084df0f`。
- 输入可以是完整大纲（推荐）或一句需求；输出 Reveal.js 演示文稿并返回链接。
- 支持 `--file` / `--stdin`、`--wait`、`--timeout`、`--share`。

```json
{
  "ok": true,
  "link": "https://transweb.cn/?solo=true&dataView=true&dataId=...&id=76f7...",
  "dataId": "...",
  "documentId": "76f7de9504bad022a8978e9fe084df0f",
  "title": "演示文稿标题",
  "slides": 12,
  "pointsCost": 250,
  "archived": true,
  "accessible": true,
  "elapsedMs": 113000
}
```

### B. 其他需求：列出可用应用

```bash
python3 scripts/transweb_ai.py list --json --limit 50
```

默认 `--source auto`：**先查自建应用（getLoginedData），没有匹配才回退公开市场（getPublishedList）**。`--query` 是判断“有没有匹配”的依据，建议带上需求关键词。

| `--source` | 行为 |
| --- | --- |
| `auto`（默认） | 先自建；自建无匹配时回退公开市场 |
| `mine` | 只查自建（`getLoginedData`） |
| `published` | 只查公开市场（`getPublishedList`） |
| `both` | 同时返回自建 + 公开市场，自建优先去重 |

自建应用默认只列 `publishStatus: "true"` 的已发布应用；`--all` 会包含未发布的自己应用。返回：

```json
{
  "ok": true,
  "source": "auto",
  "selectedSource": "mine",
  "fallback": false,
  "total": 1,
  "query": "PPT",
  "apps": [
    {
      "id": "76f7de9504bad022a8978e9fe084df0f",
      "title": "演示文稿",
      "description": "将 PPT 大纲转化为 Reveal.js 结构化数据…",
      "type": "创意写作类",
      "tags": ["数据分析、幻灯片"],
      "publishStatus": "true",
      "source": "mine",
      "owner": "创博",
      "folderName": "1714628260"
    }
  ]
}
```

```bash
python3 scripts/transweb_ai.py list --query "商业方案" --limit 10
python3 scripts/transweb_ai.py list --query "研究报告" --all --limit 10
python3 scripts/transweb_ai.py list --source published --query "数据分析" --limit 10
python3 scripts/transweb_ai.py list --source both --query "PPT" --limit 10
```

判断返回：

- `selectedSource: "mine"`：用的是自建应用。
- `selectedSource: "published"` 且 `fallback: true`：自建没有匹配，已回退公开市场。
- `selectedSource: "both"`：两类都返回，`apps[].source` 标明来源。
- `--with-document-type`：逐个补查 `documentType`（`agent` / `skill`），会增加请求次数。

### C. 执行 / 串联

`run` 先调 `/user/getDocumentData` 读取 `documentType`：

| `documentType` | 输出 |
| --- | --- |
| `agent` | **字符串结果**（`usage.result`），不查存档、不生成链接 |
| `skill` | **链接**（归档 `dataId` + `?solo=true&dataView=true&dataId=...`） |
| 缺失/未知 | 按 `skill` 兼容处理 |

```bash
# 单例
python3 scripts/transweb_ai.py run \
  --ids ec2bdd5d40cfaab61884c5edb170aeb9 \
  --input "把 AI 数字劳动力的三个层级画成流程图" \
  --json

# 串联（按 --ids 顺序）
python3 scripts/transweb_ai.py run \
  --ids dcd76a6c644295cdc29b33bdbe825017,76f7de9504bad022a8978e9fe084df0f \
  --input "为一家 SaaS 公司做年度商业方案，并生成汇报 PPT" \
  --json
```

| `--chain-mode` | 下一步输入 |
| --- | --- |
| `result`（默认） | 上一步的输出内容 |
| `requirement` | 原始需求（各步独立执行） |
| `both` | 原始需求 + 上一步输出 |

注意：

- 链式应用之间没有强制 schema；下游要特定格式时先看它的 `description`，或先单例跑一次确认。
- 每步都会消耗积分；失败时已完成步骤保留在 `completed` 中。
- `--wait 30` 可延长等待存档时间（默认 15 秒）。
- `--share` 显式把每步存档设为公开可访问；默认保持私有。

Skill 成功返回：

```json
{
  "ok": true,
  "documentType": "skill",
  "link": "https://transweb.cn/?solo=true&dataView=true&dataId=...&id=76f7...",
  "finalAppId": "76f7de9504bad022a8978e9fe084df0f",
  "steps": [
    {"index": 1, "appId": "...", "link": "...", "dataId": "...", "accessible": true, "pointsCost": 250}
  ],
  "pointsCost": 250,
  "elapsedMs": 113000
}
```

Agent 成功返回字符串（`result` 即答案），并给出 `finalAppId` 与 `pointsCost`。失败时返回 `ok:false` + `code` + `completed`。

### D. 用 skill 提示词生成内容并保存记录（`generate`）

```bash
python3 scripts/transweb_ai.py generate --app-id <应用ID> --input "输入内容" --json
python3 scripts/transweb_ai.py generate --app-id <应用ID> --file input.md --share --json
```

- 用该应用已保存的 `prompt` 作为 system prompt 生成内容（`POST /gpt/aiGatewayRequest`，`documentId=<应用ID>`，`context=<输入>`）。
- 生成内容作为 `result` 写入 `questionData`（`POST /user/putQuestionData`），口径与前端 `recordDataVersion` 一致：`type:"uploadText"`、`result`、`documentId`、`baseId:"default"`、`isShare`；带上网关返回的 `recordId`，与生成记录合并成同一条（不会产生重复记录）。
- 返回记录 ID 与访问链接：`<base_url>/bucket/assets/html/record.html?id=<记录ID>`（`base_url` 跟随 `--base-url` / `config base`）。
- 默认私有（`isShare:"false"`，链接需登录本人查看）；加 `--share` 公开（匿名可看）。
- 只能读自己账号应用的 `prompt`：别人的应用 `getDocumentData` 不返回 prompt，会报 `forbidden` 并提示切换 Key。
- 输出 JSON：`ok`、`id`/`recordId`、`appId`、`title`、`url`/`link`、`result`、`resultChars`、`pointsCost`、`shared`、`saved:"questionData"`。

修改已有作品记录（`--record-id`）：

```bash
python3 scripts/transweb_ai.py generate --record-id <作品记录_id> --input "把三张卡片的标题都加上「本周」前缀" --json
```

- 先按 `_id` 读 `questionData` 记录，取 `documentId` 与当前 `result`；
- 用 `documentId` 对应应用的 `prompt` 生成修改（把当前 `result` + 修改要求作为 `context`），再按 `_id` 原地更新 `questionData.result`（`POST /user/updateQuestionData`，同步刷新 `versionId` 与 `_time`）；
- 记录 ID 不变，`isShare` 保持原值；返回 `mode:"update"`、`id` 与 `record.html?id=<id>` 链接；
- 只能改自己账号的记录，非所有者会报 `forbidden`；`--app-id` 与 `--record-id` 二选一。

生成新版本（新记录）：

```bash
python3 scripts/transweb_ai.py generate --record-id <作品记录_id> --new-version --input "在每张卡片描述后追加（环比增长）" --json
```

- 同样先读原记录（`documentId` + 当前 `result`）并按该应用的 `prompt` 生成修改；
- 但把结果**另存为新记录**：新 `_id`、`documentId` 不变、`baseId` = 原记录 `versionId`（记录血缘），原记录的 `result` 不被改动；
- 默认私有（`isShare:"false"`），`--share` 公开；返回 `mode:"new-version"`、新记录 `id`、`sourceRecordId`、`baseId` 与 `record.html?id=<新id>` 链接。

## 创建分支

创建和调用用的是同一个 API Key、同一份配置，只是产物不同：**应用**而不是**文档**。

### E. 资料 → Agent

```bash
python3 scripts/transweb_ai.py agent --file material.md --json
python3 scripts/transweb_ai.py agent --input "资料正文..." --json
cat material.txt | python3 scripts/transweb_ai.py agent --stdin --json
```

支持文件：txt / md 直接读；PDF 需 `pypdf` 或 `PyPDF2`；docx 需 `python-docx`；旧版 .doc 先转 txt/docx。

```json
{
  "ok": true,
  "link": "https://transweb.cn/agent.html?id=...",
  "id": "...",
  "type": "agent",
  "title": "Kubernetes 运维工程师",
  "description": "面向 ... 的助手",
  "promptChars": 605,
  "pointsCost": 90,
  "published": false
}
```

创建流程：

1. `GET /admin/getAppConfig` → `publishInfo.folderName` / `appName` / `user` / `avatar`；
2. `GET /user/getAgentData?agent=<folderName>&lang=zh` → 解析 `agentList_zh`，按类型精确选模板（Agent → `agentGenerator`，Skill → `appGenerator`）；
3. `knowledgeApp` 压缩资料 → `characterProfile` 生成 `roleProfile`；
4. 写入 Agent 模板的 title / subtitle / introduce / exampleList；
5. 上传应用代码 → `publishPptItem`，写入 `documentType:"agent"`；
6. 把 knowledgeApp 存档 `_id` 写入 `knowledges` 关联知识库；
7. 默认 `publishStatus=false`，返回直接链接。

### F. 需求 → Skill

```bash
python3 scripts/transweb_ai.py skill \
  --input "把用户输入的三段话总结成一句不超过 40 字的结论，并说明依据" \
  --json
```

四步工作流（与 `aigcPlugin.createAigcApp` 对齐）：

1. 取 `publishInfo` 与 `agentList_zh` 模板；
2. 需求分析（`requirement`）→ 质量约束（`contentQuality`）→ 模板生成（`pageTemplate`）→ 模板润色（`improveTemplate`）；
3. 用四步结果生成 system prompt 与自定义 HTML/CSS 页面；
4. 绑定 `appTemplate.vue`，写入 title / introduce / defaultTemplate / inputPlaceholder / icon / exampleList；
5. 上传应用代码 → `publishPptItem`，写入 `documentType:"skill"`；
6. 默认 `publishStatus=false`，返回 `skill.html?id=...`。

```json
{
  "ok": true,
  "link": "https://transweb.cn/skill.html?id=...",
  "id": "...",
  "type": "skill",
  "title": "会议待办卡片",
  "description": "...",
  "promptChars": 2566,
  "pointsCost": 96,
  "published": false
}
```

### G. 组件 + 提示词：生成并创建/更新（`app`）

当用户要的不是“套模板生成一个 Skill”，而是**成对的组件 + 提示词**（可按 `pptDocument` 范例继续迭代），或者要**更新某个已有应用**时，用 `app`：

```bash
# 创建：不带 --app-id，脚本生成 32 位应用 ID
python3 scripts/transweb_ai.py app --input "把一段文字提炼成三张要点卡片" --json

# 更新：带 --app-id，覆盖同一个应用的组件与提示词
python3 scripts/transweb_ai.py app --app-id 824995b8d94446a7811d45314246d39f   --input "三张卡片各加一个 emoji，标题不超过 12 字" --json

# 只拉取：指定 ID，取回提示词与组件代码并落盘，不改应用、不调模型、不消耗积分
python3 scripts/transweb_ai.py app --app-id 824995b8d94446a7811d45314246d39f --pull --json
```

`--pull` 是只读模式：

- 只调 `getDocumentData` + 文档 GET，不写账号、不调用模型，`pointsCost: null`；
- 文件仍按 `<out-dir>/<ID>/appCode.vue`、`appPrompt.md` 落盘（默认 `<cwd>/.transweb/apps`）；
- 同名文件会被覆盖，返回 `overwritten: true/false` 说明是否覆盖了本地已有文件；
- 公开应用若 `prompt` 可见也能拉；`prompt` 为空时用组件里的 `defaultTemplate` 兜底。

工作方式（对应 `WebTool.cloneAppItem` / `doClone` 的“组件 + 提示词 → 应用”链路）：

1. 先按 `static/bucket/publicApps/pptDocument/appPrompt.md` 的结构生成 `appPrompt.md`（Role / Objective / JSON 强约束 / 数据结构 / 内容规则 / 输出示例 / Constraints）；
2. 生成内嵌页面组件（Vue SFC：`<template>` + `export default{data(){defaultTemplate, accountData}}` + `<style>`，按 `appCode.vue` 契约）；
2.1 拉取 **`<base_url>/transweb/template/appTemplate.vue`**（输入面板 / 流式生成 / 历史 / 导出外壳），把页面组件以 data URL 写入 `currentAppItem.task.template`，并填好 title / introduce / icon / inputPlaceholder / defaultTemplate（提示词）/ documentId，得到最终 `appCode.vue`；生成结果必须基于该模板结构；
3. 把这一对文件落到 **以应用 ID 命名的文件夹**：`<out-dir>/<应用ID>/appCode.vue`、`appPrompt.md`（默认 `<cwd>/.transweb/apps`，可用 `--out-dir` 改）；
4. 上传文档 + `publishPptItem`：创建是写一条新记录，更新是用同一个 `documentId` 覆盖记录与文档；
5. 返回应用 URL 与两份文件的绝对路径。

本地没有这个 ID 的文件夹时（例如在另一台机器上更新），会自动先还原：

1. `GET /user/getDocumentData?table=pptItem&key=documentId&documentId=<id>` 取 `prompt` 与 `document`；
2. 拉取 `document` 路径下的 `transweb_<id>({...});` 包装文档，解出 `content[0].content.code`（JS `escape()` 过，按 `%XX`/`%uXXXX` 还原）得到组件代码；
3. 用 ID 建目录，把 `appCode.vue` 与 `appPrompt.md` 落盘；
4. 再按用户这次的要求修改组件与提示词，然后写回同一个应用。

返回里 `bootstrapped: true` 表示这一次走了「服务端还原」，`false` 表示用的是本地已有的一对文件。

组件生成约束：

- 最终 `appCode.vue` 必须基于 `<base_url>/transweb/template/appTemplate.vue` 的代码结构装配（模板取不到时直接报 `template` 错误，不会退回裸组件）；
- 修订已有应用时只把内嵌页面组件送进模型（不把 80KB 模板整份塞给模型），改完再装配回模板；
- 从服务端拉取（`--pull` / 缺目录更新还原）得到的是装配后的完整 `appCode.vue`，与本地一致。

组件引用 JS 库的约束（生成与修订都强制）：

- 需要第三方 JS 库（ECharts / Chart.js / mermaid / marked 等）时，**必须按需创建 `script` 标签加载**：`loadScript(src)` 里 `document.createElement("script")` + `async=false` + `data-lib` 查重 + `onload/onerror`，加载完成再用 `window.<库>` 初始化。
- 禁止 `import` / `require` / 动态 `import()`，禁止在模板里写静态 `<script src>`，也禁止依赖外部 CSS/JS/图片 URL。
- 加载失败必须 `catch` 并给界面降级提示（例如回退成表格/占位文案）。
- 生成后脚本会自动校验：命中 `import ... from`、`require(`、`import(` 直接判为无效组件并报错。

文件与版本规则：

- 文件夹名就是应用 ID，创建后不变；更新时仍写回同一个文件夹。
- **每次只保留一个版本的组件和提示词**：同名的两个文件直接覆盖，不生成 `v2`、不追加副本。
- 更新前会校验该应用属于当前 Key 的账号；不存在或不属于自己会直接报错，不会误改。
- 默认私有；更新时沿用原 `publishStatus`，显式 `--publish` 才会公开。

输出：

```json
{
  "ok": true,
  "mode": "create",
  "url": "https://transweb.cn/skill.html?id=...",
  "id": "...",
  "title": "文字要点卡片",
  "files": {
    "component": "/abs/.transweb/apps/<id>/appCode.vue",
    "prompt": "/abs/.transweb/apps/<id>/appPrompt.md",
    "directory": "/abs/.transweb/apps/<id>"
  },
  "pointsCost": 41,
  "published": false,
  "bootstrapped": false
}
```

> 一次 `app` 调用固定消耗两次模型调用（提示词 + 组件）的积分；`--title` / `--description` 可覆盖自动取的名字。

### H. 创建选项与行为

| 选项 | 说明 |
| --- | --- |
| `--input` | 资料/需求正文 |
| `--file` | 从文件读取 |
| `--stdin` | 从 stdin 读取 |
| `--title` | 覆盖生成标题 |
| `--description` | 覆盖描述 |
| `--publish` | **显式**发布到全局市场；默认不发布 |
| `--json` | JSON 输出 |
| `--quiet` | 不输出进度 |
| `--timeout` | 生成超时秒数 |

- **documentType**：Agent 写 `agent`，Skill 写 `skill`；调用分支的 `run` 据此决定输出字符串还是链接。
- **默认私有**：`publishStatus=false`，不会出现在 `getPublishedList`；直接链接仍可打开。要全局可见才加 `--publish`。
- 应用 `creator` 取 API Key 所有者名称（`getAgentData` 返回的 `name_zh`）。
- 上传代码需要系统 `curl` 与 API Key 会话（脚本自动建立 cookie）。
- 文档包装对所有字符串做 JavaScript `escape()`，标题/描述中的 `(` `)` 不会破坏 `WebTool.extractContentInBrackets`。
- 找不到目标模板（`agentGenerator` / `appGenerator`）时直接报错，不会静默换模板。

## 离线预览与自检（无 Key / 沙箱 / 审核环境）

**不需要 API Key、不发起网络请求、不消耗积分**：

```bash
# 调用分支：完整工作流预览（list → run → ppt）
python3 scripts/transweb_ai.py demo --json
python3 scripts/transweb_ai.py demo list --json
python3 scripts/transweb_ai.py demo ppt --json

# 真实命令加 --dry-run 即可离线（仅调用分支支持）
python3 scripts/transweb_ai.py ppt --input "做一份季度汇报 PPT" --dry-run --json
python3 scripts/transweb_ai.py run --ids 11111111111111111111111111111111 --input "先写大纲" --dry-run --json
python3 scripts/transweb_ai.py list --dry-run --json

# 整包自检（调用 + 创建）
python3 scripts/transweb_ai.py selftest --json
python3 scripts/transweb_ai.py --version
```

预览里的应用 ID 是示例数据（`1111...`/`2222...`），返回 `sample:true`、`created:false`、`network:false`、无真实链接。创建分支没有 offline 预览：它必然消耗积分、写账号，无 Key 时会明确报 `missing_key`。

平台审核应先跑 `selftest`，全部通过返回 `ok:true`。

## 安全与隐私

- **默认私有**：调用生成的结果默认保持私有（不修改 `isShare`），只有显式 `--share` 才公开；创建的应用默认 `publishStatus=false`，只有显式 `--publish` 才进公开市场。
- **generate 记录**：写入 `questionData` 时显式 `isShare:"false"`（默认私有）；`--share` 才设为公开，匿名可通过 `record.html?id=...` 查看。
- **Key 不泄露**：技能包不包含任何默认 API Key，也不会读取其他技能的 Key；Key 只保存在本地 `0600` 配置或环境变量中。
- **仅请求官方服务**：默认所有请求发往 `https://transweb.cn`。
- 两条分支都会消耗账号积分：调用按次/按步累计，创建按生成步数累计。

## 向用户交付

调用（Agent）：直接把 `result` 字符串作为答案交付，说明用了哪个 Agent（`finalAppId`）和消耗积分，不要编造链接。

调用（Skill / 其他）：`[打开结果](https://transweb.cn/...)`，说明应用标题/ID、步骤数、`pointsCost`；`accessible:false` 时说明权限失败原因。

调用（PPT）：`[打开 PPT](https://transweb.cn/...)`，说明标题、页数（`title`/`slides`）、访问权限、消耗积分；用户要可下载 `.pptx` 时改用 `office-pptx`。

创建：给 `[打开 Agent](https://transweb.cn/agent.html?id=...)` 或 `[打开 Skill](https://transweb.cn/skill.html?id=...)`，说明标题、类型、`pointsCost`；`published:false` 时说明是私有链接，需要公开再加 `--publish`。

不要重复粘贴完整结果 JSON。用户要改，追加需求后重跑，或只重跑最后一步。

## 排障

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| `code:1 / ret:1 未登录` | Key 无效/过期 | 重新创建 Key 并 configure |
| `ret:3 缺少 scope` | 仅 `requiredScope` 接口会报 | 按上表补 `doc:read` / `ai:chat` |
| `ret:2 积分余额不足` | 账号积分不足 | 充值；减少链式步数 |
| `missing_key` | 未配置 Key | `configure --api-key-stdin` 或 `TRANSWEB_API_KEY` |
| `list` 返回 0 条 | 自建和公开市场都没有匹配 | 换关键词；`--source both` / `--all` |
| `auto` 一直只返回自建 | 没带 `--query` | 加 `--query` 或显式 `--source published` |
| `在文档存档中没有找到对应版本` | 存档异步/计费失败 | `--wait 30` |
| 链式下游结果不对 | 下游不接受上一步格式 | `--chain-mode requirement`，或先单例确认 |
| `ppt` 输出缺少 slides | 上游模型异常 | 重试；大纲写具体（主题/章节/每页要点） |
| 创建时上传失败 | 缺系统 `curl` 或会话失效 | 确认 `curl` 存在后重跑 |
| PDF/Word 读取失败 | 缺 pypdf / python-docx | 安装依赖或先转 txt |
| `getAppConfig` / `agentList_zh` 失败 | 平台不可达或模板缺失 | 检查服务地址；确认 `agentGenerator` / `appGenerator` 存在 |
| 创建结果不是 JSON | 模型输出异常 | 重试；四步工作流会回显原始输出开头 |
| 用户要 `.pptx` 文件 | `ppt` 只返回网页链接 | 改用 `office-pptx` |

## 资源

- `scripts/transweb_ai.py`：**唯一入口**。调用分支 `list` / `run` / `ppt` / `generate` / `demo`；创建分支 `agent` / `skill` / `app`（内部委托同目录 `transweb_create.py`）；共用 `configure` / `config` / `whoami` / `selftest`。HTTP 优先用系统 `curl`，无 curl 时回退 `urllib`。
- `scripts/transweb_create.py`：创建实现（也可单独运行，参数与 `transweb_ai.py agent|skill` 一致）。
- `references/api.md`：`getLoginedData`、`getPublishedList`、`aiGatewayRequest`、`queryQuestionData`、`setDocumentStatus`、`publishPptItem` 等接口字段说明。
- `README.md`：安装与示例。
