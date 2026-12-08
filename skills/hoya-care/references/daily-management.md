# Codex 日常收藏管理（v1.4.0）

本模块按需调用，不代替默认的单品种图鉴。只在用户授权时读取或保存私人库，显式指定仓库外的路径；没有实测资料则保留未知，不能把紫罗兰示例、历史试养参数或测试数据导入实际收藏。不自动浇水、施肥、控制设备、联网同步或设提醒。采用 Python 3.10+ 标准库。

## 初始化、兼容与迁移

命令示例以技能目录为当前目录；Codex 应使用安装目录内实际绝对路径。DB、BACKUP、INPUT、REPORT 为用户选择的路径。新建库 schema 2；v1.3 旧库 schema 1 仍可由原有 hoya_store.py 命令读取和编辑基础记录，但不能使用新日常管理功能。迁移前关闭其他正在操作库的应用，确认有权限和磁盘空间；经用户明确要求后执行：

- python scripts/hoya_manage.py --db DB status
- python scripts/hoya_manage.py --db DB init
- python scripts/hoya_manage.py --db DB migrate --backup BACKUP.sqlite3

迁移对 schema 1 先取得写锁，使用独立只读连接做一致性 SQLite 备份（新路径、拒绝覆盖），验证备份版本和完整性，然后在事务中创建增量表及索引、检查外键并更新 user_version；不删除或重写旧档案。失败回滚，保留已创建备份。schema 2 重复迁移不改数据；未知版本拒绝。旧 v1.3 脚本不能直接读 schema 2，若回退须使用独立 schema 1 备份，不覆盖当前库，迁移后新增数据不会自动回填旧库。不得在没有授权时自动迁移。技能更新不等于数据库更新。

## 批量导入

空白模板：[management-input.json](../assets/management-input.json)。用户提供真实数据后准备 UTF-8 JSON；各组为对象数组，未提供的组可省略。
- python scripts/hoya_manage.py --db DB import --input INPUT.json （默认预检，在内存副本中运行相同校验，不写原库）
- python scripts/hoya_manage.py --db DB import --input INPUT.json --apply （用户授权后正式导入，事务内重新检查）
返回各组 inserted/skipped 数；相同 ID 与完全相同的规范 JSON 重放跳过；已有不同内容的 ID 拒绝而不是覆盖；观察记录仅跳过规范 JSON 完全一致的记录。不能仅凭同名去重，不同母本/盆株有独立 ID。任一错误整批回滚。预检通过不保证期间没有其他写入，apply 会重新验证。plant/source 显式更正仍由 v1.3 store 命令完成，先核对与备份。新管理记录用新 ID 添加更正，保留原记录；同日最后录入的记录用于快照，不自动推断真实时序。

## 输入字段约定（非真实数据）

基础 plant / observation / source 沿用 [本地档案](collection-data.md)；position 与以下管理记录的 ID 使用字母、数字、下划线、连字符；日期 YYYY-MM-DD。以下仅展示字段，不能直接当成观察事实：
- position: position_id, name, notes(可选)。
- measurement: record_id, date, position_id, basis(measured/estimated), method（测点、仪器、时段）, measured（见 [养护架匹配](rack-matching.md) 的范围键，null 未知）。估算不用于确认匹配。
- profile: record_id, date, plant_id, stage, limits（同范围键）, basis（证据、当前健康基线、限制的来源）, grade(A/B/C/D)。试养区间不是生理安全阈值。
- placement: record_id, date, plant_id, position_id（null=未分配）；仅记录实际摆放，不自动搬动。
- check: record_id, date, plant_id, stage, substrate(unknown/dry/almost-dry/moist/wet), roots(unknown/healthy/concern), health(unknown/normal/concern), method, notes(可选)。根系无法判断填 unknown，不要求拔出健康植物检查。
- event: record_id, date, plant_id, event(water/liquid-fertilizer/controlled-release-fertilizer/repot/prune/light-change/other), water_ml/fertilizer_g/n_ppm(实际量，可省略或null), notes。记录已经发生的动作，不把计划伪造成已执行。
- experiment: record_id, date（基线日）, plant_id, branch_id, metric, stage, method, sample_count, goal, changed_variable, stop_conditions。同时在 observation 录入基线及后续成熟叶观测；变量和测量方法明确。只在健康、正常生长的植株开展强化试验。

## 日常养护清单与复盘

- python scripts/hoya_manage.py --db DB plan --as-of YYYY-MM-DD
- 可选 --check-max-age-days 0（默认仅当天检查作为当前观察）与 --measurement-max-age-days 7（默认养护架观测7天有效；这两个值是个人管理时间窗，不是植物生理阈值）。
- 当前植株状态使用现有 plant 档案；日期筛选只用于有日期的记录，并非历史档案全量重建。检查与当前阶段不一致、数据缺失/过期、测量为估算、未分配位置或没有养护范围时，不宣称适合；已知根系/健康问题优先诊断、暂停强化控养。
- 基质干/近干、健康正常且根系正常，才给“按实际基质与阶段复核浇水需要”，不是立即浇水指令。湿/润、未知、过期和根病先检查；不从上次浇水日期推出下次自动浇水。肥料仍依据阶段、已有肥料、包装、EC 与用户实际供肥方案，最后施肥日期只作为记录，不自动给到期剂量。
- python scripts/hoya_manage.py --db DB review --experiment-id EXP --as-of YYYY-MM-DD
复盘仅比较同一植株、枝条、指标、单位规范、方法、样本数、阶段的成熟观察，基线日需唯一记录、最新日期需唯一后续记录；缺基线/重复同日不猜测。输出差值及百分比（基线0不计算），当前健康未确认时建议先检查；变化不等于因果或验收成功。仍用 [实验模板](../assets/experiment-log.md) 核对健康与多变量干扰。

## 本地输出
- plan 可附 --html-output REPORT.html，生成离线 A4 可打印私人总览，不覆盖已有文件；默认只输出 JSON。
- python scripts/hoya_manage.py --db DB export --output EXPORT.json（完整结构化本地导出，拒绝覆盖；不等同 SQLite 备份，重新导入会按精确记录去重）。
- 单品种完整 HTML 图鉴仍走 [HTML 图鉴](html-atlas.md)，不能用总览代替。所有私人报告、数据库、JSON、照片仅存授权位置，不自动上传、公开或提交 Git。


发布构建只打包显式列出的技能文件，不递归包含用户自建 JSON/数据库/报告；仍禁止在技能包或公开仓库内保存私人资料。
