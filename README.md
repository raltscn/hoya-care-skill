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
- 淡味西瓜皮：生成完整养护卡片。
- 高斑雀斑球兰的新叶银斑减少，如何排查并保斑？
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

## 示例与贡献

[淡味西瓜皮（暂定映射）](examples/hoya-callistophylla.md) · [高斑雀斑（未确认克隆）](examples/hoya-freckles-splash.md) · [验收用例](tests/acceptance.md)

欢迎通过 Issue/PR 补充可复核的品种证据、肥料原包装、对照栽培记录。请说明条件、样本、时间、来源；不要上传无授权图片或个人信息。

当前版本：1.0.0。按 MIT 开源。肥水参数为保守试养示例，不构成保证；图片及外部资料的权利归原权利人。
