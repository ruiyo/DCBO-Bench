# 跨任务配置与冻结评测

第一版元优化基线使用离线网格搜索。可学习参数为本地随机搜索的初始扰动比例 scale 与邻域混合比例 mix，候选集合为 {0.04, 0.12} × {0.5, 0.9}。搜索与评测使用同一智能体实现。此基线不依赖 MetaBox，未实现神经策略训练。

```bash
python -m dcbo_bench.meta train --suite scale --model work/scale.json
python -m dcbo_bench.meta test --suite scale --model work/scale.json --report work/scale-test.json
python -m dcbo_bench.meta train --suite bbob --model work/bbob.json
python -m dcbo_bench.meta test --suite bbob --model work/bbob.json --report work/bbob-test.json
```

| suite | 训练集 | 留出测试集 | 节点预算 |
|---|---|---|---|
| scale | 5 节点，4 组偏移球函数 | 9 节点，配对数据种子 | 500 |
| bbob | F1–F18，每题 COCO 实例 1–5 分给五个节点 | F19–F24，相同分配规则 | 500 |
| dcbo128 | 96 个模板，480 个实例 | 32 个模板，160 个实例 | 各实例原值 |

scale 专门检验网络规模迁移，测试时沿用训练数据种子，部分局部偏移重合。BBOB 留出函数编号，未保证所有底层函数成分互斥。dcbo128 依赖外部原生成器，默认全量训练需 5760 次运行，测试 480 次。

训练种子为 1001–1003。每个实例与种子内对配置排序，先看是否达成共识，未达标时优先残差更小的解，再依次比较目标值和通信量。同名次取平均秩，平均秩最低的配置写入 JSON，完全平局沿用候选顺序。测试使用 2001–2003，核对任务组、实例键及优化器种子无交集，固定参数后输出每次结果和共识达成率。评价器不会跨函数直接平均适应值。模型文件应由研究者在测试前固定保存。
