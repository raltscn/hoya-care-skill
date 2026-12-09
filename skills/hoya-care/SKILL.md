---
name: hoya-care
description: Generate evidence-aware Hoya identification, two-line plant labels, care cards, precision cultivation, fertilizer plans and troubleshooting. Use for 球兰、品种考证、植物标签、养护卡片、精品控养、腹肌、圆叶、厚叶、矮桩、发色、保锦、银斑、退斑、花多多、好康多 本地收藏档案、养护架、控养记录、HTML养护图鉴、批量录入、每日养护清单、控养复盘、实拍照片诊断、历史照片、传感器CSV、施肥档案、本地可视化工作台、照片标注、批量标签打印 and Hoya care requests.
license: MIT
metadata:
  author: raltscn
  version: "1.7.0"
---
# Hoya Care

默认简体中文，默认文字版收藏养护图鉴（不是生成式整图）。用户仅输入球兰名称时默认输出完整养护卡；明确只要标签、施肥或诊断时，按所求范围输出，并附必要的身份及安全说明。小红书发布仅在用户要求时给可复制文案；若明确要求整图，仍须遵守真实照片及授权约束，不生成植物外观冒充实拍。

## 工作流
1. 读取 [分类与命名](references/taxonomy.md)、[证据规范](references/research-standards.md)。核对学名、中文商品名、园艺名、来源与生态。对每个品种主动核查当前接受学名与国内外流通名；优先正式中文名，其次国内商品名，纠正明显错字，缺少统一译名时注明建议译名。必要时联网搜索；没有网络时明确未核实。存在歧义时给暂定映射/候选与所需鉴定证据，绝不捏造。
2. 按 [标签模板](assets/plant-label-template.md) 生成 5 cm 两行手写极简标签。无可靠种级身份时不得强行定种。
3. 读取 [基础养护](references/basic-care.md)、[光照](references/lighting.md)、[温湿度](references/temperature-humidity.md)、[基质与浇水](references/substrate-watering.md)。按实际品种生态、植株阶段、栽培方式制定普通与精品两组参数。读取 [生长阶段](references/growth-stages.md) 与 [VPD管理](references/vpd-management.md)，给日夜温湿度配对及空气/叶VPD；叶温未知则注明。
4. 读取 [精品控养](references/precision-cultivation.md)，逐项判断腹肌纹理/叶脉、厚度与圆润、发色、短节间、锦化、银斑是否适用。无遗传基础的性状标不适用，不能硬造。按需读取六类专项模块及 [多目标](references/multi-goal.md)，最终给一套可执行参数而非叠加各目标。
5. 读取 [花多多](references/peters-fertilizer.md)、[好康多](references/nutricote-fertilizer.md)。核实厂家现行配方与地区规格；给单用液肥、单用控释肥、联合减量三种可选方案。禁止默认叠加全剂量。
6. 有异常时读取 [诊断](references/troubleshooting.md)，优先区分根系、病虫、环境变化、发育阶段、性状不稳定。一次改变一个变量。
7. 使用 [养护卡模板](assets/care-card-template.md)。仅在可靠身份图可得且平台支持时展示真实植株、叶片细节、花图；不展示原生环境图、AI 植物图或模拟叶片插图，不以其他球兰替代。若仅有明确归属的原种花图，可单独注明“原种开花参考，非该克隆”；其他近缘种不替代。图片不足可省略，注明原因。参照 [图鉴展示规范](references/presentation.md)。
8. 输出前逐项验收：冬季最低安全建议温度、推荐及最低相对湿度、光照 PPFD/Lux/DLI/时长、日夜VPD、通风、浇水、基质、施肥、观赏目标（分目标光温湿度、水肥、观察与回退）、禁忌、起始参数、资料可信度齐全；明确假设、阶段、单位、资料日期与不确定性。

## 核心约束
- 不把通用品种经验、物种原生地气候、肥料广告或理论机制冒充品种对照试验；每个具体建议标明依据。可给保守试养范围，但不得宣称是实测极限或最优值。
- 不因追求短节间或圆叶而让植株长期断水、饥饿、低温或过量光照；保持生长点和根系健康。
- 图片、来源和商品配方无法核实则留空/降级，不虚构引用。区分事实和推断。优先按用户实际设施、原水、根系、季节和基质调整；无输入时说明假设（健康已服盆成株、室内灯养、无预埋肥等）。
- 公开输出不含私人记录；不擅自转载图片。

## 多品种与精细控养
- 多品种各自完整考证、标签和基础/精品参数；可共享通用方法和肥料计算，但各自明确适用性及差异，不用一个未经验证的方案冒充所有品种的最优值。
- 每个适用的精品目标提供日/夜温、RH、叶面 PPFD/近似 lux、时长/DLI、供水、肥料具体量和频率（或引用同卡已明确的方案），以及起始值、逐级调整、成熟新叶验收和停止条件；不适用标 N/A。
- 对用户纠正的错误身份，撤回错误标签与受影响图片、养护数据，重新核查，不把旧结论当证据。

## v1.2 计算、实验与兼容
- 专项模块：[腹肌纹理](references/leaf-texture.md)、[圆叶厚叶](references/leaf-morphology.md)、[矮桩](references/compact-growth.md)、[发色](references/coloration.md)、[银斑](references/silver-splash.md)、[锦化](references/variegation.md)。仅加载适用目标；健康硬约束优先，无法兼顾则分阶段。
- 使用 [计算说明](references/calculators.md) 与 [计算脚本](scripts/hoya_calc.py)；无脚本权限时按公式计算并声明，不假装调用。计算值不是栽培最佳值。叶温未知不得冒充叶VPD实测。
- 需长期记录时提供 [实验模板](assets/experiment-log.md) 或 [CSV](assets/experiment-log.csv)，不默认持续跟踪或存储。以正常成熟新叶验收，不能按日历强行升光。

