# L2 · WPS → WRF：把 GFS 变成三维气象场

> 学习日：D8—D11 ｜ 前置：L1 ｜ 配套：`../图/L2_图1_三层嵌套与域心偏移.svg`、`../图/L2_图2_WPS三步WRF两步流水线.svg`、`../../图/图5_58x58网格与点位_某区.png`
> 本章先讲清「网格怎么套、风怎么算」，再解释一次真实事故：三层 WRF 全部跑完，却因为域心偏移而全链白跑。

---

## 1. 为什么需要把粗气象变细

GFS 是 0.25°（约 25 km）的全球粗网格，6 小时一帧；CMAQ 要的是 3 km 城市尺度、逐小时、含边界层高度与地表单量的三维气象场。中间必须有人做完四件事：

1. **定义网格**：把计算域画在哪里、每格多大、怎么投影；
2. **解码气象**：把 GRIB2 消息按 Vtable 映射成 WRF 认识的变量；
3. **插值与积分**：水平插值到各层网格，再解大气动力与物理方程，造出逐小时「虚拟天气」；
4. **验收位置**：确认目标受体点真的落在最内层网格里。

这就是 WPS（WRF Preprocessing System）与 WRF 的分工。

---

## 2. 五步流水线：每一步的输入与输出

![WPS 三步 + WRF 两步流水线](../图/L2_图2_WPS三步WRF两步流水线.svg)

| 步骤 | 程序 | 输入 | 输出 | 在做什么 |
|---|---|---|---|---|
| ① 静态地理 | `geogrid.exe` | 地形/土地利用静态数据、`namelist.wps` 的 `&geogrid` | `geo_em.d01.nc` / `d02` / `d03` | 定义三层嵌套网格、投影、地形高程、土地利用类别 |
| ② 气象解码 | `ungrib.exe` | `.wrfready`（GRIB2）+ `Vtable.GFS` | `FILE:YYYY-MM-DD_HH` | 按 Vtable 把 GRIB2 消息转为 WPS 中间格式；L1 的缺变量问题会在此或 `real.exe` 暴露 |
| ③ 水平插值 | `metgrid.exe` | `geo_em.d0X` + `FILE:*` | `met_em.d0X.YYYY-MM-DD_HH:00:00.nc` | 把气象场水平插值到各嵌套域网格 |
| ④ 初边界生成 | `real.exe` | `met_em.d0X_*` + `namelist.input` | `wrfinput_d0X`、`wrfbdy_d01` | 垂直插值到模式层、生成初始场与 d01 侧边界；**不积分方程** |
| ⑤ 数值积分 | `wrf.exe` | `wrfinput_d0X`、`wrfbdy_d01` + TBL | `wrfout_d0X_*`（逐时） | 真正求解大气动力与物理过程，输出三维逐时气象场 |

**最容易记混的一句**：`real.exe` 只是「准备初边界」，`wrf.exe` 才是「造虚拟天气」。MCIP 只读 `wrfout_d03_*`。

---

## 3. 三层嵌套怎么套：读 `namelist.wps`

把三层域想成三张逐级放大的地图：d01 覆盖 27 km 格距的大区域，d02 缩进到 9 km，d03 再缩进到 3 km，正好覆盖目标城区。

样例配置（坐标按脱敏口径占位）：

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

逐项理解：

- `parent_id = 1, 1, 2`：d01 是母域（自己），d02 嵌套在 d01 内，d03 嵌套在 d02 内；
- `parent_grid_ratio = 1, 3, 3`：每细一层，网格分辨率提高 3 倍（27 → 9 → 3 km）；
- `i_parent_start / j_parent_start`：子域左下角在母域中的起始格点号，**直接决定子域中心落在哪里**；
- `e_we / e_sn`：东西向与南北向的**网格点数**，不是格心数；
- `interval_seconds = 21600`：21600 秒 = 6 小时，与 GFS 帧间隔一致；
- `map_proj = 'lambert'` 与 `ref_lat/ref_lon`：投影方式与域中心，坐标在公开版中脱敏占位。

---

## 4. 再读 `namelist.input`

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

- `run_hours = 60`：模拟 60 小时；`history_interval = 60` 表示每 60 分钟输出一帧，因此是 61 帧（含 t=0）；
- `time_step = 150`：数值积分步长 150 秒，需与最细网格 3 km 满足稳定性条件；
- `physics_suite = 'CONUS'`：一套预置物理方案，其余物理项填 -1 表示由套件统一指定；选 CONUS 也决定了 L1 需要补齐哪些地表/土壤变量；
- `bdy_control`：只有 d01 使用外部给定的侧边界（GFS），d02/d03 由母域嵌套提供边界。

### 四个最容易记混的数字

| 数字 | 含义 | 出处 |
|---|---|---|
| `e_we = e_sn = 61` | d03 的**网格点数**（60×60 格心） | `namelist.wps` |
| `58×58` | MCIP 裁剪后给 CMAQ 的水平格点数 | `mcip_out/GRIDCRO2D.nc` |
| `num_metgrid_levels = 34` | GFS 输入气压层数 | `namelist.input` |
| `e_vert = 35` | WRF 模式垂直层数；MCIP 输出为 34 层 | `namelist.input` / MCIP |

`num_metgrid_soil_levels = 4` 与 `num_soil_layers = 4` 必须与 `.wrfready` 中的 4 层土壤消息一致，否则 `real.exe` 会报 L1 里那个 `NUM_METGRID_SOIL_LEVELS = 0` 的 FATAL。

