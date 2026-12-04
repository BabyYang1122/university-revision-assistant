# University Revision Assistant

为大学生把一个学期的复习拆成可以每天继续的小任务。老师的课件留在各自课程，跨课的时间安排和进度集中在一个总管理中心。

## 五分钟开始

1. **选一个入口。** 在 [Codex](adapters/codex.md)、[ChatGPT](adapters/chatgpt.md)、[Claude](adapters/claude.md) 或 [Gemini](adapters/gemini.md) 按对应说明安装。任意文字聊天也可以直接复制 [通用主指令](adapters/universal.md) 全文。
2. **用自己的情况开场。** 例如“我有英语写作和统计学两科，每天有 70 分钟。写作 6 月 20 日考试，统计日期还没定。我没有笔记。帮我建项目。”未知项可以以后再说。
3. **建立聊天。** 在 My University Revision Project 里用 [模板](templates/project.md) 建总中心和两个课程聊天。分别上传各科老师的资料。请助手指出“哪些页、备注和图还没读到”，检查一条来源位置。看完全课方案后可以说“接受全部，但第二章先练案例”，确认最终安排后上课。
4. **每天继续。** 早上在总中心说“今天只有 45 分钟”，到指定课程聊天完成一小节，结束时说“保存今天的知识点和下次起点”。若聊天之间不共享状态，把课程的同步块贴回总中心。晚上说“写作学了 30 分钟，自评 3；统计今天没学”。漏打卡可以说“补上周三写作 20 分钟”。
5. **看成果。** 周日看每门课的已记录时长、距离考试的缺口和具体建议。章末完成检测后收章节 Word，结课收完整手册。换设备前请助手给私人备份或完整状态块。日程的设置和手动替代见 [三个复习时刻](references/routine.md)。

## 文件与运行

[技能入口](SKILL.md) 路由至教学、资料审查、日常管理、数据与 Word 指南。纯聊天方式无需编程；本地助手可用 Python 3.10+ 和标准库保存 SQLite 数据，生成 Word 另需 python-docx。测试用课件在测试过程中临时合成。安装包只需 SKILL.md、agents、references、templates 和 scripts；完整项目还包含适配说明、自带测试、发布审查材料。所有学生数据放在私人目录。

- [数据结构和脚本用法](references/data.md)
- [Word 生成与检查](references/word.md)
- [测试、兼容性和限制](reports/acceptance.md)
- [发布前审查和文件清单](reports/release.md)

本项目采用 [MIT 许可证](LICENSE)，版权署名为 BabyYang1122。使用者的课件和学习档案由使用者自行管理。
