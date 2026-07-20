# Done Auditor 中文使用说明

> Agent 的正式入口仍是根目录的 [`SKILL.md`](SKILL.md)。本文是面向中文用户与维护者的等义说明，不是第二个 Skill 入口。

## 触发条件

以下条件已写入正式 `SKILL.md` 的 `description`，Agent 可据此自动触发：

- 开始或恢复一轮项目会话，需要读取并同步当前进度；
- 根据初始 spec、PRD 或 plan 初始化项目文档；
- 完成功能、准备声称任务完成，或需要核查“是否真的做完”；
- 项目文档可能过期、互相矛盾，需要审计；
- 为 Codex 安装 `SessionStart` 与 `Stop` 生命周期检查。

也可以直接说：“使用 done-auditor 检查这次工作并同步项目文档。”

## 核心原则

Done Auditor 把一份初始 spec/PRD/plan 作为产品事实来源。每轮工作开始时读取项目进度；完成实质性工作后，用验收证据确认结果，再只更新真正受影响的文档。

## 路径与命令

将 `SKILL_DIR` 指向本文件所在的 Skill 目录，然后运行：

```bash
python3 "$SKILL_DIR/scripts/done_auditor.py" <command>
```

初始化文档或判断变更属于哪份文档前，阅读 [`references/document-contracts.zh-CN.md`](references/document-contracts.zh-CN.md)。

## 新项目初始化

不要在初始计划还不足以作为产品事实来源时，凭空生成其余四份文档。

1. 自动发现现有计划，或使用用户明确提供的路径。
2. 如果没有计划，生成中文起始模板：

```bash
python3 "$SKILL_DIR/scripts/done_auditor.py" new-plan \
  --root <项目根目录> \
  --title "<项目名称>" \
  --locale zh-CN
```

3. 与用户一起把占位内容替换成真实的问题、用户、范围、需求、验收标准、约束、里程碑和待确认问题。
4. 安装 Done Auditor，并从计划派生其余四份中文文档：

```bash
python3 "$SKILL_DIR/scripts/done_auditor.py" install \
  --root <项目根目录> \
  --plan <计划文档路径> \
  --locale zh-CN
```

5. 阅读生成结果并进行语义完善。脚本只建立安全基线，不能替计划编造架构或决策。
6. 在 Codex 中信任项目，并用 `/hooks` 检查和信任项目 Hook。新的或修改后的命令 Hook 未被信任前不会执行。

安装器会：

- 保留已有文档，除非明确运行 `bootstrap --force`；
- 在 `AGENTS.md` 中新增或刷新有边界标记的 Done Auditor 指令块；
- 合并 `.codex/hooks.json` 中的 `SessionStart` 和 `Stop`，不覆盖其他 Hook；
- 将确定性 Hook 脚本复制到 `.codex/hooks/`；
- 在 `.done-auditor/config.json` 中记录权威计划与语言。

## 开始或恢复会话

受信任的 `SessionStart` Hook 会读取配置的计划和四份项目文档，记录工作区指纹，并注入一份有长度上限的项目快照。快照用于快速定位，不代替阅读任务相关的原文。

开始实质性工作前：

1. 从 `.done-auditor/config.json` 确认权威计划路径。
2. 阅读 `PROJECT_STATUS.md` 与 `ROADMAP.md`。
3. 阅读 `ARCHITECTURE.md`、`DECISIONS.md` 和计划中的相关章节。
4. 按以下优先级处理矛盾：当前轮次中已接受的用户指令；初始计划；已接受决策；当前架构；路线图；项目状态。
5. 如果矛盾会影响实现行为，先明确指出，不能静默选择最方便的一种说法。

Hook 不可用时，可以手动请求会话上下文：

```bash
printf '%s' '{"session_id":"manual","cwd":"<项目根目录>"}' | \
  python3 "<项目根目录>/.codex/hooks/done_auditor_hook.py" hook-session-start
```

## 执行完成审计

准备在最终答复中声称实质性工作已完成前：

1. 重述用户要求，并转换成可观察的验收检查。
2. 检查完整差异与工作区，包括未跟踪文件。
3. 运行相关测试、lint、类型检查、构建和针对性行为验证。
4. 适用时确认生成物能打开或执行。
5. 检查回归、意外扩展范围、占位内容、调试代码、秘密信息和未处理 TODO。
6. 将每项必需检查标记为：通过、失败、未运行或不适用。
7. 运行确定性状态审计：

```bash
python3 "<项目根目录>/.codex/hooks/done_auditor_hook.py" audit --root <项目根目录>
```

8. 只使用以下结论之一：

- `VERIFIED`：所有关键验收检查均有通过证据。
- `PARTIAL`：已完成有价值的工作，但仍有明确检查、依赖或范围项未完成。
- `BLOCKED`：缺少外部输入或前置条件失败，无法安全交付目标。

可执行验证存在时，不能只靠阅读代码就声称 `VERIFIED`；失败检查也不能被降级成“不适用”。

## 同步项目文档

验证结束后再更新文档，让它们描述最终事实，而不是预期中的改动。

| 变化 | 必须更新的文档 |
|---|---|
| 任意发生实质性工作的会话 | `PROJECT_STATUS.md` |
| 组件、边界、数据流、集成、部署或横切约束 | `ARCHITECTURE.md` |
| 有替代方案或未来影响的长期选择 | 追加 `DECISIONS.md` |
| 里程碑、顺序、优先级、依赖或日期 | `ROADMAP.md` |
| 产品范围、需求、用户行为或验收标准 | 权威初始 spec/PRD/plan |

不要机械修改全部文档。完成语义同步后记录工作区指纹：

```bash
python3 "<项目根目录>/.codex/hooks/done_auditor_hook.py" mark-synced \
  --updated PROJECT_STATUS.md,ARCHITECTURE.md \
  --summary "<本轮完成结果>" \
  --verification "<运行过的命令与检查>"
```

只列出实际修改过的文档。发生实质性工作区变化后，`PROJECT_STATUS.md` 必须更新。

## 生命周期约束

- `SessionStart` 负责读取进度并记录初始工作区指纹。
- `Stop` 按“轮次”而不是整段聊天触发；没有实质性变化时保持安静。
- 工作区变化而同步指纹缺失或过期时，`Stop` 会要求 Agent 完成审计与文档同步。
- Hook 不解析内部对话转录格式，因为那不是稳定接口。
- 项目级 Hook 只在受信任的项目中运行，并需要显式检查。

## 最终报告格式

```text
Done Audit: VERIFIED | PARTIAL | BLOCKED
证据：<测试、构建、针对性检查或具体审查>
已同步文档：<文件列表；若无则说明原因>
剩余事项：<尚未解决的失败、风险；若无则写无>
```

证据要具体，不要在聊天中重复粘贴整份项目文档。
