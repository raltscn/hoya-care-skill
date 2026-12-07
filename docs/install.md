# 安装与跨平台
从仓库根目录运行 Python 3.10+：python scripts/build_packages.py --output dist 。无需第三方依赖。CI也生成同名构建产物。

- 通用 Agent Skills：hoya-care-standard-v1.2.0.zip 解压得 hoya-care/（SKILL.md、assets、references、scripts、LICENSE），将整个目录安装到平台技能目录。
- 豆包工作：hoya-care-doubao-v1.2.0.zip 的根目录直接有 SKILL.md。入口依客户端版本：技能管理 > 新建/导入本地技能；上传ZIP，如仅支持目录则解压并选含SKILL.md目录。[官方接入指南](https://open.doubao.com/document/doubao-developer-guide/skill-integration-guide)。部分部署需要企业管理权限；无法保证每个个人豆包版本支持导入。
- 无目录技能能力：hoya-care-single-v1.2.0.md 为合并的文本规范，提供给能读取长文档的平台，引用路径对应文中 Source 段；不需要执行脚本。若平台限制长度，先加载SKILL.md并按需提供其参考。
- 检查 SHA256SUMS；无脚本平台按计算器参考公式执行，不能声称运行了Python。无联网/图片检索时明确未核实，省略图片。不依赖 ChatGPT 专用卡片组件。
- 验收：输入“紫罗兰球兰，主目标保斑，次目标矮桩与紫红发色；25℃、65% RH”，应输出暂定标签、VPD约1.11 kPa（未测叶温）、基础与精品、互斥肥料、单一可执行参数、目标冲突与回退。实际客户端验收需由使用者完成，构建测试不能代替。
