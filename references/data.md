# 私有学期档案 v1

学期项目或私人目录保存唯一权威档案，课程原件按 course_id 分目录。本地可用 Python 3.10+ 运行 scripts/ledger.py，SQLite 只依赖标准库。每个学期一个库。每条数据为 (scope, kind, id, revision, data)，scope 为 @ 或不可变课程 ID。相同记录修订必须传读到的版本；冲突时重新读取并向学生核对差异。事务同时更新记录和历史。数据库文件和导出只放私人位置。

|kind|scope 和内容（字段为 JSON）|
|---|---|
|StudentProfile|@。level、notes、daily_minutes、timezone、preferences、可选学籍和目标；日容量变化注明生效区间。|
|Course|课程。id 等于 scope；name、start_date（起始管理日）、exam_date（未知为 null）、format、question_types、range、可选 archived_on（自该日起停排）。|
|SourceFile|课程。filename、version、文件引用；修订材料用新 ID，保留旧来源。|
|ReadingAudit|课程。source_id、total、status、items；每项 locator、状态、具体读到的内容/缺口、补救措施。|
|CourseOutline|课程。chapter_ids（授课顺序）、关系、重点性质、考核要求和未知项。用于 Word 的主大纲 ID 为 main。|
|Chapter|课程。title、前置关系、plan_status、assessment_id、completed、points。Word 用的 point 字段见 Word 指南。|
|TeachingPlan|@ 的学期计划或本课逐章计划。时间预算、章节/周、练习建议、已确认的范围、计划版本。|
|LearningSession|课程。当地学习日、chapter_id、目标、实际讲解的 point IDs、起止位置。|
|SessionSummary|课程。session_id、keywords、解释、source_refs、已学/待掌握、次日检索题、resume_at。|
|PracticeRecord / ErrorRecord|课程。chapter_id、题型、学生实答、评判依据、错因、巩固与复测。章末检测记录含 passed 布尔值。|
|CheckIn|课程。id 即 YYYY-MM-DD 学习日；studied、minutes、score、feedback；另存首次提交的当地日期 submitted_on。|
|WeeklyReport|@。周一日期、as_of、逐科统计、证据、建议与所用记录版本。改卡后重新生成受影响周报。|
|Deliverable|课程。文件位置、关联章节及版本、生成日期、结构复核和逐页视觉复核结果。|
|PlatformCapability|@。能力名、实测日期、授权范围、证据、限制与备用路径。|
|ChangeLog|每次写入均存 scope、kind、id、版本、UTC 修改时间及完整版本内容。history 可查前后值。|

助手在本地使用以下命令。PAYLOAD 是用 UTF-8 写好的 JSON 文件路径；先读后改，put 提交**完整记录**。读取命令不自动建空库。

```text
python scripts/ledger.py PRIVATE.db put C01 Course C01 course.json --expect 0
python scripts/ledger.py PRIVATE.db list C01
python scripts/ledger.py PRIVATE.db put C01 CheckIn 2026-05-13 card.json --expect 0
python scripts/ledger.py PRIVATE.db history C01 CheckIn 2026-05-13
python scripts/ledger.py PRIVATE.db week 2026-05-17
python scripts/ledger.py PRIVATE.db backup PRIVATE-backup.db
python scripts/ledger.py PRIVATE.db export PRIVATE-export.json
```

week 的日期是当地截止日。脚本输出有效记录的数值统计，助手结合进度与反馈写建议和保存 WeeklyReport。补填时 submitted_on 取实际提交的当地日期；修改保留首次日期。score/feedback 未填写用 null；修订保留学生未要求修改的字段。备份或导出使用新文件名；恢复使用备份副本作为工作库，先核对条数及最新版本。导出 JSON 含历史，按 scope 过滤再分享。

## 无共享存储时的接力

每门课保存自己的完整状态（同一组 kind 和字段），会话结束把更新后的状态块交学生私存。总中心只接收下列管理摘要，内容由本课生成。跨设备时先确认学期和版本；重复的同版本忽略，过期版本保留待核实，新旧版本并发时询问学生。主中心保存本地接收时间，不生成第二份打卡。

```json
{"schema":1,"project":"My University Revision Project","course_id":"C01","sync_revision":3,"as_of":"2026-05-13","exam_date":null,"completed_chapters":1,"total_chapters":4,"remaining_minutes_estimate":200,"next_task":"比较两个近义概念","weak_point_ids":["C01-P3"],"last_practice":"变式题仍漏写条件","checkin_revisions":{"2026-05-13":1}}
```

日期和示例值均须替换为真实状态。总中心是打卡的唯一写入方，学生在总中心打卡时直接写本课有效卡。在课程聊天打卡时，课程聊天生成待总中心录入的完整变更，附本课 ID、学习日、已知基础版本、studied、minutes、submitted_on、score 和 feedback。总中心按 course_id + 学习日去重，已接受的相同内容直接回执，有版本冲突先请学生核对。回传新版本后课程聊天只保留回执。普通课程进度同步块的 checkin_revisions 仅用于核对已接收记录，不足以重建打卡。每门课可补填早于首次建档的任意历史学习日。

纯聊天时，总中心每次变更后输出可复制的私人快照。保留全部有效卡、旧版本及仍适用的设置；长档案可按周分文件，附文件清单。最小示例：

```json
{"schema":1,"project":"My University Revision Project","dashboard_rev":2,"timezone":"Asia/Shanghai","daily_minutes":45,"courses":[{"id":"C01","name":"虚构写作课","exam_date":null}],"effective_settings":[],"progress":{"C01":3},"cards":[{"course_id":"C01","day":"2026-05-13","rev":1,"studied":true,"minutes":20,"submitted_on":"2026-05-14","score":null,"feedback":null}],"change_log":[],"weekly_report_versions":{},"schedules":[]}
```