---

## 5. 域心偏移：跑通了却算错地方

![三层嵌套与域心偏移：i/j_parent_start 从 16 到 36](../图/L2_图1_三层嵌套与域心偏移.svg)

这是本案例最值得记住的一次事故：

- **修正前**：`i/j_parent_start = 16`，d03 中心相对目标位置偏移约 **180—200 km**。三层 WRF 与 MCIP 全部跑完，但用 `GRIDCRO2D` 一查，受体点落在 d03 域外。
- **修正后**：改为 **36**，MCIP 的 `GRIDDESC` 给出 `XORIG=-87000`，`GRIDCRO2D` 经纬度范围包围受体点，域心坐标已脱敏但受体点确实在域内。

配合 L-1 的图 5 看：d03 是 58×58 个 3 km 格子，受体点落在 `row=29, col=30`，距离所在格心约 1.4 km；7 个点源集中在站点东北方向 3—8 km。

> **第一验收判据**：任何换城市或换时段的运行，第一步不是问「有没有跑完」，而是用 `GRIDCRO2D` 的经纬度范围确认**受体点落在 d03 内**。域心偏了，后面 ICON/BCON 与 CCTM 全部白跑。

---

## 6. 查找表与日志：出错时去哪看

- `wrf.exe` 运行目录必须链接 `WRF/test/em_real` 下的 `ozone_plev.formatted` 与 RRTMG 辐射数据；缺臭氧文件会直接报缺文件而中止。
- `GRIBFILE.AAA / AAB / ...` 是 `ungrib` 生成的 GRIB 链接，必须与 `Vtable.GFS` 匹配；`Vtable` 文件名写错会导致解码失败。
- 日志分工：`geogrid.log`、`ungrib.log`、`metgrid.log`、`real.log` 分别记录准备阶段；`rsl.error.0000` 是 WRF 并行运行的第一错误日志。

**机时量级**（供安排练习时参考）：样例彩排实测 GFS 2.6 min、WPS 2.2 min、`real.exe` 通过；WRF 约 **3.8 分钟/模拟小时**，10 天段约 15 h。因此教学阶段以只读观察为主，不轻易整段重跑。

---

## 7. 常见混淆速纠

| 混淆 | 正确口径 |
|---|---|
| 「`e_we=61` 就是 61×61 个计算格」 | 61 是网格点数，格心 60×60；MCIP 裁剪后才是 58×58 |
| 「`num_metgrid_levels` 与 `e_vert` 是一回事」 | 前者是输入气压层数 34，后者是 WRF 模式层数 35，MCIP 输出 34 层 |
| 「WRF 跑完了，网格肯定没问题」 | 必须查 `GRIDCRO2D` 是否覆盖受体点；域心偏移照样能跑完 |
| 「`real.exe` 在算天气」 | `real.exe` 只生成初边界；`wrf.exe` 才积分方程 |
| 「找不到物理项就逐个手填」 | 使用 `physics_suite = 'CONUS'` 时其余项 -1 由套件统一指定 |

---

## 8. 动手练习与自测

**练习（在独立副本中，不执行现网脚本）**

1. 复制 `namelist.wps` 到个人练习目录，把 `i/j_parent_start` 临时改回 `16`，对照图 1 说明 d03 中心会向哪个方向偏移、为什么受体点会落在域外。
2. 把 `start_date/end_date` 改为另一个 60 h 窗口，列出 `ungrib` 需要的 `FILE:*` 时次（每 6 h 一帧，含 spin-up 边界）。
3. 只读打开 `rsl.error.0000` 与 `real.log`，辨认正常结束与 FATAL 的差别。

**自测（先口答，再展开答案）**

1. `geogrid`、`ungrib`、`metgrid` 各做什么？`real.exe` 与 `wrf.exe` 的分工是什么？
2. `num_metgrid_soil_levels=4` 与 `.wrfready` 有什么关系？为什么会报 `NUM_METGRID_SOIL_LEVELS=0`？
3. 为什么 d03 `i/j_parent_start` 必须改成 36？如何用 `GRIDCRO2D` 验收？
4. ozone 与 RRTMG 查找表缺失会导致什么？应在哪个目录补齐链接？

<details>
<summary>参考答案</summary>

1. geogrid 定义静态网格与地理；ungrib 按 Vtable 解码 GRIB2；metgrid 水平插值到各域；real.exe 生成初边界不积分；wrf.exe 积分物理方程输出逐时三维气象场。
2. 4 必须与 `.wrfready` 中 4 层土壤消息一致；若 `.anl` 缺土壤变量、未补帧，则 met_em 中土壤层数为 0，real.exe 报 FATAL。
3. 16 会使 d03 中心相对目标偏移约 180—200 km，受体点落在域外；改 36 后受体点在域内。验收以 GRIDCRO2D 经纬度范围是否包围受体点为准。
4. wrf.exe 会因缺臭氧或辐射查找表直接中止；需在 wrf.exe 运行目录链接 `WRF/test/em_real` 下的 `ozone_plev.formatted` 与 RRTMG 数据。

</details>

> 下一章进入 **L3 · MCIP**：WRF 算出来的气象场，怎样变成 CMAQ 能直接读的 I/O API 格式，以及 `exit 103` 怎么按顺序定位。
