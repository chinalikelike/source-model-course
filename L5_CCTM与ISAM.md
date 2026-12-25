# L5 · CCTM + ISAM（化学传输与来源染色）

> 四段式：为什么需要 → 核心概念与输入输出 → 某区教学样例对照 → 动手练习与自测
> 学习日：D19—D22 ｜ 前置：L4 ｜ 关联：

---

## 1. 为什么需要这一模块

到 L4 为止，MCIP 气象、ICON/BCON 化学边界与 CRACMM3 排放三类输入都已就位。CCTM 负责把它们**在三维网格上按物理与化学方程推进**：平流、扩散、气相化学、气溶胶动力学与热力学、云过程、干湿沉降，输出每个网格每小时的物种浓度。

ISAM 则在此基础上给指定来源「染色」：对每一个标签复制一套示踪物种，与总物种经历相同过程，但排放只加在指定来源上。于是可以回答「监测点的 O₃、NO₂、一次 PM 里，本地排放 / 边界输入 / 初始场 / 其余过程各占多少」。**标签闭合偏差是判断 ISAM 运行是否可信的核心硬指标**（总验收 Q5）。

---

## 2. 核心概念与输入输出

### 2.1 CCTM 运行配置（`run_cctm_mouqu.csh` 关键项）

| 配置项 | 某区样例值 | 含义 |
|---|---|---|
| 机制与可执行 | `MECH=cracmm3`、`BLD_CCTM_v6_ISAM_gcc_cracmm3/CCTM_v6_ISAM.exe` | CMAQ v6.0 + CRACMM3 + ISAM 版 |
| 网格 | `GRID_NAME=MOUQU3KM`、`NX=NY=58`、`NZ=34`、`3 km` | 与 `GRIDDESC` 严格一致 |
| 并行与输出 | `NPROCS=8`、`NPCOL_NPROW="4 2"`、`OUTDIR=/home/ubuntu/data/cctm_out_mouqu` | 输出置于 WSL 本地盘，避免跨文件系统写盘瓶颈；主时间步 21.9 s → 9.1 s |
| 时段 | `START_DATE=2026-12-16`、`STTIME=010000`、`NSTEPS=600000`、`TSTEP=010000`、`NEW_START=TRUE` | 60 h、逐小时输出 |
| 物种输出 | `CONC_SPCS="ALL"`、`AVG_CONC_SPCS="ALL"`、`ACONC_BLEV_ELEV="1 1"` | **不支持 `PM25_TOT`**，必须写 `ALL` |
| 显式关闭 | `CTM_BIOGEMIS_BE/MG=N`、`CTM_WB_DUST=N`、`CTM_LNO_ONLINE=N`、`CTM_ABFLUX=N`、`CTM_USE_STAGE=N`、`KZMIN=N` | 无对应中国区地表输入，显式关闭；`KZMIN=N` 避开 PURB |
| 边界/排放 | `INIT_CONC_1=ICON_MOUQU3KM.nc`、`BNDY_CONC_1=BCON_MOUQU3KM.nc`、`GR_EMIS_001=EMIS_MOUQU3KM_20261216.nc`、`GR_EMIS_LAB_001=GRIDDED_EMIS` | 排放流标签必须与 ISAM 控制文件逐字一致 |
| 数值稳定 | `NH3=0.1 ppb` 清洁背景、`NETCDF4_CLASSIC` | 避免 CMAQ v6.0_alpha1 CKSUMMER 在 `NR_CKSUM=0` 时误判 NaN、避免 2 GB 限制 |
| 输出清理 | 执行前 `rm -f CCTM_*.nc CCTM_BUDGET_*.txt CTM_LOG_???.*` | 日志须在 `$OUTDIR` 生成，防止旧文件污染 |

### 2.2 ISAM 标签机制与控制文件

`cases/test_mouqu_3dom/isam_control_mouqu.txt` 真实内容：

```
TAG CLASSES     |ALL

TAG NAME        |ANTH
REGION(S)       |EVERYWHERE
EMIS STREAM(S)  |GRIDDED_EMIS

ENDLIST eof
```

- **四类标签含义**：`ANTH` = 本地人为排放（网格化清单，缺移动线源）；`BCO` = CAMS 边界输入；`ICO` = CAMS 初始输入；`OTH` = 其余过程。后三类由 ISAM 自动补齐。
- **v5.3+ 双处注册**：`isam_control` 中标签 + 运行脚本 `CTM_ISAM=Y`、`SA_IOLIST`、`ISAM_REGIONS`、`ISAM_NEW_START`；同时区域名必须在 `CMAQ_Control.nml` 的 `&Desid_RegionDef` 注册（如 `'ALL','ISAM_REGIONS','ALL'`）。仅设 `ISAM_REGIONS` 环境变量不生效，会报 `ISAM_STREAMS ... region not found in available emissions regions`（旧讲义第 6.4 节同一坑）。
- **输入流对应**：`EMIS STREAM(S)` 必须与运行脚本 `GR_EMIS_LAB_xxx` / `STK_EMIS_LAB_xxx` 完全一致；本案 `GRIDDED_EMIS` 与 `GR_EMIS_LAB_001` 对应。
- **区域掩码与地表文件**：`build_isam_regions.py` 生成单变量 `ALL=1` 全域 `GRIDMASK_MOUQU3KM.nc`；`build_lufrac_cro.py` 由 `DLUSE` 生成 40 层 one-hot `LUFRAC_CRO.nc`。两者都须随 `GRIDDESC` 重生成。
- **输出文件**：`CCTM_ACONC`（逐时平均总浓度）、`CCTM_SA_ACONC`（逐时平均标签浓度，变量形如 `<物种>_<标签>`）、`CONC`/`SA_CONC`、`CGRID`/`SA_CGRID`、`DRYDEP`/`WETDEP` 及对应 SA 文件。气体单位 ppmV，气溶胶 μg/m³。

