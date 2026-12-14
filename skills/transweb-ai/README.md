# transweb-ai

一个跨客户端的 Agent Skill：用 **transweb.cn 自己的 API Key** 调用账号下的 AI 应用，**也能把资料或需求做成新的 Agent / Skill 应用**。适用于任何支持 `SKILL.md` 的 Agent Skills 客户端。

一个技能，两条分支，按语义自动分流：

| 用户诉求 | 分支 | 命令 |
| --- | --- | --- |
| 用已有应用干活（PPT / 图表 / 3D / 小游戏 / 串联技能） | 调用 | `list` → `run`；做 PPT 直接 `ppt` |
| 把资料或需求变成新应用（要一个可打开的链接） | 创建 | `agent` / `skill` |

创建完可以立刻回到调用分支：`skill --json` 拿到 `id`，`run --ids <id>` 就能跑。

## 意图路由（给 Agent 的硬规则）

- “用我的… / 账号里 / 现成的 / 调用 / 串起来” → 调用已有应用。
- “把这些资料做成… / 把文档变成… / 根据需求生成一个… / 创建一个… / 给我链接” → 创建新应用。
- “帮我做一份 PPT” → 调用（`ppt`，固定官方演示文稿应用）；“做一个能生成 PPT 的应用” → 创建（`skill`）。
- 线索不足时先 `list --query "<关键词>"`，命中就用，没命中再问一句“调用现成还是按需求创建”。

## 安装

把 `transweb-ai/` 整个目录放到客户端扫描的 skills 目录。常见位置：

```text
Claude Code:   ~/.claude/skills/transweb-ai/
OpenClaw:      ~/.openclaw/skills/transweb-ai/
其他客户端:    <客户端 skills 目录>/transweb-ai/
```

只依赖 `python3`；创建应用上传代码时另需系统 `curl`。

## 离线预览与自检（沙箱 / 审核 / 无 API Key）

无需凭据、无需网络：

```bash
python3 scripts/transweb_ai.py demo --json
python3 scripts/transweb_ai.py demo ppt --json
python3 scripts/transweb_ai.py ppt --input "做一份季度汇报 PPT" --dry-run --json
python3 scripts/transweb_ai.py selftest --json
python3 -m unittest discover -s tests -v
```

`demo` / `--dry-run` 返回应用清单、串联步骤、PPT 页大纲等结构化预览；`sample:true`、`created:false`、`network:false`、无真实链接，明确表示没有访问账号或创建文档。创建分支没有离线预览（它必然写账号、消耗积分）。

## 配置

技能包**不包含默认 API Key**，也不会读取其他技能的 Key。调用与创建共用同一份配置。

```bash
python3 scripts/transweb_ai.py config show
python3 scripts/transweb_ai.py configure --verify
python3 scripts/transweb_ai.py configure --api-key ak_live_xxx --verify
```

也支持 `TRANSWEB_API_KEY` 环境变量。配置位置（权限 `0600`），按以下顺序查找：

1. 自定义：`--config <path>` / `TRANSWEB_CONFIG`
2. 用户级：`~/.config/transweb-ai/config.json`（遵循 `XDG_CONFIG_HOME`）
3. 旧版用户级兼容：`~/.dsh/transweb-ai.json`
4. 项目通用：`<项目>/.transweb-ai.json` 或 `<项目>/.transweb/transweb-ai.json`（仅当无用户级配置时使用）
5. 旧版项目兼容：`<项目>/.dsh/transweb-ai.json`

Key 的 scope：

| scope | 用途 |
| --- | --- |
| `doc:read` | `list`（`/user/getLoginedData` 等标注接口） |
| `ai:chat` | `run` / `ppt` / 创建（`/gpt/aiGatewayRequest`） |
| `account:read` | 可选，`whoami`（`/user/getUserData`） |

注意：只有声明 `requiredScope` 的接口会校验。`getPublishedList`、`getDocumentData`、`publishPptItem`、`setDocumentStatus`、bucket 上传等不校验 scope；`doc:write` 当前未接入。

### 换 API Key / 多账号

