# 开放环境配对评测

```bash
dcbo paired --manifest configs/mixed_open.json --case sphere --output work/paired.json
dcbo paired --manifest configs/mixed_open.json --case uav --output work/uav.json
```

同一实例和算法种子分别运行静态对照与动态场景。共享初始成员和单节点 FE 上限，按轮对齐。成员数和批大小会改变实际 FE 数，不能视为等总 FE 实验。每轮每个活跃节点执行一次 ask/tell。提前耗尽预算时拒绝整对结果。仅限可信串行算法、连续共享变量及按活跃节点均值计分的任务，或显式提供活跃节点评价接口的 DCBO-128。F28、DPLib 与离散分配沿用各自的静态评分。

## 事件

轮次从 1 开始，区间为 [start, start+duration)。允许不同事件重叠。节点编号从 0 开始。

| kind | 配置与行为 |
|---|---|
| join | target 初始缺席，在窗口内以独立随机状态加入，静态对照一直缺席 |
| exit | target 暂时退出，回归时随机初始化且继承剩余预算。其他节点继续使用原有状态 |
| topology | 活跃节点按编号组成路径，自己和邻居等权。正常全员使用原图，缺员时按编号重新连环 |
| loss | 每条有向消息以 magnitude 概率丢失。接收方按原权重融合零向量，发送方照常计费 |
| drift | 每维沿固定随机符号平移 magnitude 倍域宽，查询和评价均使用 clip(x−偏移)，保留原决策域 |

每个节点限一次成员事件，活跃节点至少两个。缺席或刚加入且尚无上轮输出的发送者没有消息。逐轮记录活跃集合、事件编号、累计 FE、累计发送数和本轮丢包数。示例中 0.65 为丢包概率，实际比例由当轮发送量和随机种子决定。

## 怎样判断恢复

组织者将静态对照的当轮中心放到动态场景当轮目标下重新评价，记为 static_on_live。fitness_gap 是动态中心相对该对照的成本增量。正数表示动态方案更差。评价不提供给智能体，也不计优化 FE。

每次事件开始或结束都重新分段，下一次变化截断当前窗口。stable_after_rounds 是从分段起点到连续 window 轮满足共识阈值的确认轮数。quality_after_rounds 使用 fitness_gap ≤ quality_margin × max(1, |static_on_live|)，默认容差 5%。joint_after_rounds 要求二者同时满足。未确认时记 null，不能填成 0。若 pre_consensus 为假，稳定时间表示首次达标或再达标所用时间，不能直接解释为已建立共识后的恢复时间。
