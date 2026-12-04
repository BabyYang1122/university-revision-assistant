# GitHub 发布前审查

**发布目标**为 GitHub 公开仓库 BabyYang1122/university-revision-assistant，版本 0.1.0。所有者于 2026-12-04 确认公开发布并采用 MIT 许可证，以 GitHub 用户名署名。

## 准备上传的文件

以下 24 个文件组成此次发布清单，包含已确认的 LICENSE。工作目录、安装 ZIP、样件及任何学生档案均在清单外。

```text
.gitignore
CHANGELOG.md
LICENSE
README.md
SKILL.md
adapters/chatgpt.md
adapters/claude.md
adapters/codex.md
adapters/gemini.md
adapters/universal.md
agents/openai.yaml
references/data.md
references/routine.md
references/sources.md
references/teaching.md
references/word.md
reports/acceptance.md
reports/release.md
scripts/ledger.py
scripts/word.py
templates/project.md
tests/mixed_slides.mjs
tests/release_check.py
tests/test_revision.py
```

## 安全审查范围和结果

- 候选仅含源代码、配置、说明及虚构测试代码。按文件名清单检查隐藏文件、链接与多余文件，检查凭据特征、密码赋值、邮箱、个人目录及失效的本地文档链接。人工核查示例课程与数据。脚本仅输出命中的文件与规则。候选目录无课程原件、个人学籍、个人学习记录、日志、数据库、环境配置或凭据文件。补充测试用虚构匹配串和空数据库验证扫描器确实会报警。
- 本次无 Git 历史可查。批准后要在独立的候选项目目录初始化，暂存与清单逐项核对，再查暂存差异及实际存在的历史。若使用已有仓库，须先检查全部拟公开历史。设置公开可见性前核对账户、仓库、文件和许可证；发现敏感资料先暂停。
- 运行时数据留在私人学期目录。SQLite 和 JSON 备份包含明文学习资料，保护程度取决于本机访问权限。共享项目可能让跨聊天的模型看到上传内容；各课文件推荐单独存放，要求技术隔离时使用不同私人容器。仅在学生授权下处理课件。
- 两个运行脚本不联网，不含上传功能，不捆绑第三方二进制或库源码。SQLite 来自 Python 标准库，Word 测试使用 python-docx 1.2.0 和 lxml 6.1.1。已核查直接依赖来源与版本，第三方软件按各自条件使用。课件测试另需宿主提供的 Artifact Tool、Sharp、JSZip。未执行覆盖所有平台与传递依赖的实时漏洞扫描，也未作第三方许可证法律审计。[python-docx 发布信息](https://pypi.org/project/python-docx/1.2.0/) · [lxml 发布记录](https://lxml.de/6.1/changes-6.1.1.html)

## 许可证、未决事项和授权

原创说明与代码采用 MIT，版权署名为 BabyYang1122。分发时保留版权与许可声明。使用者上传的课件与记录单独管理。[项目许可证](../LICENSE)

[验收报告](acceptance.md) 列出了全部 14 项。两组命令行测试、虚构混合课件的对象审查，以及两份 Word 逐页检查已完成。外部账户中的真实安装和定时送达、通用 OCR、音视频、复杂长文档和完整依赖漏洞审计仍有未验证项。静态检查可能遗漏未知凭据格式。GitHub 账户及发布权限需在授权后使用官方登录流程确认。

本次发布授权限于清单内的项目内容。发布时核对 Git 暂存清单、推送后的提交和远程可见性。
