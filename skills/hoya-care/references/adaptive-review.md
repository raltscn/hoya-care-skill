# 个人控养复盘、肥料档案与本地面板
不改变 schema 2；照片标注、传感器原始CSV、肥料档案和分组对照采用用户授权的本地 JSON/CSV 侧文件，避免又一次数据库迁移。所有私人文件在仓库外，不自动保存、上传或提交。Codex仅在用户授权时读写，不自动控制设备。使用 Python 3.10+ 标准库。
## 历史实验辅助调整
python scripts/hoya_review.py adjust --db DB --experiment-id EXP --as-of YYYY-MM-DD
读取既有实验、成熟可比观察、最新健康检查和养护架匹配。健康未确认、阶段非稳定、环境不匹配、数据不可比较或有异常时阻止强化。即使无阻碍，也只提示与用户确认目标方向、基线及单变量调整，不能根据单株变化自动加光/减肥。先看[多目标](multi-goal.md)、[生长阶段](growth-stages.md)及[日常管理](daily-management.md)，确认叶温、供水、EC、既有肥料及光照剂量，再给具体方案与回退。数据只支持描述变化，不支持因果或最优参数。
## 花多多/好康多个人档案
使用 [fertilizer-profile.json](../assets/fertilizer-profile.json)；plant_id、date、mode(liquid/crf/combined/none)、water_type(RO/soft/hard/unknown)、basis 必填。liquid 对象：product、label_status(verified/unverified)、checked_date、npk([N,P2O5,K2O]百分数)、dilution、liters、frequency_basis；联合另给 single_use_dilution（独立方案倍数）。crf 对象：product、label_status、checked_date、substrate_ml、rate(g/L)、n(氮百分数)、release_label（实际标称周期/温度）；联合另给 single_use_rate。非选中方案 null；联合必须两项都低于各自独立供肥剂量浓度（液肥倍数更高，控释肥g/L更低），并核查频率、总量、已有颗粒、厂家限制，数学减量不代表安全。未知产品标签仅可算术演示，不给可执行施肥指令。
python scripts/hoya_review.py fertilizer --input PROFILE.json [--db DB --as-of YYYY-MM-DD]
输出具体称量与 ppm N 等算术结果，若提供DB读取实际已发生施肥事件；液肥已施用溶液氮量=实际水量L×ppm N（不等于根系吸收），控释肥仅总含氮量，不估计每日释放、不生成到期自动续肥。遵守 [花多多](peters-fertilizer.md) 和 [好康多](nutricote-fertilizer.md)。
## 本地收藏面板
python scripts/hoya_review.py dashboard --db DB --as-of YYYY-MM-DD --output DASHBOARD.html
读取当前收藏、环境匹配计数、检查事项、实验档案和观测差值，输出静态离线 HTML，拒绝覆盖、无网络脚本、转义文字；非实时交互界面，不公开私人档案。单品种图鉴仍使用原有HTML导出。
## 多株对照
python scripts/hoya_review.py groups --input GROUPS.json
使用 [group-comparison.json](../assets/group-comparison.json)；groups 含至少2组，各组 name、plants；每个 plant_id 只能出现一次，每株记录 before、after、before_date、after_date、mature=true、stage、method、sample_count，后四项须与同一比较条件一致（日期需递增）。独立样本单位为植株，不把一株多叶当多株。输出组内植株变化均值、中位数、样本标准差（n=1未知）、最小最大，百分比性状用百分点。记录相同观察时长、同源植株、同期对照、分配方式、环境与干扰变量；脚本不检验这些生物学条件，不提供显著性、因果或最佳阈值。
## 季节性策略
按室内实测与实际生长阶段，不按月份机械套温度；冬季检查冷湿、低温停长及光照变化，保根优先，夏季监测叶温、VPD、通风、控释肥释放风险；过渡季逐项调整。以物种证据、设施及健康基线为约束，不使用固定增减比例，不强制冷凉或日夜温差。若自然光变化先补测DLI，再决定灯时长/强度。此为策略规范，未实现自动季节预测。