```bash
# 替换当前 profile 的 Key
python3 scripts/transweb_ai.py configure --api-key ak_live_NEW --verify

# 新建 profile 并切过去
python3 scripts/transweb_ai.py configure --profile work --api-key ak_live_WORK --verify

# 查看 / 切换 / 删除 profile
python3 scripts/transweb_ai.py config list
python3 scripts/transweb_ai.py config use work
python3 scripts/transweb_ai.py config remove work

# 单次命令临时使用某个 profile
python3 scripts/transweb_ai.py ppt --profile work --input "..."
python3 scripts/transweb_ai.py skill --profile work --input "..."
```

- 默认 profile 为 `default`，旧版扁平配置会自动识别为 `default`。
- `configure` 不带 `--profile` 更新当前 active；带 `--profile` 创建/更新并切换。
- `--api-key` / `TRANSWEB_API_KEY` 对单次命令优先级最高；`TRANSWEB_PROFILE` 可指定 profile。

## 调用分支

### PPT 需求（自动映射）

用户提到 PPT、幻灯片、演示文稿、slides、deck、汇报材料、路演材料时，直接用 `ppt`，不需要先 `list`：

```bash
python3 scripts/transweb_ai.py ppt --input "主题、章节、每页要点" --json
```

固定使用官方演示文稿应用 `76f7de9504bad022a8978e9fe084df0f`，返回 Reveal.js 演示文稿链接、`title`、`slides` 与 `pointsCost`。支持 `--file` / `--stdin`、`--wait`、`--timeout`、`--share`。

### 列出可用应用

```bash
python3 scripts/transweb_ai.py list --query "数据分析" --limit 10
python3 scripts/transweb_ai.py list --source both --query "PPT" --limit 10
```

默认 `--source auto`：先查自建（`getLoginedData`），自建无匹配才回退公开市场（`getPublishedList`）。`--all` 包含未发布的自建应用；`--with-document-type` 逐个补查 `agent` / `skill`。

### 单例执行 / 链式执行

```bash
# 单例
python3 scripts/transweb_ai.py run --ids <id> --input "把三个层级画成流程图" --json

# 串联：上一步输出作为下一步输入
python3 scripts/transweb_ai.py run \
  --ids <outline-id>,76f7de9504bad022a8978e9fe084df0f \
  --input "为一家 SaaS 公司做年度商业方案，并生成汇报 PPT" --json
```

`run` 会先读 `documentType`：`agent` 返回字符串结果，`skill` 返回归档链接。`--chain-mode result|requirement|both` 控制下一步输入；每步都消耗积分；失败时已完成步骤保留在 `completed`。

### 用 skill 提示词生成内容并保存记录

```bash
python3 scripts/transweb_ai.py generate --app-id <appId> --input "输入内容" --json
```

用该应用已保存的 prompt 生成内容，作为 `result` 写入 `questionData`（与前端 `recordDataVersion` 同口径，带网关 `recordId` 合并同一条记录），返回记录 ID 与 `<base_url>/bucket/assets/html/record.html?id=<id>` 链接。默认私有（`isShare:"false"`），`--share` 公开；非发布者 Key 会报 `forbidden`。

```bash
# 按作品记录 id 修改它的 result（用该记录 documentId 的提示词）
python3 scripts/transweb_ai.py generate --record-id <recordId> --input "把标题都加上本周前缀" --json
```

```bash
# 基于该记录生成新版本（新记录，不覆盖原记录）
python3 scripts/transweb_ai.py generate --record-id <recordId> --new-version --input "把标题都加上本周前缀" --json
```

## 创建分支

### 资料 → Agent

```bash
python3 scripts/transweb_ai.py agent --file material.md --json
python3 scripts/transweb_ai.py agent --input "资料正文..." --json
cat material.txt | python3 scripts/transweb_ai.py agent --stdin --json
```

支持 txt / md；PDF 需 `pypdf` 或 `PyPDF2`，docx 需 `python-docx`。

### 需求 → Skill

