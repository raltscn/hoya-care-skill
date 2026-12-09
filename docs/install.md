# Codex 安装与升级（v1.7.0）
推荐在本地 Codex 中使用 $skill-installer 从 https://github.com/raltscn/hoya-care-skill 安装 skills/hoya-care；选择用户级全局技能，当前官方用户级目录示例为 ~/.agents/skills/，旧安装可能不同；实际路径由客户端返回。参考 https://developers.openai.com/api/reference/cli 。旧版先确认安装位置与版本，备份后安全更新完整目录，不重复安装；个人 SQLite 与照片单独备份，不能随技能目录覆盖。

更新后新会话执行 $hoya-care；检查 agents/openai.yaml、references、assets、scripts、LICENSE。若技能未识别，按当前 Codex 文档重新加载或重启客户端。官方资料：https://developers.openai.com/plugins/concepts/skills 。

测试：仓库根目录 `python -m unittest discover -s tests -v`（Windows 可用 py -3）。构建 `python scripts/build_packages.py --output build/v1.7.0`；标准ZIP内为 hoya-care/，含 Codex 元数据。CI 上传构建产物，检查 SHA256SUMS。单文件仅为文字参考，不含可执行脚本。旧 dist 仅为历史 v1.2.0；暂不维护豆包。

客户端实测：调用紫罗兰完整图鉴、VPD/肥料计算、临时私有SQLite记录与趋势、实测养护架匹配、无图片HTML导出；联网验证学名及商品名，不能联网时明确。安装/运行、代码测试、真实植物试养是不同验收层级。不要在公共仓库内创建真实私人档案。

## v1.7 Pro 工作台
按 [Pro 使用手册](../skills/hoya-care/references/workbench-pro.md) 启动已有 Schema 2 私有数据库，指定已存在且仓库外的私有档案目录 `--archive-dir`，默认只读。照片档案为独立 SQLite 文件，确认保存才创建；不迁移收藏库。Windows 可用 scripts/start-workbench.ps1（实际安装目录）。浏览器验收脚本 tests/browser_workbench.py 仅使用临时资料，测试环境需安装 Playwright 并具备 Chrome。实际本机照片、打印机物理尺寸及 Codex 诊断仍需单独验收。

## v1.6 本地工作台（历史说明）
按 [使用手册](../skills/hoya-care/references/workbench.md) 使用现有 schema 2 私有库，先只读启动 `py -3 scripts/hoya_workbench.py --db PRIVATE.sqlite3`（实际安装目录）。不自动建库或迁移。明确授权后可加 --write 启动逐次确认的录入；不暴露本地端口。真实浏览器验证导航、录入与预检、两张授权照片、人工标注、CSV覆盖、标签打印和 Codex 看图。未测试实际浏览器不得宣称完成客户端验收。

## v1.5 新功能验收
本次无需从 schema 2 迁移。用授权真实照片实际调用 Codex 视觉诊断；脚本测试仅核验手动标注、文件路径及比较规则，不代表诊断准确率。用临时CSV和档案验收 DLI/VPD 缺测覆盖、实验门槛、肥料及静态 HTML 面板。详见 [视觉诊断](../skills/hoya-care/references/visual-diagnosis.md) 与 [复盘](../skills/hoya-care/references/adaptive-review.md)。

## v1.4 数据库升级与验收
用户级技能更新不会自动迁移私人 SQLite。检查 schema，用户同意后为旧库指定新的独立备份路径再迁移；新库为空。按 [日常管理](../skills/hoya-care/references/daily-management.md) 测试导入预检/事务、养护架测量、清单、实验复盘、HTML/JSON导出。使用临时数据验收，不把测试数据写入真实收藏。

## v1.2 历史安装说明
# 安装与跨平台
从仓库根目录运行 Python 3.10+：python scripts/build_packages.py --output dist 。无需第三方依赖。CI也生成同名构建产物。

- 通用 Agent Skills：hoya-care-standard-v1.2.0.zip 解压得 hoya-care/（SKILL.md、assets、references、scripts、LICENSE），将整个目录安装到平台技能目录。
- 豆包工作：hoya-care-doubao-v1.2.0.zip 的根目录直接有 SKILL.md。入口依客户端版本：技能管理 > 新建/导入本地技能；上传ZIP，如仅支持目录则解压并选含SKILL.md目录。[官方接入指南](https://open.doubao.com/document/doubao-developer-guide/skill-integration-guide)。部分部署需要企业管理权限；无法保证每个个人豆包版本支持导入。
- 无目录技能能力：hoya-care-single-v1.2.0.md 为合并的文本规范，提供给能读取长文档的平台，引用路径对应文中 Source 段；不需要执行脚本。若平台限制长度，先加载SKILL.md并按需提供其参考。
- 检查 SHA256SUMS；无脚本平台按计算器参考公式执行，不能声称运行了Python。无联网/图片检索时明确未核实，省略图片。不依赖 ChatGPT 专用卡片组件。
- 验收：输入“紫罗兰球兰，主目标保斑，次目标矮桩与紫红发色；25℃、65% RH”，应输出暂定标签、VPD约1.11 kPa（未测叶温）、基础与精品、互斥肥料、单一可执行参数、目标冲突与回退。实际客户端验收需由使用者完成，构建测试不能代替。
