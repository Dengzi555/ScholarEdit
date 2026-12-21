# ScholarEdit

**ScholarEdit 是一个适用于 Codex 和 Claude Code 的 Word 修订 Skill。** 它能按导师批注逐条修改文档，保留可接受或拒绝的修订。首次使用时，在对话中设置署名、导师昵称、回复方式和修改流程。

[English](README_EN.md) · [技能指令](scholaredit/SKILL.md) · [操作细则](scholaredit/references/review.md)

## 快速开始

**下载、解压、复制文件夹即可加载，无需运行安装脚本。** 配套脚本需要 Python 3.9 或更高版本，仅使用标准库。

1. [下载 ScholarEdit ZIP](https://github.com/Dengzi555/ScholarEdit/archive/refs/heads/main.zip) 并解压，打开 `ScholarEdit-main`。
2. 把里面小写的 **`scholaredit` 文件夹整个复制**到下表对应的目录。目录不存在时可以新建。
3. 在所用工具中新开会话，附上 `.docx` 文档或指定文件路径，输入下表中的示例。

| 工具 | 复制到 | 首次调用示例 |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | `~/.agents/skills/` | `$scholaredit 请按导师批注修订附件，先给我看修改方案。` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/` | `/scholaredit 请按导师批注修订附件，先给我看修改方案。` |

Windows 用户可在资源管理器地址栏输入 `%USERPROFILE%\.agents\skills` 或 `%USERPROFILE%\.claude\skills`。macOS 和 Linux 中的 `~` 表示用户主目录。

如果找不到技能，检查文件层级。以 Codex 为例，应能直接打开 `~/.agents/skills/scholaredit/SKILL.md`，同级还有 `agents/`、`scripts/` 和 `references/`。只复制一次即可。

## 首次设置

没有保存过偏好时，助手会先在对话里询问你的署名和导师昵称，再让你选择以下选项。也可以先说“帮我配置 ScholarEdit”，稍后再提供文档。

| 项目 | 可选内容 |
| --- | --- |
| 审阅者署名 | 填写自己的 Word 显示名 |
| 导师昵称 | 开启或关闭。开启后可填多个昵称，也可稍后从文档中选择 |
| 批注回复 | 完成后自动回复、每份文档先询问、不回复 |
| 修改方式 | 直接修订、先列方案并等待确认 |
| 功能范围 | 仅 Word 修订、全部学术辅助、逐项自选 |
| 自选功能 | 学术润色、减少模板化表达、核查参考文献 |
| 修订时间 | 实际编辑时间、精确到秒的模拟演示时间 |

可以组合使用。比如选择“先列方案”和“自动回复”，助手会等你确认方案，修改并核验后才回复已完成的批注。

偏好保存在本机的 `~/.scholaredit/preferences.json`，已有旧版配置时自动沿用。同一系统用户下两个工具共用设置。随时在对话中说“更改修订设置”即可调整。

## 使用示例

- “请用 $scholaredit 根据老师批注修订附件。先给我逐条方案。”
- “只处理王老师和 W. Li 的批注，保留其他老师的意见，这次不要回复。”
- “本次只修改第四章，把已核实的改动回复到对应批注下。”
- “以后直接修订，每份文档先问我是否回复。关闭参考文献核查。”

## 可选方式：终端安装

如果希望在终端中一次完成复制和设置，在解压后包含 `install.py` 的目录运行以下命令，按提示选择 Codex 或 Claude Code。已经手动复制的用户可以跳过这一步。

```bash
python install.py
```

也可用 `python install.py --host codex` 或 `python install.py --host claude` 指定工具。Windows 可将 `python` 换成 `py -3`，macOS 和 Linux 可用 `python3`。

安装脚本默认复制到 `~/.codex/skills/` 或 `~/.claude/skills/`，支持自定义 `CODEX_HOME` 和 `CLAUDE_CONFIG_DIR`。脚本保留目标目录中已有的同名技能，不自动升级。完成后新开会话即可使用。要在终端重新设置偏好，可在项目目录运行 `python scholaredit/scripts/preferences.py setup`。

## 能力边界

本项目是给文档助手使用的技能。Python 脚本负责安装、个人设置、读取标准 DOCX 批注与锚点、生成可选演示时间表。**真正写入修订、接受或拒绝测试、写入原线程回复及排版检查，由宿主中的文档工具执行。** 缺少线程写入能力时，助手按批注编号提供回复草稿。核查文献需要可访问的来源。

支持优先处理未解决的主批注。昵称按完整署名匹配，忽略英文大小写。共用账号、同名、锚点缺失或非标准部件需要在文档中核实。实际时间模式无需输入时间；演示模式按用户指定时段生成模拟时间。默认不覆盖原稿，不自动在文档中添加声明。

脚本本身不联网。使用 AI 工具时，文档和批注可能由对应宿主处理。请按所在单位要求选择可用的文档和服务。不要把个人配置、真实稿件和导师批注放进公开仓库。

**演示时间精度**　模拟计划保留到秒。同一处替换的删除和插入共用时间。部分 Word 版本按分钟显示修订，再次保存也可能把秒数归零。可用[秒数核验工具](scholaredit/references/review.md#演示时间精确到秒)检查最终 DOCX，按原计划修正指定模拟记录的秒位。

## 离线自检

```bash
python -B tests/test_skill.py -v
```

测试使用临时主目录与合成批注，覆盖两种安装目标、设置保存和更改、18 种选择组合、线程与已解决标记、演示时段。不会安装到真实用户目录。测试不启动 Word，也不代表已在所有宿主中实测写入效果。
