## Agent skills

### Issue tracker

GitHub Issues (via `gh` CLI). See `docs/agents/issue-tracker.md`.

### Domain docs

Single-context layout. See `docs/agents/domain.md`.

### Sources

事实性内容的唯一依据来源，目录结构：
- `Sources/Universe/` — 世界观设定（物品、组织、地点）
- `Sources/动画/主线/` — 逐话剧情摘要（第1话.md …），含时间线、事件、对白要点
- `Sources/动画/角色/` — 角色档案，含背景、关系、阵营

创作时所有事实性内容（时间、地名、角色信息）必须以 Sources 中的记录为准，不自行编造。CONTEXT.md 中有 `Sources` 词条定义。

### Subtitles

原片外挂字幕文件（.ass 格式），用于核对对白原文和细节。当 Sources 的剧情摘要与字幕原文冲突时，以字幕原文为准。

### 场景拆分结果

`文案/场景拆分结果.md` 是上下文定位的索引。**处理某个场景（改写、核查、校对等）时，必须先调用 `read-scene-context` skill 读取该场景的三类资源（初稿、Sources、字幕）。** 不得跳过此步骤直接凭记忆或摘要工作。

索引结构概要：每个场景有初稿行范围、所属话、Sources § 行号、字幕行号。跨话场景（S005、S009）分两段映射，S000 无 Sources/字幕，S006 已合并入 S005。