```bash
python3 scripts/transweb_ai.py skill \
  --input "把用户输入的三段话总结成一句不超过 40 字的结论，并说明依据" --json
```

返回 `https://transweb.cn/skill.html?id=...`（Agent 为 `agent.html?id=...`）、`title`、`pointsCost`、`published`。

### 组件 + 提示词（`app`，可创建也可更新）

要一对可继续迭代的 `appCode.vue` + `appPrompt.md`，或要更新已有应用时用 `app`：

```bash
# 创建（不带 --app-id）
python3 scripts/transweb_ai.py app --input "把一段文字提炼成三张要点卡片" --json

# 更新（带 --app-id）
python3 scripts/transweb_ai.py app --app-id <appId> --input "每张卡片加一个 emoji" --json

# 只拉取（不调模型、不改应用、不消耗积分）
python3 scripts/transweb_ai.py app --app-id <appId> --pull --json
```

第三方 JS 库（ECharts 等）只允许在运行时按需创建 `<script>` 标签加载（`loadScript` + `onload`），禁止 `import`/`require`；生成后会校验拦截。文件会写到 `<out-dir>/<appId>/appCode.vue` 与 `appPrompt.md`（默认 `<cwd>/.transweb/apps`），每次覆盖、只保留一版；返回应用 URL 与两份文件的绝对路径。本地没有该 ID 目录时，会先从 `/user/getDocumentData` 取 `prompt` + `document`、解析文档里的组件代码，按 ID 建目录落盘后再按新要求更新。生成按 `static/bucket/publicApps/pptDocument/` 的 `appCode.vue` / `appPrompt.md` 范例，链路对应 `WebTool.cloneAppItem`。最终 `appCode.vue` 基于 `<base_url>/transweb/template/appTemplate.vue` 结构装配：页面组件以 data URL 写入 `currentAppItem.task.template`，外壳（输入面板 / 流式生成 / 历史 / 导出）由模板提供。

### 创建选项

| 选项 | 说明 |
| --- | --- |
| `--input` / `--file` / `--stdin` | 资料或需求来源（三选一） |
| `--title` / `--description` | 覆盖生成结果 |
| `--publish` | 显式发布到全局市场；默认私有 |
| `--json` / `--quiet` | 输出与进度控制 |
| `--timeout` | 生成超时秒数 |

创建默认 `publishStatus=false`：直接链接可打开，但不会出现在公开市场；要全局可见才加 `--publish`。应用 `creator` 取 API Key 所有者名称。

## 工作方式

```text
调用：list(getLoginedData → getPublishedList 回退) → run(getDocumentData 判类型) → aiGatewayRequest → 归档 questionData → 拼链接
创建：getAppConfig → agentList_zh 选模板 → knowledgeApp/characterProfile（Agent）或 requirement→contentQuality→pageTemplate→improveTemplate（Skill）→ 生成代码 → bucket 上传 → publishPptItem(documentType) → 关联 knowledges → 链接
```

两条分支共用 API Key、配置与 HTTP 层；HTTP 优先用系统 `curl`，无 curl 时回退 `urllib`。

## 排障

| 现象 | 处理 |
| --- | --- |
| `missing_key` / `未登录` | `configure --api-key-stdin` 或设置 `TRANSWEB_API_KEY` |
| `ret:3` 缺 scope | 按上表补 `doc:read` / `ai:chat` |
| `ret:2` 积分不足 | 充值；链式减少步数 |
| `list` 返回 0 条 | 换关键词；`--source both` / `--all` |
| `在文档存档中没有找到对应版本` | `--wait 30` 后重试 |
| 创建上传失败 | 确认系统有 `curl`，重新运行 |
| PDF/Word 读取失败 | 安装 `pypdf` / `python-docx`，或先转 txt |
| 创建结果不是 JSON | 重试；四步工作流会回显原始输出开头 |

## 安全

- 结果默认私有（`--share` 才公开）；创建的应用默认不发布（`--publish` 才公开）。
- Key 不落包、不读他技能配置，只存在本地 `0600` 文件或环境变量。
- 默认只请求 `https://transweb.cn`。
