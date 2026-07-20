# Done Auditor

**让“做完了”从一句话，变成一条有证据、可续接、会自动同步的项目事实链。**

**Turn “done” from a claim into an evidence-backed, resumable, automatically synchronized project state.**

[中文](#中文) · [English](#english)

> 发布前请将文中的 `YOUR_GITHUB_USERNAME` 替换为你的 GitHub 用户名。  
> Before publishing, replace `YOUR_GITHUB_USERNAME` with your GitHub username.

---

## 中文

### 它解决什么问题？

Agent 很擅长写代码，但一次会话结束后，项目常常留下五个彼此分裂的“事实”：计划说一套，代码是另一套，路线图没有更新，下一轮 Agent 还得重新猜。

Done Auditor 把这个过程变成闭环：

```text
初始 spec / PRD / plan
          │
          ├── 派生并维护 ARCHITECTURE.md
          ├── 派生并维护 DECISIONS.md
          ├── 派生并维护 PROJECT_STATUS.md
          └── 派生并维护 ROADMAP.md
                         │
新会话读取进度 ──> 实现与验证 ──> 按影响同步文档 ──> 下一轮继续
```

它不会因为“文件改了”就宣布完成。它会要求 Agent 把需求映射为验收检查，运行测试或其他验证，并给出明确结论：

- `VERIFIED`：关键验收检查都有通过证据；
- `PARTIAL`：完成了有价值的部分，但仍有明确缺口；
- `BLOCKED`：缺少外部输入或前置条件失败，无法安全交付。

### 核心能力

- 新项目只有 plan 时，自动建立 `ARCHITECTURE.md`、`DECISIONS.md`、`PROJECT_STATUS.md`、`ROADMAP.md`。
- 没有 plan 时，可先生成中英文初始计划模板。
- Codex 新会话启动或恢复时，自动读取权威计划和四份项目文档并注入进度上下文。
- 每轮发生实质性工作后，Codex `Stop` Hook 检查是否完成验证与文档同步。
- 只更新真正受影响的文档，不机械改写全部文件。
- 保留既有文档与其他 Hook；重复安装是安全的。
- 提供英文与简体中文模板，语言写入项目配置并在后续初始化时复用。

### 五份文档各管什么？

| 文档 | 它回答的问题 | 什么时候更新 |
|---|---|---|
| 初始 spec/PRD/plan | 为谁构建什么，如何证明成功？ | 范围、需求或验收标准变化时 |
| `ARCHITECTURE.md` | 当前系统如何组织？ | 组件、边界、数据流、依赖或部署变化时 |
| `DECISIONS.md` | 为什么作出长期有效的选择？ | 出现有替代方案和未来影响的关键取舍时 |
| `PROJECT_STATUS.md` | 现在真实完成了什么，有何证据？ | 每轮实质性工作后 |
| `ROADMAP.md` | 下一步交付什么，顺序如何？ | 里程碑、优先级、依赖或日期变化时 |

### 环境要求

- Python 3.10 或更高版本；
- Git 项目最适合使用，非 Git 目录也支持基础初始化与审计；
- 使用统一安装器时需要 Node.js 18+；
- Codex 自动生命周期需要受信任的项目级 Hooks。

### 安装：推荐方式

本仓库遵循开放的 Agent Skills 目录结构。[`skills` CLI](https://www.skills.sh/docs/cli) 可以为不同 Agent 选择正确目录。

先把仓库地址中的用户名替换成实际 GitHub 用户名：

```bash
npx skills add YOUR_GITHUB_USERNAME/done-auditor --skill done-auditor
```

交互界面会让你选择 Agent 和项目级/全局安装。也可以直接指定：

```bash
# Codex，全局安装
npx skills add YOUR_GITHUB_USERNAME/done-auditor --skill done-auditor -g -a codex -y

# Claude Code，全局安装
npx skills add YOUR_GITHUB_USERNAME/done-auditor --skill done-auditor -g -a claude-code -y

# GitHub Copilot，全局安装
npx skills add YOUR_GITHUB_USERNAME/done-auditor --skill done-auditor -g -a github-copilot -y

# Cursor，全局安装
npx skills add YOUR_GITHUB_USERNAME/done-auditor --skill done-auditor -g -a cursor -y

# Gemini CLI，全局安装
npx skills add YOUR_GITHUB_USERNAME/done-auditor --skill done-auditor -g -a gemini-cli -y
```

省略 `-g` 即安装到当前项目。若 Agent 对符号链接支持不稳定，可增加 `--copy`。

### 不同 Agent 的手动安装方式

| Agent | 项目级目录 | 全局目录 | 调用方式 | 能力级别 |
|---|---|---|---|---|
| OpenAI Codex | `.agents/skills/done-auditor/` | `~/.agents/skills/done-auditor/` | `$done-auditor` 或自然语言 | **完整**：核心审计 + 原生 `SessionStart`/`Stop` 自动化 |
| Claude Code | `.claude/skills/done-auditor/` | `~/.claude/skills/done-auditor/` | `/done-auditor` 或自然语言 | 核心审计；当前安装脚本不会写 Claude Hooks |
| GitHub Copilot | `.github/skills/done-auditor/` | `~/.copilot/skills/done-auditor/` | `/done-auditor` 或自然语言 | 核心审计；当前安装脚本不会写 Copilot 自动化 |
| Cursor | `.cursor/skills/done-auditor/` | `~/.cursor/skills/done-auditor/` | `/done-auditor` 或自然语言 | 核心审计；当前安装脚本不会写 Cursor Hooks |
| Gemini CLI | `.gemini/skills/done-auditor/` | `~/.gemini/skills/done-auditor/` | 自然语言触发，或用 `/skills` 管理 | 核心审计；当前安装脚本不会写 Gemini Hooks |

手动安装示例：

```bash
# 以 Codex 全局目录为例
git clone https://github.com/YOUR_GITHUB_USERNAME/done-auditor.git \
  ~/.agents/skills/done-auditor
```

将目标目录替换为表中对应路径即可。Claude Code 的目录与触发方式见其[官方 Skills 文档](https://code.claude.com/docs/en/slash-commands)；GitHub Copilot 支持的目录见其[官方 Agent Skills 文档](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills)；Cursor 见[官方 Agent Skills 页面](https://cursor.com/docs/skills)；Gemini CLI 也支持直接运行：

```bash
gemini skills install https://github.com/YOUR_GITHUB_USERNAME/done-auditor
```

> 重要：跨 Agent 兼容的是 `SKILL.md`、脚本、模板和完成审计流程。当前 `.codex/hooks.json` 生命周期安装只针对 Codex。其他 Agent 仍可显式调用 Skill 完成初始化、审计与文档同步。

### 30 秒快速开始

安装 Skill 后，在项目中对 Agent 说：

```text
使用 done-auditor，以 docs/PLAN.md 作为权威计划，初始化中文项目文档并安装生命周期检查。
```

Agent 会执行相当于：

```bash
python3 "$SKILL_DIR/scripts/done_auditor.py" install \
  --root . \
  --plan docs/PLAN.md \
  --locale zh-CN
```

如果项目还没有计划：

```bash
python3 "$SKILL_DIR/scripts/done_auditor.py" new-plan \
  --root . \
  --title "我的项目" \
  --locale zh-CN
```

填写 `PLAN.md` 后再运行 `install`。Codex 用户随后应信任该项目，并用 `/hooks` 检查生成的 Hook。

### 日常使用

会话开始时，Codex 会自动收到项目快照。其他 Agent 可以先说：

```text
使用 done-auditor 读取当前项目进度，再继续实现下一个任务。
```

完成工作后，先运行状态审计：

```bash
python3 .codex/hooks/done_auditor_hook.py audit --root .
```

根据实际影响更新文档，然后记录同步结果：

```bash
python3 .codex/hooks/done_auditor_hook.py mark-synced \
  --updated PROJECT_STATUS.md,ARCHITECTURE.md \
  --summary "完成用户认证回调与错误处理" \
  --verification "pytest 通过；登录与失败回调已手动验证"
```

只在 `--updated` 中填写真正改过的文档。发生实质性变化后，`PROJECT_STATUS.md` 是必需项。

### 命令速查

```text
new-plan      创建初始 plan 模板
bootstrap     从 plan 生成四份派生文档
install       初始化文档，并安装 Codex AGENTS.md 与生命周期 Hooks
audit         查看当前完成与文档同步状态
mark-synced   写入带验证证据的同步指纹
```

查看完整参数：

```bash
python3 scripts/done_auditor.py --help
```

### 安全与边界

- 安装前阅读 `SKILL.md` 与 `scripts/done_auditor.py`；Skill 能执行脚本并访问项目文件。
- 安装器不会覆盖现有项目文档，除非显式使用 `bootstrap --force`。
- 安装器会合并而不是替换 `.codex/hooks.json` 中的其他 Hook。
- Codex 项目 Hook 只有在项目受信任、且用户检查过精确 Hook 定义后才运行。详见 [Codex Hooks 文档](https://learn.chatgpt.com/docs/hooks)。
- 运行时会话指纹位于 `.done-auditor/runtime/` 或 Git 元数据目录中，不应提交到仓库。

### 仓库结构

```text
done-auditor/
├── SKILL.md                         # Agent 正式入口与触发描述
├── SKILL.zh-CN.md                   # 中文使用说明
├── scripts/done_auditor.py          # 初始化、审计与 Hook 运行时
├── assets/templates/                # 英文模板
├── assets/templates/zh-CN/          # 中文模板
├── references/                      # 中英文文档职责约定
└── agents/openai.yaml               # Codex 展示元数据
```

### 贡献与许可

欢迎提交 issue 和 pull request，尤其欢迎：其他 Agent 的原生生命周期适配、更多语言模板、跨平台测试和更清晰的完成证据模型。

本项目使用 [MIT License](LICENSE)。

---

## English

### What problem does it solve?

Coding agents are good at changing files, but project truth often fragments after a session: the plan says one thing, the implementation says another, the roadmap is stale, and the next agent has to reconstruct the story.

Done Auditor closes that loop:

```text
Authoritative spec / PRD / plan
             │
             ├── ARCHITECTURE.md
             ├── DECISIONS.md
             ├── PROJECT_STATUS.md
             └── ROADMAP.md
                         │
load progress ──> implement and verify ──> sync affected docs ──> resume cleanly
```

It does not treat “files changed” as proof of completion. It asks the agent to map the request to observable acceptance checks, run relevant verification, and return one honest verdict: `VERIFIED`, `PARTIAL`, or `BLOCKED`.

### Highlights

- Derives four focused project documents from one authoritative plan.
- Generates English or Simplified Chinese initial-plan and project-document templates.
- Loads progress automatically when a Codex session starts or resumes.
- Uses a Codex `Stop` hook to catch material work that has not been verified and synchronized.
- Updates only documents affected by the resulting change.
- Preserves existing documents and unrelated hooks; installation is repeatable.
- Stores the selected locale in project configuration for later runs.

### Document responsibilities

| Document | Primary question | Update when |
|---|---|---|
| Initial spec/PRD/plan | What are we building, for whom, and how is success proven? | Scope, requirements, or acceptance criteria change |
| `ARCHITECTURE.md` | How is the current system structured? | Components, boundaries, flow, dependencies, or deployment change |
| `DECISIONS.md` | Why were durable choices made? | A consequential tradeoff constrains future work |
| `PROJECT_STATUS.md` | What is true now, with what evidence? | After every material work session |
| `ROADMAP.md` | What outcome comes next, and in what sequence? | Milestones, priorities, dependencies, or dates change |

### Requirements

- Python 3.10+;
- Git is recommended, while basic initialization and auditing also work outside a Git repository;
- Node.js 18+ when using the universal installer;
- a trusted project for Codex lifecycle hooks.

### Recommended installation

This repository follows the open Agent Skills layout. The [`skills` CLI](https://www.skills.sh/docs/cli) can select the correct directory for many agents:

```bash
npx skills add YOUR_GITHUB_USERNAME/done-auditor --skill done-auditor
```

Choose the agent and scope interactively, or install directly:

```bash
npx skills add YOUR_GITHUB_USERNAME/done-auditor --skill done-auditor -g -a codex -y
npx skills add YOUR_GITHUB_USERNAME/done-auditor --skill done-auditor -g -a claude-code -y
npx skills add YOUR_GITHUB_USERNAME/done-auditor --skill done-auditor -g -a github-copilot -y
npx skills add YOUR_GITHUB_USERNAME/done-auditor --skill done-auditor -g -a cursor -y
npx skills add YOUR_GITHUB_USERNAME/done-auditor --skill done-auditor -g -a gemini-cli -y
```

Omit `-g` for a project installation. Add `--copy` if the target agent or filesystem handles symlinks poorly.

### Manual installation by agent

| Agent | Project path | Global path | Invocation | Capability level |
|---|---|---|---|---|
| OpenAI Codex | `.agents/skills/done-auditor/` | `~/.agents/skills/done-auditor/` | `$done-auditor` or natural language | **Full**: core audit plus native `SessionStart`/`Stop` automation |
| Claude Code | `.claude/skills/done-auditor/` | `~/.claude/skills/done-auditor/` | `/done-auditor` or natural language | Core audit; the installer does not write Claude hooks |
| GitHub Copilot | `.github/skills/done-auditor/` | `~/.copilot/skills/done-auditor/` | `/done-auditor` or natural language | Core audit; the installer does not write Copilot automation |
| Cursor | `.cursor/skills/done-auditor/` | `~/.cursor/skills/done-auditor/` | `/done-auditor` or natural language | Core audit; the installer does not write Cursor hooks |
| Gemini CLI | `.gemini/skills/done-auditor/` | `~/.gemini/skills/done-auditor/` | Natural-language activation; manage with `/skills` | Core audit; the installer does not write Gemini hooks |

Manual example for a global Codex installation:

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/done-auditor.git \
  ~/.agents/skills/done-auditor
```

Use the corresponding directory from the table for another agent. See the official documentation for [Claude Code](https://code.claude.com/docs/en/slash-commands), [GitHub Copilot](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills), [Cursor](https://cursor.com/docs/skills), and [Gemini CLI](https://geminicli.com/docs/cli/using-agent-skills/). Gemini CLI also supports:

```bash
gemini skills install https://github.com/YOUR_GITHUB_USERNAME/done-auditor
```

> Important: `SKILL.md`, the audit workflow, scripts, and templates are portable. The current lifecycle installer writes `.codex/hooks.json` and is Codex-specific. Other agents can still invoke the skill explicitly to initialize, audit, and synchronize documents.

### 30-second quick start

After installing the skill, tell your agent:

```text
Use done-auditor with docs/PLAN.md as product authority, initialize the project documents, and install lifecycle checks.
```

Equivalent command:

```bash
python3 "$SKILL_DIR/scripts/done_auditor.py" install \
  --root . \
  --plan docs/PLAN.md
```

For Chinese documents, add `--locale zh-CN`. If no plan exists yet:

```bash
python3 "$SKILL_DIR/scripts/done_auditor.py" new-plan \
  --root . \
  --title "My Project"
```

Complete the generated `PLAN.md`, then run `install`. Codex users should trust the project and inspect the generated hooks with `/hooks`.

### Daily workflow

Codex receives a bounded project snapshot automatically at session start. With another agent, ask it to use Done Auditor and read current project progress before implementation.

After material work, inspect deterministic state:

```bash
python3 .codex/hooks/done_auditor_hook.py audit --root .
```

Update only affected documents, then record the synchronized fingerprint:

```bash
python3 .codex/hooks/done_auditor_hook.py mark-synced \
  --updated PROJECT_STATUS.md,ARCHITECTURE.md \
  --summary "Completed the authentication callback and error handling" \
  --verification "pytest passed; success and failure callbacks checked manually"
```

List only documents that actually changed. `PROJECT_STATUS.md` is mandatory after material workspace changes.

### Command reference

```text
new-plan      Create an initial plan template
bootstrap     Derive the four project documents from a plan
install       Initialize docs and install Codex AGENTS.md plus lifecycle hooks
audit         Inspect completion and synchronization state
mark-synced   Record a verified synchronized workspace fingerprint
```

Run `python3 scripts/done_auditor.py --help` for all options.

### Security and boundaries

- Review `SKILL.md` and `scripts/done_auditor.py` before installation; skills can run scripts and access project files.
- Existing project documents are preserved unless `bootstrap --force` is explicit.
- Unrelated entries in `.codex/hooks.json` are merged and preserved.
- Codex project hooks run only after project trust and review of the exact hook definition. See the [Codex hooks documentation](https://learn.chatgpt.com/docs/hooks).
- Runtime session fingerprints live under `.done-auditor/runtime/` or Git metadata and should not be committed.

### Repository layout

```text
done-auditor/
├── SKILL.md                         # Active agent entry point and trigger description
├── SKILL.zh-CN.md                   # Chinese human-readable guide
├── scripts/done_auditor.py          # Bootstrap, audit, and hook runtime
├── assets/templates/                # English templates
├── assets/templates/zh-CN/          # Chinese templates
├── references/                      # English and Chinese document contracts
└── agents/openai.yaml               # Codex display metadata
```

### Contributing and license

Issues and pull requests are welcome, especially for native lifecycle adapters for other agents, additional locales, cross-platform tests, and sharper completion-evidence models.

Released under the [MIT License](LICENSE).
