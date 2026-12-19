# 多智能体交互共识任务

## 时隙分配 DCOP

`dcbo run --case slots --budget 1000` 默认使用 6 节点环和 3 个时隙。每个节点持有完整分配向量的一个副本。向量第 j 维表示分配给 j 的时隙，非负实数按 floor(x+0.5) 解码。局部损失等于本节点时隙开销加相邻冲突罚项的一半，每条边在总分中只计一次。单位冲突罚值为 1 加各节点最大开销之和。可通过 `allocation(n, slots, costs=..., links=...)` 传入非负代价矩阵和对称图。代码原生生成图着色实例，尚未接入 FRODO 文件。

评价器逐坐标取多数票，平票取最小编号。disagreement 是各副本相对该方案的元素不一致比例。consensus 表示解码后完全相同，feasible 表示投票方案无冲突。报告成功率时要求两者同时成立。连续向量距离和投票前的均值都不用于判定该任务成功。

## VMAS 导航

```bash
python -m pip install -e ".[vmas]"
dcbo run --case vmas --budget 32 --dataset-seed 2026
```

使用 [VMAS](https://github.com/proroklab/VectorizedMultiAgentSimulator) 1.5.2 的 navigation 场景，CPU、3 个智能体、开启碰撞。优化变量是所有智能体共用的 2×2 反馈增益，按行展开。每步将增益乘以各自目标位移，逐轴截断至 ±1。每个候选从同一随机种子重新开始，默认 10 步。返回本节点的终点距离，加每步平均重叠邻居数及 0.01 倍平均动作平方范数。全局对节点求均值。相同候选可复用仿真，调用仍逐节点计费。优化阶段仅交换增益，仿真世界由评价端管理。未修改或打包上游模拟器。
