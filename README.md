# Hoya Care Skill · 球兰养护卡片

[English](README_EN.md) | [MIT License](LICENSE) | [Skill](skills/hoya-care/SKILL.md) | [更新记录](CHANGELOG.md)

面向球兰收藏者的开源 Agent Skill。输入球兰学名、中文商品名或照片，生成可核查的品种考证、5 cm 两行手写标签、完整养护卡片，以及针对叶片观赏特征的精品控养方案。

## 安装与使用

克隆本仓库：
```bash
git clone https://github.com/raltscn/hoya-care-skill.git
```
将 `skills/hoya-care/` 整个目录（含 references、assets 和 LICENSE）安装到支持 [Agent Skills](https://agentskills.io/specification) 的客户端所指定的技能目录。也可让能够读取本地文件的 Agent 阅读 SKILL.md 并按需加载附属文件。各客户端安装路径不同，请以其当前文档为准。

示例请求：
- 紫罗兰球兰：生成完整养护图鉴，重点关注紫红发色、腹肌纹理、矮桩及银斑保持。
- 为某球兰生成标签，并给出花多多与好康多的单用、联合施肥方案。
- 我的盆内有 300 mL 基质，原水为 RO 水，目标短节间和厚叶；调整养护卡。

## 设计原则

- 核对接受学名、异名、园艺名及国内商品名；不把商品名当成已注册品种。
- 按物种生态和实际观赏性状分别制订普通养护、精品控养参数。
- 必填冬季最低建议温度、推荐及最低空气相对湿度；区分成株与幼苗、未服盆株。
- 肥料默认花多多（Peters）及好康多（Nutricote），验证现行区域产品、配方与释放周期；给出 g/L、稀释倍数、氮 ppm、频率、基质用量。
- 区分学术证据、权威园艺资料、种植经验、试养推断；不伪造精确最优参数。
- 只展示可靠的目标球兰植株、叶片及花图片，不展示原生环境图，不以其他品种替代。
- 本项目提供决策与记录模板，不自动执行浇水、施肥或购买操作。

## v1.1 新增：精品养成与图鉴输出

默认输出文字版图鉴，而非 AI 整图。先提供可复制的两行标签、可核实植株及花朵实拍、品种档案和温湿度下限，再给普通养护与精品控养对照、分目标参数、阶段验收及速查卡。原生环境仅用文字；花图若只有已确认原种参考，须醒目标明，不冒充该克隆。没有可靠照片即省略。

中文命名优先正式审定或权威文献名，其次国内通行商品名；主动纠正明显误写，只有缺少通行译名时才给注明性质的建议译名。保留采集/流通标记的不确定性。见 [命名规则](skills/hoya-care/references/taxonomy.md) 与 [精品控养](skills/hoya-care/references/precision-cultivation.md)。

精品养成重点：腹肌纹理、厚叶圆润、红紫/粉色发色、矮桩短节间、银斑和锦化稳定；每项目标给可操作参数、调整步骤、验收与停止条件。光照和肥料以可测量单位表示，不把经验阈值冒充实测最优。小红书文案为按需输出，不默认制作整张 AI 图片。

## v1.2 精准控养版
新增日夜空气/叶VPD、六类观赏性状模块、多目标冲突处理、阶段管理及可复核实验日志；Python计算器与自动化测试采用标准库。保留原有花多多/好康多互斥剂量和文字图鉴。见 [安装及平台说明](docs/install.md)、[来源复核](docs/source-audit-v1.2.md)。

下载：[豆包 ZIP](dist/hoya-care-doubao-v1.2.0.zip) · [通用 ZIP](dist/hoya-care-standard-v1.2.0.zip) · [单文件版](dist/hoya-care-single-v1.2.0.md) · [SHA256](dist/SHA256SUMS)。

构建：`python scripts/build_packages.py`；测试：`python -m unittest discover -s tests -v`。豆包ZIP根目录是SKILL.md；通用ZIP带hoya-care目录；无脚本平台可用合并Markdown。客户端实际执行仍需验收。

## v1.3 Codex 原生增强版
仅优先维护 Codex。新增技能界面元数据、本地 SQLite 收藏与观察档案、来源缓存/查阅日期、养护架实测区间匹配、自包含 HTML 养护图鉴。默认文字图鉴与 v1.2 计算/控养规则不变。个人数据显式授权保存于仓库之外，不自动提交或上传。

- [Codex 安装与升级](docs/install.md) · [本地收藏档案](skills/hoya-care/references/collection-data.md) · [养护架匹配](skills/hoya-care/references/rack-matching.md) · [HTML 图鉴](skills/hoya-care/references/html-atlas.md)。
- 运行 `python -m unittest discover -s tests -v`；`python scripts/build_packages.py --output build/v1.3.0` 生成标准 ZIP 与单文件参考。GitHub Actions 上传 v1.3.0 构建产物。旧 dist 下载为 v1.2 历史版本，豆包适配冻结。

## v1.4 收藏日常管理版（Codex）
新增 [日常管理](skills/hoya-care/references/daily-management.md)：本地批量导入预检/事务回滚/去重，持久化养护架测量及实际摆放，基于当前检查的养护清单，同类成熟观察的控养实验复盘，私人 HTML 总览与 JSON 导出。新库 schema 2；旧 schema 1 基础功能可继续使用，新功能需先显式备份迁移，绝不随技能自动迁移。没有实际数据时留空，示例或测试数据不属于个人档案。
构建：`python scripts/build_packages.py --output build/v1.4.0`；测试：`python -m unittest discover -s tests -v`。旧版安装包仅为历史归档。

## v1.5 视觉诊断与精准控养优化版（Codex）
新增 [实拍视觉诊断](skills/hoya-care/references/visual-diagnosis.md)、人工标注性状量化与历史照片比较、[传感器CSV](skills/hoya-care/references/sensor-data.md) 覆盖率/DLI/VPD计算、[实验复盘与个性化肥料](skills/hoya-care/references/adaptive-review.md)、离线收藏面板及多株描述统计。没有新增数据库迁移，私人侧文件仅授权本地使用。视觉诊断由 Codex 实际看图，脚本不自动识别/分割；不把数据变化当因果。
构建：`python scripts/build_packages.py --output build/v1.5.0`；测试：`python -m unittest discover -s tests -v`。

## v1.6 球兰本地可视化工作台（Codex）
新增可在 Windows 本地浏览器启动的交互工作台：收藏编辑与养护检查、实际位置与环境记录、历史照片并排人工标注、传感器CSV趋势、肥料核算、5cm两行标签批量打印。沿用 schema 2，不自动迁移；默认只读，明确授权才启用写入。照片仅在浏览器内处理，不发给服务端或云端；实际视觉诊断仍需在 Codex 中附图。

启动（在实际技能目录，替换为本人已有私有数据库路径）：
```powershell
py -3 scripts/hoya_workbench.py --db "D:/HoyaPrivate/hoya.sqlite3"
```
详细说明：[工作台使用手册](skills/hoya-care/references/workbench.md)。Python 3.10+ 标准库和现代浏览器即可运行。暂不实现实时设备接入及综合实验评分。构建：`python scripts/build_packages.py --output build/v1.6.0`；测试：`python -m unittest discover -s tests -v`。

## v1.7 Visual Workbench Pro · 可视化工作台增强版（Codex）

- 私有原图与标注档案：可选择独立授权目录，逐次确认保存；保留历史修订、SHA256 去重与并发版本检查，重新启动后载入、编辑并保存新版本。收藏库仍为 Schema 2。
- 半自动轮廓：用户选择叶内种子点、颜色容差；96方向径向颜色搜索给候选轮廓，人工确认后才计量。不是机器学习分割、品种鉴定或健康诊断。
- 拖拽养护架：只预选目标位置，实际摆放后确认保存；专业5 cm标签增加三种高度、份数与校准线。
- 传感器：按实际位置保存日摘要、数据覆盖率及原始CSV哈希，最长366日历史；同日冲突拒绝覆盖，缺失不插值。
- 增加真实 Chrome 浏览器自动验收脚本及 Windows/Linux CI；仍需本人本机照片、打印设备和 Codex 视觉能力最终验收。

启动（替换真实私有路径，档案目录需已存在）：
```powershell
py -3 scripts/hoya_workbench.py --db "D:/HoyaPrivate/hoya.sqlite3" --archive-dir "D:/HoyaPrivate/Archive"
```
默认只读；明确授权后添加 `--write`。也可使用 `scripts/start-workbench.ps1`。新档案文件只在确认保存后创建；不修改收藏数据库结构。请先读 [Pro 使用手册](skills/hoya-care/references/workbench-pro.md)。

构建：`python scripts/build_packages.py --output build/v1.7.0`；标准库测试：`python -m unittest discover -s tests -v`。真实浏览器测试（仅测试环境需 Playwright）：`python tests/browser_workbench.py`。本地视觉模型与实时硬件接入暂缓。

## 示例与贡献

[紫罗兰球兰（Violet，身份待确认）](examples/hoya-lacunosa-violet.md) · [验收用例](tests/acceptance.md)

欢迎通过 Issue/PR 补充可复核的品种证据、肥料原包装、对照栽培记录。请说明条件、样本、时间、来源；不要上传无授权图片或个人信息。

当前版本：1.7.0。按 MIT 开源。肥水参数为保守试养示例，不构成保证；图片及外部资料的权利归原权利人。
