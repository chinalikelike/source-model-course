# L3 · MCIP（WRF 气象 → CMAQ 气象驱动）

> 四段式：为什么需要 → 核心概念与输入输出 → 某区教学样例对照 → 动手练习与自测
> 学习日：D12—D15 ｜ 前置：L2 ｜ 关联：

---

## 1. 为什么需要这一模块

WRF 输出的是气象学格式的 `wrfout`（netCDF，变量如 `T2`、`Q2`、`U10`、`PBL`、`DENS` 的某些派生量），而 CMAQ 只认 **I/O API 规范的 netCDF**（带 `TFLAG`、`GDNAM`、`VGLVLS`、`VAR-LIST` 等全局属性，变量按 `[TSTEP,LAY,ROW,COL]` 排列）。MCIP（Meteorology-Chemistry Interface Processor）就是两者之间的**格式与物理量翻译器**。

同时，MCIP 是把「WRF 域中心是否对准受体点」这件事最终坐实的地方：所有落格、经纬度范围、边界层诊断都以 `GRIDCRO2D` 为准。

---

## 2. 核心概念与输入输出

### 2.1 输入与输出

- **输入**：`wrfout_d03_*`（最内层 3 km）、`namelist.mcip`（经 `fort.8` 链接）、`GRIDDESC` 空模板（经 `fort.4` 链接）、`wrfout` 逐文件链接到 `fort.10+`。
- **输出**（8 个 I/O API 文件，环境变量逐个指定）：

| 文件 | 角色 |
|---|---|
| `GRIDDESC` | 网格描述：投影、原点 `XORIG/YORIG`、格距、行列数、层数 |
| `GRIDCRO2D` | 交叉点二维经纬度与地形高程 —— **验收受体点落格的第一个文件** |
| `GRIDBDY2D` / `GRIDDOT2D` | 边界二维 / 点阵二维网格信息 |
| `METCRO2D` | 交叉点二维气象：`PBL`、`WSPD10`、`WDIR10`、`TEMP2`、`HFX` 等 |
| `METCRO3D` | 交叉点三维气象：`DENS`（空气密度）、`TA`（温度）、风场、湿度等 |
| `METDOT3D` / `METBDY3D` | 点阵三维 / 边界三维气象 |

> **重要变量名辨析**：MCIP 的 `METCRO3D` 空气密度变量是 `DENS`、温度是 `TA`，**没有 `TEMP`**。本案例把 CAMS 气溶胶 kg/kg 转 μg/m³ 时按气压层匹配域平均 `DENS`，比理想气体近似更可溯源。

### 2.2 I/O API 头规范（为什么 `DESC3` 会报 `NC_ENOTATT(-43)`）

写 I/O API 文件必须满足：全局属性 `NLAYS`（**不是 `NLAYERS`**）、`VGLVLS` 长度为 `NLAYS+1`、`GDNAM`（16 字符补齐）、`UPNAM`、`FILEDESC`、`HISTORY`、`VAR-LIST`（每个变量 16 字符补齐）、`NVARS` 含 `TFLAG` 之外的变量数；每个变量须有 `long_name`（16）、`units`（16）、`var_desc`（80）补齐，否则读盘报 `NC_ENOTATT(-43)`。修补脚本见 `scripts/fix_ioapi_header.py`。

### 2.3 `namelist.mcip` 关键项（某区样例值）

```
&USERDEFS
 ioform = 1,           lpv = 0,  lwout = 0,  luvbout = 1
 mcip_start = "2026-12-16-01:00:00.0000"
 mcip_end   = "2026-12-18-12:00:00.0000"
 intvl = 60
 coordnam = "LamCon_29N_120E"
 grdnam   = "MOUQU3KM"
 btrim = 0,  wrf_lc_ref_lat = XX.XX,  makegrid = 1   # 坐标脱敏占位
```

### 2.4 exit 103 的定位与处置（总验收 Q3）

**真实事故**：d03 从 `i/j_parent_start=16` 修到 `36` 后重跑 WRF 成功，但 MCIP 首次重跑失败（`exit 103`）。

