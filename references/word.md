# 章节笔记与全课手册

在教学记录和综合检测均已保存后，按实际教过的知识点编辑，不抄整份课件。章末复核所有重要定义、条件、规则、例外、易混点、案例、考试表达、错题与出处。课程结束核对主大纲所有章节，按概念关系重组，合并重复事实并保留各章不同限定、例外与来源。用对照表或关系图说明真正有关联的内容。

**本地实现** 使用 scripts/word.py、python-docx 和本课 ledger。一个 Chapter 的 points 是对象数组。每项含 id、keyword、definition、explanation、sources，其他字段按真实教学填写 conditions、exceptions、confusions、cases、exam、errors、relations。可选字段均为字符串数组；不适用省略，有缺口注明。sources 为对象数组，每项含 source_id 与 locator，指向本课 ReadingAudit 中该 locator 已核验的条目（state 为“已读”）。同一个知识点在多章复用同一 id 和 keyword。主大纲 main 的 chapter_ids 决定范围；chapter.completed 为 true 且 assessment_id 指向该章已通过的 PracticeRecord。不要为了触发导出而填写虚假的检测结果。对照 LearningSession、SessionSummary 和 ErrorRecord 更新 points 再导出。

```text
python scripts/word.py PRIVATE.db C01 PRIVATE-output --chapter CH01
python scripts/word.py PRIVATE.db C01 PRIVATE-output --handbook
```

输出至私人目录，用新文件名保存修订。脚本生成和重新打开 Word，核对段落和表格。助手再与记录对读完整性、中文/英文字形、标题层级、图表（自带主题对照表；若内容需要图片，另插实际核验的图并检查关系与图注）。在有 Word、LibreOffice 或可信渲染服务且获准时逐页看分页、溢出、表格跨页和图片。记录已检查、失败、未验证项，修复后重验。文件不可读或未成功保存时不标为已交付。

无法运行脚本时用平台的真实 Word 导出并做相同复核。无文件输出时交付可粘贴到 Word 的全部标题、正文、表/图及出处，说明如何另存 DOCX，并将 Deliverable 标为“内容已交付，Word 待生成”。