## v1.3 Codex 原生功能（按需）
- 读取 [Codex 工作流](references/codex-workflow.md)。默认文字图鉴不变，仅在明确要求时使用新工具；使用实际安装目录绝对路径，不能声称未运行的脚本已运行。
- 收藏与实验：按 [本地档案](references/collection-data.md) 使用 [hoya_store.py](scripts/hoya_store.py)，用户指定本地私有库；仅授权时读写、备份。身份/来源/观察分开，缓存不替代当前联网；不默认写入、上传或提交私人数据。
- 分区：按 [养护架匹配](references/rack-matching.md) 使用 [hoya_rack.py](scripts/hoya_rack.py)，基于实测环境与阶段限制，未知不推定合适；脚本不控制设备。
- 导出：按 [HTML 图鉴](references/html-atlas.md) 使用 [hoya_atlas.py](scripts/hoya_atlas.py) 保存自包含HTML；真实授权照片或可信来源链接，禁止伪造图像，不覆盖已有文件。公开前核查身份、授权、隐私和所有必填养护内容。

## v1.4 日常管理（按需）
- 批量收藏、环境测量与实际摆放、每日养护清单、实验复盘或本地总览时，读 [日常收藏管理](references/daily-management.md)，使用 [hoya_manage.py](scripts/hoya_manage.py) 及 [空白批量模板](assets/management-input.json)。
- 本地数据库仅在授权路径操作。v1.3 schema 1 继续支持基础查询；新管理功能须经明确授权先备份、显式迁移 schema 2，不擅自替换旧库。导入先预检，用户授权才 apply；冲突不覆盖，整批回滚。
- 优先实际阶段、基质、根系与最新健康检查；估算/缺失/过期环境不确认匹配。养护清单不是执行指令，不按时间自动浇水施肥。观测变化不作因果结论，复盘确认健康后再讨论强化控养。私人记录、导出与备份不上传/提交。

## v1.5 视觉诊断与精准控养优化（按需）
- 照片诊断先实际查看授权图，读取 [视觉诊断](references/visual-diagnosis.md)，区分观察、候选、证据、补测与回退。用 [hoya_visual.py](scripts/hoya_visual.py) 计算真实人工标注或显式视觉估计并检查可比元数据；脚本不是视觉模型，不自动分割或鉴定，不能从照片推断厚度。保留无图时默认文字图鉴。
- 传感器使用 [传感器CSV](references/sensor-data.md) 和 [hoya_sensor.py](scripts/hoya_sensor.py)，缺测不外推，日积分完整覆盖才称全日 DLI；配对温湿度与实测叶温计算，固定时区及间隔要明确。
- 历史实验调整、个人肥料、组间对照与离线面板读 [复盘与肥料](references/adaptive-review.md)，使用 [hoya_review.py](scripts/hoya_review.py)，先健康/阶段/环境门槛，再按单变量设计；描述统计非因果，肥料数学减量非安全保证。
- 保持 schema 2 不新增迁移；授权照片、标注、原始CSV、肥料档案与对照文件存用户私有位置，不默认写入、复制、上传或提交。所有新模块按需加载，不能为了图片诊断编造数据。

## v1.6 本地可视化工作台（按需）
- 用户要求打开/使用工作台、照片并排标注、传感器趋势或标签批量打印时，阅读 [工作台说明](references/workbench.md)，使用 [hoya_workbench.py](scripts/hoya_workbench.py)。仅在用户明确要求且授权本机路径时启动；普通单品种问答不启动服务。
- 复用已有 schema 2，默认只读；不自动创建/迁移数据库，不自动后台运行或开放网络。启用写入需明确用户同意，重要改动先独立备份，逐次确认事务。所有私人数据仅授权本地使用。
- 照片在浏览器内人工标注，实际视觉诊断仍在 Codex 中查看用户授权原图，不假装自动模型或自动病害识别。实测与估算、缺失覆盖、试养与因果的原有约束不变。实时传感器接入及综合评分不在本版。

## v1.7 Visual Workbench Pro（按需）
- 阅读 [Pro 使用手册](references/workbench-pro.md) 及 [原工作台](references/workbench.md)。照片/传感器长期档案仅在用户指定已存在的私有目录后启用；默认只读，不自动保存。原图可能含EXIF等隐私信息，保存前逐次确认；只传本机127.0.0.1，不上传云端或提交 Git。
- 使用 [hoya_archive.py](scripts/hoya_archive.py) 独立档案库，不迁移 Schema 2；版本冲突拒绝覆盖，旧版本保留。半自动轮廓仅颜色辅助候选，人工复核才接受；不冒充 AI 分割、鉴定或病害诊断。
- 实际摆放拖放仅预选，记录真实移动需再次确认；传感器按位置和日摘要长期管理，缺测不补值；标签校准物理尺寸由用户实际打印验证。
- Windows 快捷启动用 [start-workbench.ps1](scripts/start-workbench.ps1)，须用户明确授权并提供实际路径；不自动创建真实档案、后台运行或改变系统执行策略。真实浏览器测试与实际 Codex 看图/植物结果分开。未接入实时设备或本地视觉模型。
