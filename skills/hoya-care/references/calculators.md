# 计算脚本与无脚本平台
Python 3.9+ 标准库，无外部依赖、无网络和写入操作。脚本位于 [hoya_calc.py](../scripts/hoya_calc.py)，可从任意工作目录执行：
- python skills/hoya-care/scripts/hoya_calc.py vpd --air 25 --rh 65 --leaf 23
- python skills/hoya-care/scripts/hoya_calc.py rh --air 25 --leaf 23 --target 0.8
- python skills/hoya-care/scripts/hoya_calc.py light --lux 11700 --factor 65 --hours 13
- python skills/hoya-care/scripts/hoya_calc.py light --ppfd 180 --hours 13
- python skills/hoya-care/scripts/hoya_calc.py liquid --npk 13 5 20 --dilution 4000 --liters 2
- python skills/hoya-care/scripts/hoya_calc.py crf --substrate-ml 300 --rate 0.8 --n 13

输出 JSON，字段单位在名称中。输入必须有限且合理，错误返回非零退出码；数值不代表推荐剂量或安全阈值。肥料计算的氧化物P₂O₅/K₂O与元素P/K区分；控释肥总含氮不是即时释放。光谱换算只适用于用户确认的白灯近似系数；不能用红蓝灯套默认值。自然变光用分段 DLI 求和，不用全天峰值。

不支持脚本的平台（包括部分豆包界面）按以下公式手工核对，绝不假装运行：
- 饱和水汽压及VPD见 [VPD](vpd-management.md)；反推RH不可行时报告，不自动截断。
- PPFD= lux/白灯系数；DLI=PPFD×h×0.0036。
- 水溶肥 g/L=1000/稀释倍数（1g兑D mL近似），称量g= g/L×水量L；N ppm=g/L×N百分数数值×10；P₂O₅、K₂O同理；元素P、K分别乘0.436、0.830。
- 控释肥g=基质mL/1000×g/L基质；总含N mg=颗粒g×氮百分数数值×10。
所有公式不推算肥水EC、控释肥日释放、实际蒸腾或最适环境。
