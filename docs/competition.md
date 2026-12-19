# CDO 参赛接口与本地联调

生成的参赛包使用 [CDO 公共 SDK 对应版本](https://github.com/ruiyo/cdo-competition-benchmark/tree/7d38da7cd4b5c9af059197aaa45a9aaef9c19fbb)。包内仅有 submission.json 和 agent.py。SDK 由运行环境提供，不打包函数、权重矩阵、目标位置、原始训练记录或评分器。参赛端只获得本节点参数、局部评估结果、邻居消息和平台停止信号。

```bash
python -m dcbo_bench.submission --output work/example.zip
# 已执行元训练时，可只导出冻结的两个参数
python -m dcbo_bench.submission --model work/bbob.json --output work/frozen.zip
```

准备好上述版本的公共竞赛仓库，将其中的 tools 目录加入 PYTHONPATH。以下命令重新生成默认示例，在本机调用原 Session 和 SDK。F1 需要先执行 dcbo prepare-f28。

```bash
export PYTHONPATH="$PWD/../cdo-competition-benchmark/tools:$PYTHONPATH"
python -m pytest tests/test_submission.py -q
python -m dcbo_bench.competition --case sphere --transport jsonl
python -m dcbo_bench.competition --case F1 --budget 200 --transport binary
```

这里的预算是协议检查设置。各节点使用 SDK 的种子派生规则，可能与研究运行器的种子流不同。参与者以相同轮次调用共识检查，平台独立重算最终指标。不同平台的停止阈值、稳定窗口和通信限制需单独核对。默认示例以接口演示为目的，在大图上可能超出正式竞赛通信限额。

## 离线积分

`dcbo_bench.competition.rank_case(records, problem, seeds, budget=...)` 接收组织者保留的两次运行记录。外层键为提交名，内层键为两个约定种子。缺失运行记 0 分，格式或计数不一致时报错。默认每次都要求平均欧氏残差严格小于 0.001，消息数加传输个体数不超过节点数乘 300 万，FE 不得超预算。按两次适应值均值从小到大排名，合格者 m 人中第 r 名获得 m−r+1 分，同值使用平均名次。这里使用严格 FE 上限。评测服务若允许批次超出，需独立声明相应协议。

本地过程只运行由本库生成的可信示例。不要用该方式运行未知参赛代码。计分函数不验证记录来源，不接受参赛者自报分数。尚未发布在线 Codabench 赛题或更改现有竞赛。