- **根因**：`run_mcip_3dom.sh` 只清理 `fort.*`、`GRIDDESC`、`*.log`，**没有删旧 `.nc`**。旧 `GRIDCRO2D` 的 `XORIG=-267000` 与新 `-87000` 冲突，程序在 `OUTGM3IO` 处中止。
- **处置**：清理输出目录中旧 `*.nc`（`rm -f *.nc`）后重跑，得到 `NORMAL TERMINATION`。
- **定位顺序**：① 看 `mcip.log` 末尾定位中止子程序（如 `OUTGM3IO`）；② 核对 `GRIDDESC` 的 `XORIG/YORIG` 与旧 `GRIDCRO2D` 是否一致；③ 检查是否残留旧 `.nc`；④ 确认 `fort.10+` 链接的 `wrfout_d03_*` 是否属于本次域与时段；⑤ 重跑并核对 `TFLAG` 时次与网格范围。

> **纪律**：这是**独立输出目录的临时产物清理**，与 `GFS数据目录` 清理冻结是两回事；不得把「清理 MCIP 旧输出」泛化到 GFS数据目录。

---

## 3. 某区教学样例对照

| 指标 | 真实值（来自 `cases/test_mouqu_3dom/mcip_out/` 与 `mcip_气象诊断结论.md`） |
|---|---|
| 网格 | `MOUQU3KM`，58×58，3 km，34 层；经纬度范围已脱敏 |
| GRIDDESC | `XORIG=-87000`（修正前 `-267000`） |
| 时次 | 60 小时（2026-12-16 01:00 → 12-18 12:00）；输入 WRF 三层 61 帧 |
| PBL | 均值 322.7 m；5% 分位 47.6 m；95% 分位 755.4 m；白天均值 270.8 m、夜间 359.9 m |
| 10 m 风速 | 均值 2.771 m/s；静风（<0.5 m/s）格占比 1.86%；静风格 >30% 的时次 0 小时 |
| 2 m 气温 | 均值 277.3 K（约 4.2 ℃） |
| 诊断脚本 | `scripts/diag_mcip_mouqu.py` → `mcip_逐时气象诊断.csv`、`mcip_诊断汇总.json`、`mcip_气象诊断结论.md` |
| LUFRAC_CRO | MCIP 无 `LUFRAC_CRO` 时，由 `scripts/build_lufrac_cro.py` 从 `DLUSE` 生成 40 层 one-hot 文件（头属性 `NLAYS=40`、`GDNAM=MOUQU3KM`） |

**注意历史文档口径**：`mcip_气象诊断结论.md` 与 `00_总体技术方案.md` 中的「域中心不在某区」「排放网格 88×88 不符」等描述，对应的是 **d03 修正前 / 排放网格化前** 的中间状态；修正后真实状态见上表及 `CMAQ_ISAM某区案例_运行与诊断说明.md`。教学时务必按时间与证据链区分，不可把旧诊断结论当成最终结论。

---

## 4. 动手练习与自测

**练习（只读观察 / 独立副本）**
1. 只读打开 `cases/test_mouqu_3dom/mcip_out/GRIDDESC` 与 `GRIDCRO2D.nc` 的属性，核对 `XORIG=-87000` 与经纬度范围，确认某区受体点（坐标已脱敏）在域内。
2. 读 `scripts/diag_mcip_mouqu.py`，说明它从 `METCRO2D` 读取了哪些变量、`PBL均值` 与 `静风格占比` 如何计算。
3. 在独立副本里模拟 exit 103：保留一份旧 `GRIDCRO2D`（不同 `XORIG`）再跑同一脚本，观察冲突发生点（**不得对现网目录操作**）。

**自测**
- L3-1：MCIP 的输入、输出各是什么？为什么要过 MCIP 而不能把 `wrfout` 直接给 CCTM？
- L3-2：`GRIDCRO2D`、`METCRO2D`、`METCRO3D`、`LUFRAC_CRO` 各自的角色？
- L3-3：一次 MCIP exit 103 怎么定位与处置？（总验收 Q3）
- L3-4：I/O API 头中 `NLAYS`、`VGLVLS`、`VAR-LIST` 各有什么规范？`DESC3` 报 `NC_ENOTATT(-43)` 通常缺什么？

**通过标准**：能独立复述 exit 103 五步定位顺序，准确区分「MCIP 输出目录清理」与「GFS数据目录清理冻结」，并说明 `DENS`/`TA` 的变量名口径。

> 参考答案见 `自测题库与答案.md` L3 部分。
