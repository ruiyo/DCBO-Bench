# 应用任务

## UTIAS MRCLAM

采用 [MRCLAM](https://www.sr.utias.utoronto.ca/datasets/mrclam/index.html) 格式。请按原站许可自行获取数据。支持原始目录或 Stage 1–4 v0.1.0 预处理目录。现阶段已核验该包的合成数据，真实采集序列仍待验收。结果中保留来源标记与观测指纹。

```bash
dcbo run --case mrclam --root work/MRCLAM_Dataset1 --budget 5000 --tol 0.01 --stable-window 5 --stop-on-consensus --output work/map.json
dcbo run --case mrclam-range --root work/MRCLAM_Dataset1 --budget 5000
```

五台机器人在环网上各自估计 15 个地标的二维坐标，按编号 6–20 依次展平，范围为每轴 ±20 m。任务给定机器人位姿，未估计机器人轨迹。原始目录包含 Barcodes.dat、Robot1 至 Robot5 的 Groundtruth 和 Measurement 文件。按条码排除机器人间观测与未知目标，去除小于 0.02 m 的距离和无效值，航向解缠后线性插值，默认最大间隔 0.2 s，精确匹配直接保留。预处理目录读取 metadata.json 和 nodes/robot_1.npz 至 robot_5.npz。

每台机器人计算标准化距离残差与可选的环绕方位残差的 Huber 损失之和，再按本地观测取均值。尺度分别为 0.15 m 和 0.10 rad，Huber 阈值为 2。全局按机器人等权平均。地标真值只供组织者调用 `landmark_rmse(solutions, truth)`，返回 15 个地标的二维位置均方根误差。CLI 使用统一共识阈值，复现早期 0.01 阈值时调用 `run(p, tol=.01, budget=5000)`。

## DPLib 区域经济调度

使用 [DPLib 的 PJM 五母线两区域分区文件](https://github.com/LSU-RAISE-LAB/DPLib/blob/adf4dbc156fbca8ca054e1efc4f1fa4f26700c28/pglib_opf_case5_pjm/pglib_opf_case5_pjm_2regions.m)。从上游下载原文件并遵循上游许可。本库只读取数字表，校验 LF 规范化的 SHA-256，不执行 MATLAB 代码。

```bash
dcbo prepare-dplib
export DPLIB_CASE=work/pglib_opf_case5_pjm_2regions.m
dcbo run --case dplib --root "$DPLIB_CASE" --budget 5000
python -m pytest tests/test_applications.py
```

共享量 x 是区域 1 的净输出 MW。两区分别供应 600+x 和 400−x MW，各自按线性边际成本由低到高分配机组出力。机组上下限与联络线额定容量之和限定 x ∈ [−600, −80]。评价器将两区成本相加。最优点 x=−410，对应出力 190 和 810 MW，总成本 14810。此处将每区聚合为单节点，忽略网损、区内潮流、电压、无功和逐条线路约束，仅用于区域交换量共识，不能作完整 AC 或 DC OPF 结果使用。

## 合成多无人机会合

`dcbo run --case uav --budget 1000` 生成 5 个节点的平面任务。三个共享变量为会合点横纵坐标和归一化到达时间，均在 [−1,1]。时间映射为 t=2+1.5x₃。每架无人机从自己的位置匀速直飞，所需空速为地速减本地风速。代价为 t(0.2+空速平方) 加 100 倍超速量平方。速度限制是软约束。固定 seed 后调用 `rendezvous(epoch=k)` 会保持起点和速度上限，每个阶段风向旋转 60 度。任务使用无量纲简化模型，未包含避障、飞控或实飞数据。
