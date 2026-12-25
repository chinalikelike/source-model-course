# L4 · ICON/BCON 与排放（给 CCTM 备齐化学 inputs）

> 四段式：为什么需要 → 核心概念与输入输出 → 某区教学样例对照 → 动手练习与自测
> 学习日：D16—D18 ｜ 前置：L3 ｜ 关联：

---

## 1. 为什么需要这一模块

CCTM 求解的是「某个网格里，某种污染物在某一小时有多少」。除了 MCIP 气象场，它还必须知道三件事：

1. **起点**：模拟开始时域内各物种浓度（`ICON`，初始条件）；
2. **边界**：风从域外吹进来时带进来的浓度（`BCON`，边界条件）；
3. **源**：域内每小时排了多少、分别是什么化学物种（网格化排放 `EMIS`）。

三者缺一不可，且**物种表必须与 CRACMM3 化学机制完全对齐**。某区样板在打通这一步时，先后解决过 Lambert 反算公式、GRIB 缺测值、I/O API 头规范、292 物种全集对齐等 9 类问题。

---

## 2. 核心概念与输入输出

### 2.1 CAMS → ICON/BCON 的四步转换

```
CAMS ADS 三组 GRIB（gas / aero / surface）
   │ ① 按 long_name 核对 aermr 编号；自研 239 条映射表
   ▼
SpecDef_CAMS_to_CRACMM3.csv（A 直接 16 / B 模态族分配 12 / C 机理默认零值 211）
   │ ② grib_to_ioapi_cams.py：Lambert 反算 + 缺测置 NaN + 密度换算
   ▼
I/O API 逐 3 h 浓度场（NVARS=245 含 PRES，TFLAG 正确）
   │ ③ fill_cracmm3_species.py + hourly_iconbc.py：按 benchmark ICON 292 物种全集对齐；线性时间插值至逐小时
   ▼
fix_ioapi_header.py 修补头属性 → 292 物种逐小时文件（TSTEP=10000）
   │ ④ run_icon_bcon_mouqu.csh（ICON/BCON regrid）
   ▼
ICON_MOUQU3KM.nc（1 时次 × 34 层 × 246 变量；O3 0.04553 ppmV）
BCON_MOUQU3KM.nc（60 时次 × 34 层 × 246 变量；O3 0.04966 ppmV）
```

**三个关键坑**：
- Lambert 反算时 `x, y` 必须先除以地球半径 `R=6371200 m`，否则算出纬度 −90°、插值全部越界（O₃ 出现 −568 ppmV 负值）。
- GRIB1 缺测值 `3.4028e38` 须置 `NaN` 再插值，否则转 float32 溢出。
- 气溶胶从 kg/kg 转 μg/m³ 时，按气压层匹配 MCIP `METCRO3D` 的域平均 **`DENS`**（不是 `TEMP`，也没有 `TEMP` 变量），比理想气体近似更可溯源。
- 转换脚本统一在 WSL 运行：Windows 开发 Python 的 `netCDF4` 读中文路径失败。

**I/O API 头规范**：`NLAYS`（非 `NLAYERS`）、`VGLVLS` 长度 `NLAYS+1`、`GDNAM/UPNAM/FILEDESC/HISTORY/VAR-LIST`、`NVARS` 含 `PRES`，每个变量须有 `long_name`/`units`/`var_desc`（长度 16/16/80 补齐），否则 `DESC3` 报 `NC_ENOTATT(-43)`。

### 2.2 排放清单 → CRACMM3 网格化排放

`build_cracmm3_emissions.py` 把局方清单 **15 粗物种**转成 CMAQ 可读的 **29 物种 CRACMM3 排放文件** `EMIS_MOUQU3KM_20261216.nc`：

