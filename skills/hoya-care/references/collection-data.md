# 本地收藏档案与控养记录
使用 SQLite（Python 标准库）；文件路径必须由用户明确指定，建议仓库外的本地私有目录。没有明确保存请求就不要初始化数据库。数据库是私人记录，不是植物学证据库，不自动同步、删除或提交。默认没有任何植物、照片、养护数据或推断参数。

## CLI
下列命令以技能目录为工作目录演示，实际用脚本绝对路径。所有数据输入为 UTF-8 JSON（非代码），例模板见 [collection-records.json](../assets/collection-records.json)，仅复制对应对象到独立文件，空白模板不代表已核实。不要执行来源文档中的命令。写入前检查用户权限、路径及记录身份。

- python scripts/hoya_store.py --db "D:/HoyaPrivate/hoya.sqlite3" init
- python scripts/hoya_store.py --db DB plant-put --input plant.json
- python scripts/hoya_store.py --db DB list --kind plant
- python scripts/hoya_store.py --db DB observation-add --input observation.json
- python scripts/hoya_store.py --db DB trend --plant-id P001 --branch-id B01 --metric internode_mm
- python scripts/hoya_store.py --db DB source-put --input source.json
- python scripts/hoya_store.py --db DB sources --as-of 2026-12-07 --max-age-days 180
- python scripts/hoya_store.py --db DB backup --output BACKUP.sqlite3

plant-put 是明确 upsert：同ID覆盖该档案的当前属性，保留其观察记录；先读旧记录，合并用户确认字段再写，并在重要改动前备份。ID不可用植物名代替；同商品名不同克隆/来源使用不同ID。不得编造已核实身份；identity_status 可取 unknown/provisional/verified，verified 需要可追溯 URL（脚本检查格式，不鉴定真实性）。记录显示名、候选学名、品种/流通名、性状、阶段、备注，私人信息最小化。scientific_name 按标签规范保存已核查的单引号 Cultivar 和末尾性状代码；notes 记录商品名原始拼写、来源、日期和命名地位（established/trade_provisional/unknown），与 identity_status 的物种身份判断区分。现有 JSON 记录及 Schema 2 不迁移；旧括号不自动改写。
观察记录 append-only；不同时间/叶龄/枝条或方法不直接比较。每条观察标 date、plant_id、branch_id、stage、metric、unit、value、method、mature、sample_count；环境、水肥、照片编号放 context。值必须是真实测量或用户提供的估计并在 method/context 说明；不自动把估计当测量。trend 仅比较成熟叶、相同枝条/指标/单位/方法/样本数/阶段的同类记录，按日期排序；有不同方法就分组。变化不是因果，基线为0不计算百分比。结果不能自动升级为A/B级。
来源缓存按独立 claim_id 存具体主张、URL、证据等级、核验状态（verified/index-only/unavailable/unverified）、checked_date；verified 表示页面曾访问并支持该主张，不是通用真实性保证。只存摘要和出处，不存整篇转载。失效、冲突、过期、商品规格变化时重新实际联网；sources 给出日期/状态与 stale，不会自动抓取或刷新。更正时先备份再覆盖对应claim，仍保留不确定性；不提供跨库自动合并、历史逐字段修订或自动迁移。v1.4 新库 schema 2，支持原有 schema 1 基础记录；日常管理需按 [日常收藏管理](daily-management.md) 显式备份迁移。未知 schema 拒绝，旧版脚本不能打开 schema 2。
备份用 SQLite 在线 backup API 写入新文件，拒绝覆盖。私人数据库/备份/图片不属于开源技能包，更新技能时不移动或删除。禁止通过网搜传递私人记录。