### 2.3 标签闭合偏差怎么验（总验收 Q5）

以 `scripts/diag_cctm_mouqu.py` 的算法为准：

1. 从 `ACONC` 取总浓度 `tot`（层 1）；
2. 从 `SA_ACONC` 取四类标签 `<sp>_ANTH` + `<sp>_BCO` + `<sp>_ICO` + `<sp>_OTH` 求和 `sm`；
3. 对一次 PM 组分，先按 `PM_SPECS` 15 个物种（`ASO4I/J`、`ANO3I/J`、`ANH4I/J`、`AECI/J`、`APOCI/J`、`AOTHRJ/I`、`ASOATJ`、`AHOMJ`、`AORGCJ`）分别求标签和，再与 15 物种总浓度之和比较；
4. 计算相对偏差 `rel_diff_pct = 100 × mean(sm − tot) / max(1e-12, mean(tot))`，并检查 `ACONC` 与 `SA_ACONC` 全变量 `NaN=0、Inf=0`。

**判读**：闭合偏差接近 0 说明 ISAM 质量守恒链路成立；但**闭合成立 ≠ 结论可用**，还必须过「清单完备 + 边界真实 + 性能评估达标」三关。

---

## 3. 某区教学样例对照

| 指标 | 真实结果（`CMAQ_ISAM某区案例_运行结果核验.md`、`cctm_mouqu_diag.json`） |
|---|---|
| 运行 | 8 MPI + WSL 本地盘，4 h 59 m；有效逐时 **59 小时**（`2026350:010000` → `2026352:110000`），CONC/SA_CONC 含末时次 12:00，ACONC/SA_ACONC 至 11:00 |
| 末步越界 | `retrieve_time_de` 读 `MET_CRO_3D` 越界：MCIP 仅覆盖至 12-18 12:00，CCTM 写末个平均步需 13:00 气象场，属**时段边界而非计算失败** |
| 有限值 | ACONC NaN=0、Inf=0；SA_ACONC NaN=0、Inf=0 |
| 受体落格 | 某区受体点（坐标已脱敏）→ `row=29, col=30`，距格心约 1.4 km |
| 层 1 全域均值 | O₃ 0.017413 ppmV、NO₂ 0.013909 ppmV、SO₂ 0.001255 ppmV、CO 0.462148 ppmV；一次 PM 组分合计 3.269785 μg/m³；ASO4J 0.364531、ANO3J 0.327435、APOCJ 1.712757 μg/m³ |
| ISAM 标签（全域均值） | O₃：ANTH 0.000710 / BCO 0.010556 / ICO 0.002975 / OTH 0.003172，偏差 **−0.0000%**；NO₂：0.000356 / 0.010351 / 0.001511 / 0.001692，偏差 **+0.0000%**；一次 PM：ANTH **0.016463** / BCO **3.007858** / ICO 0.227524 / OTH 0.017422，偏差 **−0.0159%** |
| 判读 | ANTH 一次 PM 仅 0.016463 μg/m³、BCO 3.007858 μg/m³，与「清单仅含 5 类源、缺移动源道路线源、总排放约 9.5 g/s」一致；**不得用 ANTH 占比评价真实移动源贡献，不得写入 2026 主报告来源结论** |

> 早期 benchmark 对照：`CMAQ_ISAM/benchmark/isam_out/isam_summary.md`（2022-07-01 单日、8 进程 4,203.6 s、SA_ACONC 103 物种×5 标签 = 515 变量，61/102 物种完全闭合、87/102 <0.01%）。可用于理解标签原理，但**不是某区结论**。

---

## 4. 动手练习与自测

**练习（只读观察 / 独立副本）**
1. 只读打开 `run_cctm_mouqu.csh` 与 `isam_control_mouqu.txt`，逐项核对 `GR_EMIS_LAB_001=GRIDDED_EMIS` 与 `EMIS STREAM(S) |GRIDDED_EMIS` 的对应关系。
2. 读 `scripts/diag_cctm_mouqu.py`，用自己的语言复述 15 物种 `PM_SPECS` 的标签求和与闭合偏差算法。
3. 在独立副本中用 `cctm_mouqu_diag.json` 的实数手算一次 PM 的四类标签之和与相对偏差，核对是否得到 −0.0159%。

**自测**
- L5-1：ISAM 标签 `ANTH/BCO/ICO/OTH` 分别代表什么？为什么 `ANTH` 不等于「全部本地排放」？
- L5-2：ISAM 控制文件与运行脚本、区域定义之间有哪些必须一致的地方？
- L5-3：闭合偏差怎么验？为什么 O3/NO2 偏差为 0.0000%、PM 为 −0.0159%？
- L5-4：末步 `retrieve_time_de` 越界是不是计算失败？为什么？

**通过标准**：能准确复述闭合偏差计算步骤与真实数值（总验收 Q5 前半），并解释为何闭合通过仍不能解读定量来源贡献。

> 参考答案见 `自测题库与答案.md` L5 部分。