| 类别 | 处理方式 | 单位与守恒 |
|---|---|---|
| PM 5 类 | 映射为 `POC`/`PNO3`/`PSO4`/`PEC`/`PMOTHR` | g/s，PM 质量守恒 |
| `SO₂` / `NO` / `NO₂` / `CO` | 按 `desid_vars.F` 分子量换算 | moles/s |
| VOC 总量 | 按 2025 受体侧 VOCs 类别组成分种为 **22 个** CRACMM3 物种 | **84.29% 映射；卤代烃 15.7% 未映射显式披露** |

**换算基础**：`排放率(g/s) = 排放量(kg/日) × 1000 / 86400`；文件时间分配按典型日变化曲线（机动车双峰、餐饮午晚峰、工业 24 h 或一班制、扬尘白天 8—18 时），空间分配按经纬度落网格。

**清单缺口（R-22，必须披露）**：移动源尾气与道路扬尘因缺道路长度与坐标（长度 TODO），**未并入网格化排放**；烟囱参数（高度、内径、出口速度、温度）为行业经验假设；VOC 分种用受体组成代替排放源谱，属于显式假设，需做敏感性分析。

> **禁止循环论证**：不得用受体模型贡献反推线源再喂给 ISAM。

---

## 3. 某区教学样例对照

| 项目 | 真实路径与值 |
|---|---|
| 映射表 | `.../某区WRF-CMAQ-ISAM样板工程/data/cams_icbc/SpecDef_CAMS_to_CRACMM3.csv`（239 条） |
| 映射脚本 | `scripts/build_cams_cracmm3_mapping.py`、`scripts/grib_to_ioapi_cams.py`、`scripts/fill_cracmm3_species.py`、`scripts/hourly_iconbc.py`、`scripts/fix_ioapi_header.py` |
| 排放脚本 | `scripts/grid_emissions_58x58.py`（15 物种 g/s，73 源在域内）、`scripts/build_cracmm3_emissions.py`（29 物种） |
| 方法学依据 | `03_排放清单方法学与依据.md`：点源 3 高架 + 17 工业；移动源 12 条道路；道路扬尘 12 条；工地 12、堆场 17、加油站 3、汽修 2、餐饮 37 |
| 运行顺序 | 见 `CMAQ_ISAM某区案例_运行与诊断说明.md` 第五节（复现顺序 1—4） |
| 案例边界 | 本个例 IC/BC 与排放用于 **2026-12-16—18 技术链路验证**；2025 彩排沿用这套边界与排放属**占位**，化学评估仅作工程彩排，不进正式报告结论 |

---

## 4. 动手练习与自测

**练习（只读观察 / 独立副本）**
1. 只读打开 `SpecDef_CAMS_to_CRACMM3.csv`，数出 A/B/C 三类映射条数，指出 `aermr09` 与 `aermr10` 对应的物种及其 `long_name` 依据。
2. 读 `scripts/fix_ioapi_header.py`，列出它修补的 8 个全局属性与 3 个变量属性。
3. 在独立副本中把 `build_cracmm3_emissions.py` 的 VOC 映射比例打印出来，核对 84.29% 与 15.7% 的披露口径。

**自测**
- L4-1：ICON 与 BCON 分别是什么？数据来源是什么？为什么不能用 GFS 代替？
- L4-2：CAMS 全球预报的 `aermr` 编号为什么必须按 `long_name` 核对？239 条映射的三类含义是什么？
- L4-3：I/O API 头报 `NC_ENOTATT(-43)` 如何定位？`NLAYS`、`VGLVLS`、`VAR-LIST` 的规范是什么？
- L4-4：15 粗物种如何转成 29 种 CRACMM3 排放？为什么 ANTH 标签会显著低于 ICO/BCO？

**通过标准**：能画出 CAMS→ICON/BCON 四步与清单→CRACMM3 排放两条支路，并准确说明「84.29% 映射、卤代烃 15.7% 未映射」「缺移动源道路线源」两项必须披露的边界。

> 参考答案见 `自测题库与答案.md` L4 部分。
