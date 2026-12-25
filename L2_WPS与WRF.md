# L2 · WPS → WRF（把 GFS 变成三维气象场）

> 四段式：为什么需要 → 核心概念与输入输出 → 某区教学样例对照 → 动手练习与自测
> 学习日：D8—D11 ｜ 前置：L1 ｜ 关联：

---

## 1. 为什么需要这一模块

GFS 是 0.25° 的全球粗网格气象，CMAQ 要的是 3 km 城市尺度、逐小时、含边界层与地表单量的三维气象场。中间必须有人**定义网格、解码气象、插值、积分物理方程**——这就是 WPS 与 WRF 的分工。

这一步也是最容易「跑通了却算错地方」的环节：某区曾因 d03 域中心偏移约 180—200 km，使受体点落在模拟域外，白白跑完三层 WRF 与 MCIP。

---

## 2. 核心概念与输入输出

### 2.1 WPS 三步与 WRF 两步

| 步骤 | 程序 | 输入 | 输出 | 物理/数据含义 |
|---|---|---|---|---|
| ① 静态地理 | `geogrid.exe` | 地形/土地利用静态数据、`<code>namelist.wps</code>` 的 `&geogrid` | `geo_em.d01.nc` / `d02` / `d03` | 定义三层嵌套网格、投影、地形高程、土地利用类别 |
| ② 气象解码 | `ungrib.exe` | `.wrfready`（GRIB2）+ `Vtable.GFS` | `FILE:YYYY-MM-DD_HH` | 把 GRIB2 消息按 Vtable 映射为 WPS 中间格式；缺 2m/10m/土壤会在此或 `real.exe` 暴露 |
| ③ 水平插值 | `metgrid.exe` | `geo_em.d0X` + `FILE:*` | `met_em.d0X.YYYY-MM-DD_HH:00:00.nc` | 把气象场水平插值到各嵌套域网格 |
| ④ 初边界生成 | `real.exe` | `met_em.d0X_*` + `namelist.input` | `wrfinput_d0X`、`wrfbdy_d01` | 垂直插值到模式层、生成初始场与 d01 侧边界 |
| ⑤ 数值积分 | `wrf.exe` | `wrfinput_d0X`、`wrfbdy_d01` + TBL | `wrfout_d0X_*`（逐时） | 求解大气动力与物理过程，输出三维逐时气象场 |

**关键分工**：`real.exe` 是「准备初边界」，不积分；`wrf.exe` 才是「造虚拟天气」。MCIP 只读 `wrfout_d03_*`。

### 2.2 `namelist.wps` 关键参数（某区样例值）

```
&share
 max_dom = 3,  interval_seconds = 21600        ! 6 h 一帧 GFS
&geogrid
 parent_id         = 1, 1, 2
 parent_grid_ratio = 1, 3, 3
 i_parent_start    = 1, 13, 36                  ! d03 必须在 36，不能是 16
 j_parent_start    = 1, 13, 36
 e_we              = 55, 91, 61                 ! 网格点数（格心数比它少 1）
 e_sn              = 55, 91, 61
 dx = dy = 27000                                ! d01 27 km；d02 9 km；d03 3 km
 map_proj = 'lambert'
 ref_lat = XX.XX, ref_lon = XXX.XX   # 脱敏占位
 truelat1 = XX.XX, truelat2 = XX.XX, stand_lon = XXX.XX   # 脱敏占位
 geog_data_path = 'GFS数据目录/WPS_GEOG/WPS_GEOG_LOW_RES'
```

### 2.3 `namelist.input` 关键参数（某区样例值）

```
&time_control  run_hours = 60, history_interval = 60,60,60, frames_per_outfile = 1,1,1
&domains       time_step = 150, max_dom = 3, e_vert = 35,35,35, p_top_requested = 5000
               num_metgrid_levels = 34, num_metgrid_soil_levels = 4
               dx = 27000, 9000, 3000
               i/j_parent_start = 1, 13, 36,  parent_grid_ratio = 1, 3, 3
&physics       physics_suite = 'CONUS'        ! 其余物理项 -1 由套件统一指定
               radt = 27, 9, 3,  num_soil_layers = 4,  sf_urban_physics = 0,0,0
&bdy_control   specified = .true., .false., .false.;  nested = .false., .true., .true.
```

