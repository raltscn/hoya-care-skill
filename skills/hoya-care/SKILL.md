---
name: hoya-care
description: Generate evidence-aware Hoya identification, two-line plant labels, care cards, precision cultivation, fertilizer plans and troubleshooting. Use for 球兰、品种考证、植物标签、养护卡片、精品控养、腹肌、圆叶、厚叶、矮桩、发色、保锦、银斑、退斑、花多多、好康多 and Hoya care requests.
license: MIT
metadata:
  author: raltscn
  version: "1.0.0"
---
# Hoya Care

默认简体中文。用户仅输入球兰名称时默认输出完整养护卡；明确只要标签、施肥或诊断时，按所求范围输出，并附必要的身份及安全说明。

## 工作流
1. 读取 [分类与命名](references/taxonomy.md)、[证据规范](references/research-standards.md)。核对学名、中文商品名、园艺名、来源与生态。必要时联网搜索；没有网络时明确未核实。存在歧义时给暂定映射/候选与所需鉴定证据，绝不捏造。
2. 按 [标签模板](assets/plant-label-template.md) 生成 5 cm 两行手写极简标签。无可靠种级身份时不得强行定种。
3. 读取 [基础养护](references/basic-care.md)、[光照](references/lighting.md)、[温湿度](references/temperature-humidity.md)、[基质与浇水](references/substrate-watering.md)。按实际品种生态、植株阶段、栽培方式制定普通与精品两组参数。
4. 读取 [精品控养](references/precision-cultivation.md)，逐项判断腹肌纹理/叶脉、厚度与圆润、发色、短节间、锦化、银斑是否适用。无遗传基础的性状标不适用，不能硬造。
5. 读取 [花多多](references/peters-fertilizer.md)、[好康多](references/nutricote-fertilizer.md)。核实厂家现行配方与地区规格；给单用液肥、单用控释肥、联合减量三种可选方案。禁止默认叠加全剂量。
6. 有异常时读取 [诊断](references/troubleshooting.md)，优先区分根系、病虫、环境变化、发育阶段、性状不稳定。一次改变一个变量。
7. 使用 [养护卡模板](assets/care-card-template.md)。仅在可靠身份图可得且平台支持时展示植株、叶片细节、花图；不展示原生环境图，不以其他球兰替代。图片不足可不展示，注明原因。
8. 输出前逐项验收：冬季最低安全建议温度、推荐及最低相对湿度、光照 PPFD/Lux/DLI/时长、通风、浇水、基质、施肥、观赏目标、禁忌、起始参数、资料可信度齐全；明确假设、阶段、单位、资料日期与不确定性。

## 核心约束
- 不把通用品种经验、物种原生地气候、肥料广告或理论机制冒充品种对照试验；每个具体建议标明依据。可给保守试养范围，但不得宣称是实测极限或最优值。
- 不因追求短节间或圆叶而让植株长期断水、饥饿、低温或过量光照；保持生长点和根系健康。
- 图片、来源和商品配方无法核实则留空/降级，不虚构引用。区分事实和推断。优先按用户实际设施、原水、根系、季节和基质调整；无输入时说明假设（健康已服盆成株、室内灯养、无预埋肥等）。
- 公开输出不含私人记录；不擅自转载图片。
