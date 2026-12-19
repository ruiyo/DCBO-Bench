# DCBO-Bench 使用指南

研究者可以沿着同一套调用方式，从优化数值函数切换到应用任务和多智能体决策。每个节点只能通过接口查询自己的局部函数、接收邻居消息。评价端保留全局目标、计数器和测试数据。

## 安装并运行

推荐 Python 3.11，在仓库根目录执行。

```bash
python -m pip install -e .
dcbo describe --case sphere --output work/sphere-info.json
dcbo run --case sphere --backend process --budget 1000 --seed 1001 --dataset-seed 2026 --trace-every 5 --output work/sphere.json
```

第一份 JSON 为实例说明，第二份包含最终解、各节点 FE、通信和轨迹。输出文件已存在时会拒绝覆盖。默认运行至预算耗尽。可加 `--stop-on-consensus --tol 0.001 --stable-window 5`，要求连续五轮达标后停止。只需要结果时可省略轨迹。进程模式每个节点单独启动一个 Python 进程，调用按顺序调度。它适合可信研究代码，无法隔离恶意提交。

## 选择数据集

| 命令或入口 | 需要准备的内容 | 共识对象 |
|---|---|---|
| `dcbo run --case F1` 至 `F28` | 先执行 `dcbo prepare-f28` | 100 维连续解 |
| `python -m dcbo_bench.reference --output work/index.jsonl` | 外部 Open-CDO V10.5.3.1 的项目根目录放入 PYTHONPATH | 128 个模板的公共解副本 |
| `dcbo run --case bbob-1` 至 `bbob-24` | 安装可选依赖 `python -m pip install -e ".[bbob]"` | 同一函数不同实例的折中解 |
| `dcbo run --case mrclam --root work/MRCLAM_Dataset1` | 原始或预处理数据目录 | 15 个地标的位置 |
| `dcbo run --case dplib --root work/pglib_opf_case5_pjm_2regions.m` | 先执行 `dcbo prepare-dplib` | 区域净交换功率 |
| `dcbo run --case uav` | 内置合成场景 | 会合位置和到达时间 |
| `dcbo run --case sensors` | 内置合成传感器环网 | 相邻节点共享的端点信号，各自保留偏置 |
| `dcbo run --case slots` | 内置图着色任务 | 完整时隙分配方案 |
| `dcbo run --case vmas --budget 32` | 安装 `python -m pip install -e ".[vmas]"` | 二维反馈控制器增益 |

参见[数值函数](../benchmarks/numerical/README.md)、[应用任务](../benchmarks/applications/README.md)和[多智能体任务](../benchmarks/multi_agent/README.md)。每个适配器都给出了变量、目标和使用范围。

## 接入自己的算法

```python
from functools import partial
from dcbo_bench.agents import LocalSearch
from dcbo_bench.problem import shifted_sphere
from dcbo_bench.runtime import run

problem = shifted_sphere(n=5, d=10, seed=2026)
factory = partial(LocalSearch, scale=0.12, mix=0.65)
result = run(problem, factory=factory, seed=1001, budget=1000, trace_every=10)
print(result["fitness"], result["disagreement"], result["communication"])
```

替换 factory 时，每个智能体构造函数接收 Node，本地方法 ask 返回一批候选，tell 接收局部函数值并返回一条可交换的决策向量。不得向智能体传入 problem。进程后端需要可导入的顶层类，并将运行入口放在 Python 主模块保护语句下。

## 后续实验

1. [开放场景](dynamic.md)提供静态对照、退出加入、拓扑变化、丢包与漂移的配对回放。记录每段内的共识确认时间和解质量恢复时间。
2. [元优化](meta.md)在训练任务中选择配置，冻结后进入留出测试。比较不同算法时固定实例、预算、终止条件和种子。
3. [竞赛联调](competition.md)可导出兼容公共 CDO SDK 的示例 ZIP。仅在本地运行本库生成的可信示例。

读结果时同时看适应值和共识误差。时隙任务还要看 feasible。静态通信量按消息数加传输个体数、再除以节点数计算，payload_bytes 单独报告有效载荷字节数。不同任务的目标量纲可能相差很大，应分别分析。

## 批量运行、恢复和汇总

```bash
python -m dcbo_bench.study --config configs/three_tracks.json --output work/study
python -m dcbo_bench.study --config configs/three_tracks.json --output work/study --resume
```

示例在三类任务上使用 1001、1002 和 1003 三个优化器种子。四个静态配置和一个复合扰动配置产生 15 份精简记录。其中三个动态记录各自包含一次配对对照，合计执行 18 条轨迹。算法为内置 LocalSearch。选择外部数据时，可以在 case 同层指定 root 和 dataset_seed。每个 protocol 都须指定单节点预算，包含 events 时使用配对运行器。

每完成一个种子，就用临时文件原子替换写入对应记录，保留指标、计数和恢复统计，省略全量向量和逐轮轨迹。中断后用同一份配置及 --resume 运行。已有结果将校验配置、实例名、种子和校验和，通过后跳过。单个目录仅允许一个写入进程。更换实现版本或外部依赖时请使用新目录，校验和不能证明软件版本一致。

summary.json 按配置分别汇报均值、样本标准差、共识率和成功率。时隙分配的成功率还要求无冲突。恢复时间单独列出确认次数、截断次数和已确认样本的条件均值，不能将其当作全体样本的无条件均值。输入、逐次结果与汇总文件一并保留，跨函数不合并原始目标值。