**数字辨析（容易记混）**：
- `e_we/e_sn = 61/61` 是 d03 的**网格点数**（60×60 格心）；MCIP 裁剪后为 **58×58**。启动留言蓝图中的「三层域 58×58」指 MCIP 输出，不是 WPS/WRF 的 `e_we/e_sn`。
- `num_metgrid_levels = 34` 是 GFS 输入气压层数；`e_vert = 35` 是 WRF 模式垂直层数；MCIP 输出为 **34 层**。三者含义不同，不可混填。
- `num_metgrid_soil_levels = 4` 与 `num_soil_layers = 4` 必须与 `.wrfready` 中的 4 层土壤消息一致，否则 `real.exe` 报错。

### 2.4 查找表（TBL）与常见报错

- `wrf.exe` 运行目录必须链接 `WRF/test/em_real` 下的 `ozone_plev.formatted` 与 RRTMG 辐射数据；缺臭氧文件会直接报缺文件而中止。
- `GRIBFILE.AAA/AAB/...` 是 `ungrib` 生成的 GRIB 链接，必须与 `Vtable.GFS` 匹配；`Vtable` 文件名不可写错。
- `rsl.error.0000` 是 WRF 并行运行的第一错误日志；`real.log` / `geogrid.log` / `metgrid.log` 分别记录准备阶段。

---

## 3. 某区教学样例对照

| 项目 | 真实路径与数值 |
|---|---|
| 案例目录 | `.../某区WRF-CMAQ-ISAM样板工程/cases/test_mouqu_3dom/` |
| 配置与日志 | `namelist.wps`、`namelist.input`、`geogrid.log`、`ungrib.log`、`metgrid.log`、`real.log`、`rsl.error.0000`、`run_3dom.sh`、`run_3dom_real_wrf.sh` |
| 域中心修正 | d03 `i/j_parent_start` 从 **16 改到 36**；修正前 `GRIDCRO2D` 经纬度修正前 d03 域（坐标已脱敏），某区受体点坐标已脱敏 **在域外**；修正后 `GRIDDESC XORIG=-87000`，经纬度修正后 d03 域（坐标已脱敏），中心坐标已脱敏，受体点在域内 |
| 样板时段 | 2026-12-16 00:00 — 12-18 12:00（60 h），WRF 三层 61 帧；MCIP 从 01:00 起共 60 时次 |
| 彩排机时 | `rehearsal_pipeline.py` 实测：GFS 2.6 min、WPS 2.2 min、`real.exe` 通过；WRF 约 **3.8 分钟/模拟小时**，10 天段约 15 h |

**判据**：任何换城市或换时段的运行，第一步验收不是「有没有跑完」，而是**用 `GRIDCRO2D` 的经纬度范围确认受体点落在 d03 内**。跑完却域心偏了，等于全链白跑。

---

## 4. 动手练习与自测

**练习（在独立副本中，不执行现网脚本）**
1. 复制 `namelist.wps` 到个人练习目录，把 `i/j_parent_start` 临时改回 `16`，对照下文说明 d03 中心会向哪个方向偏移、为什么某区会落在域外。
2. 把 `start_date/end_date` 改为另一个 60 h 窗口，列出 `ungrib` 需要的 `FILE:*` 时次（每 6 h 一帧，含 spin-up 边界）。
3. 只读打开 `rsl.error.0000`、`real.log`，辨认正常结束与 FATAL 的差别。

**自测**
- L2-1：`geogrid`、`ungrib`、`metgrid` 各做什么？`real.exe` 与 `wrf.exe` 的分工是什么？
- L2-2：`num_metgrid_soil_levels=4` 与 `.wrfready` 有什么关系？为什么会报 `NUM_METGRID_SOIL_LEVELS=0`？
- L2-3：为什么 d03 `i/j_parent_start` 必须改成 36？如何用 `GRIDCRO2D` 验收？
- L2-4： ozone 与 RRTMG 查找表缺失会导致什么？应在哪个目录补齐链接？

**通过标准**：能逐项解释 `namelist.wps` / `namelist.input` 中上述全部参数，并能说清「61×61 网格点 → 58×58 MCIP 输出」的来龙去脉。

> 参考答案见 `自测题库与答案.md` L2 部分。
