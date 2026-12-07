# 品种知识库（开发预览）

先查 [数据目录](../data/README.md)；若能执行脚本，用安装目录下 [hoya_kb.py](../scripts/hoya_kb.py)，只读随包 JSON，不读写私人数据库，不联网、不自动添加记录。

```bash
python scripts/hoya_kb.py lookup "淡味西瓜皮"
python scripts/hoya_kb.py lookup "Hoya lacunosa"
python scripts/hoya_kb.py lookup "高斑雀斑"
python scripts/hoya_kb.py list
```

按精确归一化名称匹配：学名/带作者的学名/ID 是种级索引；商品名只返回候选及状态，不能据此认证实株。未知返回 unknown，不自动模糊匹配；多个结果全部返回。结果中 verified 仅指已核对的来源事实（不是植物身份认证）；过期资料需在线复核。查不到的品种走原有研究流程；网络不可用时说明日期与证据缺口。

当前50种基础物种仍不覆盖所有品种，不预填精确控养参数，不依据原生气候硬推室内阈值。生成卡片仍执行 SKILL 原有温湿度/VPD、肥水、分阶段、多目标与图片规范。优先读证据后调整，绝不覆盖用户的已有实株观察。此公开库与私人收藏/观察数据完全分离。

## 50种观叶基础库
- [物种索引](../data/species-index.md) 和 [观叶研究分组](../data/foliage-index.json) 可用于检索研究优先级。分组不是已证实叶片性状，不能直接输出为物种事实；需补原始形态描述或可靠图像、实株来源。没有明确生长型时保持未知。精准养护仍按原工作流和证据等级重新制定。分类异名不重复计数；不得仅凭未核实商品名确认身份。
