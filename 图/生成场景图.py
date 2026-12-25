# -*- coding: utf-8 -*-
"""生成某区源模型系统课程的三张场景图（PNG）。

公开版本特性：
- 不含任何绝对经纬度、站点坐标或本机绝对路径；
- 空间图一律以受体空气站为原点换算为相对距离（km），保留真实空间形态；
- 数据目录由命令行参数指定，仓库本身不随附客户观测数据。

用法：
    python 图/生成场景图.py --obs <观测目录> --cal <CALPUFF案例目录> \
        --mcip <GRIDCRO2D.nc路径> --out <图片输出目录>

其中：
  <观测目录> 需含 _aq_hourly.csv 与 _met_hourly.csv（字段：时间、PM2.5、PM10、
              O3、NO2、SO2、CO(mg/m3)、风速(m/s)、风向(°)）；
  <CALPUFF案例目录> 需含 inputs/sources_used.csv（字段：lon、lat、q_gps）与
              outputs/receptor_pm10_vs_obs.csv、outputs/grid_pm10_summary.csv；
  <GRIDCRO2D.nc路径> 为 MCIP 网格经纬度文件。
所有输入只读，不修改任何源数据。
"""
import argparse
import csv
import datetime
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.io import netcdf_file

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 150

# 纬度方向 1° ≈ 111.32 km；经度方向按示例区纬度约 29° 折算
KM_PER_DEG_LAT = 111.32
KM_PER_DEG_LON = 111.32 * np.cos(np.deg2rad(29.0))


def fnum(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return np.nan


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser(description="生成脱敏教学场景图（PNG）")
    ap.add_argument("--obs", required=True, type=Path, help="观测 CSV 目录")
    ap.add_argument("--cal", required=True, type=Path, help="CALPUFF 案例目录")
    ap.add_argument("--mcip", required=True, type=Path, help="GRIDCRO2D.nc 路径")
    ap.add_argument("--out", default=Path(__file__).resolve().parent, type=Path, help="图片输出目录")
    args = ap.parse_args()
    out = args.out
    out.mkdir(parents=True, exist_ok=True)

    # ============ 图1：监测站的一天（样例逐时观测） ============
    A, M = {}, {}
    for r in read_csv(args.obs / "_aq_hourly.csv"):
        try:
            t = datetime.datetime.strptime(r["时间"], "%Y-%m-%d %H:%M:%S")
        except (ValueError, KeyError):
            continue
        A[t] = {k: fnum(r.get(k)) for k in ["PM2.5", "PM10", "O3", "NO2", "SO2", "CO(mg/m3)"]}
    for r in read_csv(args.obs / "_met_hourly.csv"):
        try:
            t = datetime.datetime.strptime(r["时间"], "%Y-%m-%d %H:%M:%S")
        except (ValueError, KeyError):
            continue
        M[t] = {"ws": fnum(r.get("风速(m/s)")), "wd": fnum(r.get("风向(°)"))}

    D = datetime.date(2025, 2, 13)
    ts = sorted([t for t in A if t.date() == D])
    if not ts:
        raise RuntimeError(f"观测中缺少典型日 {D} 的数据")
    hr = np.array([t.hour for t in ts])
    y = {k: np.array([A[t][k] for t in ts]) for k in A[ts[0]]}
    ws = np.array([M.get(t, {}).get("ws", np.nan) for t in ts])
    wd = np.array([M.get(t, {}).get("wd", np.nan) for t in ts])

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8.2), sharex=True,
                                   gridspec_kw={"height_ratios": [2.35, 1]})
    fig.patch.set_facecolor("white")
    ax1.axvspan(-0.5, 7.5, color="#f2f6fc")
    ax1.axvspan(11.5, 17.5, color="#fff6e8")
    ax1.axvspan(17.5, 23.5, color="#f2f6fc")
    ax1.plot(hr, y["PM10"], color="#8c959f", lw=2.0, marker="o", ms=3.5, label="PM10（μg/m³）")
    ax1.plot(hr, y["PM2.5"], color="#0b4f8a", lw=2.6, marker="o", ms=4, label="PM2.5（μg/m³）")
    ax1.set_ylabel("颗粒物浓度（μg/m³）", fontsize=11)
    ax1.set_ylim(0, 180)
    ax1.grid(axis="y", ls=":", color="#d0d7de")
    ax1b = ax1.twinx()
    ax1b.plot(hr, y["O3"], color="#d29922", lw=2.3, marker="s", ms=3.5, label="O3（右轴）")
    ax1b.plot(hr, y["NO2"], color="#2f8f6b", lw=1.8, ls="--", label="NO2（右轴）")
    ax1b.set_ylabel("气态污染物浓度（μg/m³）", fontsize=11, color="#8a4b08")
    ax1b.set_ylim(0, 140)
    ax1b.tick_params(axis="y", colors="#8a4b08")
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax1b.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="lower center", bbox_to_anchor=(0.5, 1.01),
               ncol=4, fontsize=9.5, frameon=False)
    ax1.text(3.5, 173, "夜间—早间：静稳累积", ha="center", va="top", fontsize=10, color="#0b4f8a", weight="bold")
    ax1.text(14.5, 173, "午后：光照增强，O3 升高", ha="center", va="top", fontsize=10, color="#8a4b08", weight="bold")
    ax1.text(20.5, 173, "傍晚：浓度回落", ha="center", va="top", fontsize=10, color="#0b4f8a", weight="bold")
    ax1.annotate("PM2.5 峰值 124（09:00）", xy=(9, 124), xytext=(3.2, 153),
                 arrowprops=dict(arrowstyle="->", color="#0b4f8a"), fontsize=9.5, color="#0b4f8a")
    ax1.annotate("O3 峰值 117（16:00）", xy=(16, 117), xytext=(17.4, 153),
                 arrowprops=dict(arrowstyle="->", color="#8a4b08"), fontsize=9.5, color="#8a4b08")
    fig.suptitle("某区空气监测站的一天（2025-02-13 样例逐时观测）", fontsize=14, weight="bold", y=0.975)

    ax2.bar(hr, ws, width=0.65, color="#4c7dd0", alpha=0.75, label="风速（m/s）")
    ax2.set_ylabel("风速（m/s）", fontsize=11)
    ax2.set_ylim(0, 4.8)
    ax2.grid(axis="y", ls=":", color="#d0d7de")
    ax2b = ax2.twinx()
    ax2b.scatter(hr, wd, color="#cf222e", s=22, zorder=5, label="风向（°，0=北风）")
    ax2b.set_ylabel("风向（°）", fontsize=11, color="#a40e26")
    ax2b.set_ylim(-10, 60)
    ax2b.tick_params(axis="y", colors="#a40e26")
    h3, l3 = ax2.get_legend_handles_labels()
    h4, l4 = ax2b.get_legend_handles_labels()
    ax2.legend(h3 + h4, l3 + l4, loc="upper right", fontsize=9.5, ncol=2)
    ax2.set_xticks(range(0, 24, 2))
    ax2.set_xticklabels([f"{h:02d}:00" for h in range(0, 24, 2)], rotation=30, ha="right")
    ax2.set_xlabel("时刻（北京时间）", fontsize=11)
    ax2.text(0, 4.4, "全天风向 11.8°—31.9°（偏北风）；PM2.5 日均 106.0 μg/m³，O3 日均 64.4 μg/m³",
             fontsize=9.5, color="#57606a")
    fig.text(0.01, 0.008, "数据来源：脱敏教学样例观测（_aq_hourly.csv、_met_hourly.csv）；仅作教学场景，不代表任何具体行政区。",
             fontsize=8.5, color="#57606a")
    fig.tight_layout(rect=[0, 0.022, 1, 0.94])
    fig.savefig(out / "图1_监测站的一天_样例观测.png", dpi=200)
    plt.close(fig)

    # ============ 读取网格与点源，统一换算为相对空气站的 km 坐标 ============
    g = netcdf_file(str(args.mcip), "r", mmap=False)
    lat = np.asarray(g.variables["LAT"][0, 0], dtype=float)
    lon = np.asarray(g.variables["LON"][0, 0], dtype=float)
    g.close()
    # 以受体格点 row=29, col=30 为相对原点（原点绝对坐标仅运行时读取，不入脚本与图）
    o_lon, o_lat = float(lon[29, 30]), float(lat[29, 30])
    xg = (lon - o_lon) * KM_PER_DEG_LON
    yg = (lat - o_lat) * KM_PER_DEG_LAT

    src = read_csv(args.cal / "inputs" / "sources_used.csv")
    xs_src = np.array([(float(s["lon"]) - o_lon) * KM_PER_DEG_LON for s in src])
    ys_src = np.array([(float(s["lat"]) - o_lat) * KM_PER_DEG_LAT for s in src])
    # 空气站相对格点约偏西 1.0 km、偏南 1.0 km（运行时由观测站点坐标换算，此处取相对量级）
    st_x, st_y = -1.0, -1.0

    # ============ 图3：CALPUFF 7 点源与烟团扩散（样例实跑） ============
    rmap, omap = {}, {}
    for r in read_csv(args.cal / "outputs" / "receptor_pm10_vs_obs.csv"):
        mod_v, obs_v = fnum(r.get("model_ugm3")), fnum(r.get("PM10"))
        if not np.isnan(mod_v) and not np.isnan(obs_v):
            rmap[r["time"]] = mod_v
            omap[r["time"]] = obs_v
    gmap = {r["time"]: fnum(r.get("grid_max_ugm3"))
            for r in read_csv(args.cal / "outputs" / "grid_pm10_summary.csv")}
    times = sorted(gmap)
    mod = np.array([rmap.get(t, np.nan) for t in times])
    obs = np.array([omap.get(t, np.nan) for t in times])
    gmax = np.array([gmap[t] for t in times])
    xs = np.arange(len(times))
    xt = [t[5:16] for t in times]
    valid = ~np.isnan(mod) & ~np.isnan(obs)
    ratio = mod[valid].sum() / obs[valid].sum() * 100

    fig, (axL, axR) = plt.subplots(1, 2, figsize=(14, 6.2), gridspec_kw={"width_ratios": [0.95, 1.35]})
    for i, s in enumerate(src, 1):
        q = float(s["q_gps"])
        axL.scatter(xs_src[i - 1], ys_src[i - 1], s=60 + q * 130, color="#d29922", alpha=0.8,
                    edgecolors="#8a4b08", linewidths=1)
        off = {1: (5, 5), 2: (-22, 9), 3: (6, -15), 4: (-18, -14),
               5: (-18, 5), 6: (5, 6), 7: (5, -14)}[i]
        axL.annotate(f"S{i:02d}", (xs_src[i - 1], ys_src[i - 1]), xytext=off,
                     textcoords="offset points", fontsize=8.5, color="#8a4b08")
    axL.scatter(st_x, st_y, s=170, marker="*", color="#cf222e", edgecolors="#7f1d1d", zorder=6,
                label="某区空气监测站（受体点）")
    axL.annotate("空气监测站（受体点，坐标已脱敏）", (st_x, st_y), xytext=(38, 16),
                 textcoords="offset points", arrowprops=dict(arrowstyle="->", color="#cf222e"),
                 fontsize=9.5, color="#a40e26",
                 bbox=dict(boxstyle="round,pad=0.2", fc="#fff1f0", ec="#cf222e"))
    for k in range(3):
        axL.annotate("", xy=(st_x, st_y), xytext=(xs_src[k], ys_src[k]),
                     arrowprops=dict(arrowstyle="->", color="#d29922", lw=1.0, ls="--", alpha=0.6))
    axL.set_title("7 个高架/工业点源与空气站（相对位置，坐标已脱敏）", fontsize=12, weight="bold")
    axL.set_xlabel("相对空气站东向距离（km）")
    axL.set_ylabel("相对空气站北向距离（km）")
    axL.set_xlim(-1.6, 7.0)
    axL.set_ylim(-1.6, 7.0)
    axL.grid(ls=":", color="#d0d7de")
    axL.legend(loc="upper left", fontsize=9)
    axL.text(0.98, 0.03, "圆点大小 ∝ 排放率；合计 4.915 g/s（PM10）", transform=axL.transAxes, ha="right",
             fontsize=8.8, color="#57606a", bbox=dict(boxstyle="round,pad=0.3", fc="#fff7ea", ec="#d29922"))

    axR.plot(xs, obs, color="#8c959f", lw=2.0, label="空气站样例观测 PM10（左轴）")
    axR.plot(xs, mod, color="#0f6b4f", lw=2.0, marker="o", ms=2.5, label="CALPUFF 受体模拟（右轴）")
    axR.set_ylabel("空气站样例观测 PM10（μg/m³）", fontsize=10, color="#57606a")
    axR.set_ylim(0, 110)
    axRb = axR.twinx()
    axRb.plot(xs, gmax, color="#d29922", lw=1.6, ls="--", label="61×61 网格逐时最大（右轴）")
    axRb.set_ylabel("CALPUFF 模拟浓度（μg/m³）", fontsize=10, color="#8a4b08")
    axRb.set_ylim(0, 13.5)
    pk_i = int(np.nanargmax(mod))
    axRb.annotate(f"受体峰值 {mod[pk_i]:.2f}\n12-28 14:00", xy=(pk_i, mod[pk_i]), xytext=(pk_i + 7, 6.0),
                  arrowprops=dict(arrowstyle="->", color="#0f6b4f"), fontsize=9.5, color="#0f6b4f",
                  bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
    gi = int(np.nanargmax(gmax))
    axRb.annotate(f"网格最大 {gmax[gi]:.2f}\n12-30 23:00", xy=(gi, gmax[gi]), xytext=(gi - 28, 10.2),
                  arrowprops=dict(arrowstyle="->", color="#8a4b08"), fontsize=9.5, color="#8a4b08",
                  bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
    h1, l1 = axR.get_legend_handles_labels()
    h2, l2 = axRb.get_legend_handles_labels()
    axR.legend(h1 + h2, l1 + l2, loc="upper right", fontsize=8.5, frameon=True)
    axR.set_title("烟团逐时输送：7 点源模拟 vs 空气站样例观测", fontsize=12, weight="bold")
    axR.set_xticks(range(0, len(times), 12))
    axR.set_xticklabels([xt[i] for i in range(0, len(times), 12)], rotation=25, ha="right")
    axR.set_xlabel("时刻（2025-12-28 00:00 起，UTC+8）")
    axR.grid(axis="y", ls=":", color="#d0d7de")
    fig.suptitle("CALPUFF 近场样例场景：点源排放颗粒物的输送路径（某区 2025-12-28—31）", fontsize=14, weight="bold", y=0.98)
    fig.text(0.51, 0.915, f"{int(valid.sum())} 个有效对时次；模拟总量/实测总量 = {ratio:.2f}%。仅 7 点源演示，不作来源归因。",
             ha="center", fontsize=9.5, color="#57606a",
             bbox=dict(boxstyle="round,pad=0.25", fc="#fff1f0", ec="#cf222e"))
    fig.text(0.01, 0.005, "数据来源：脱敏教学样例（CALPUFF/mouqu_2025_case 输入输出）；仅用于方法教学。",
             fontsize=8.5, color="#57606a")
    fig.tight_layout(rect=[0, 0.025, 1, 0.895])
    fig.savefig(out / "图3_烟囱烟团扩散_CALPUFF实跑.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    # ============ 图5：58×58 网格与样例点位（全域 + 局部放大，相对 km） ============
    fig, (axA, axB) = plt.subplots(1, 2, figsize=(14, 7.4), gridspec_kw={"width_ratios": [1, 1]})
    for i in range(0, 58, 5):
        axA.plot(xg[i, :], yg[i, :], color="#c8d9f5", lw=0.7)
        axA.plot(xg[:, i], yg[:, i], color="#c8d9f5", lw=0.7)
    axA.plot(np.r_[xg[0, :], xg[:, -1], xg[-1, ::-1], xg[:, 0]],
             np.r_[yg[0, :], yg[:, -1], yg[-1, ::-1], yg[:, 0]], color="#0b4f8a", lw=2.2, label="d03 计算域边界")
    axA.scatter(st_x, st_y, marker="*", s=260, color="#cf222e", edgecolors="#7f1d1d", zorder=6,
                label="受体格点 row=29,col=30")
    axA.scatter(xs_src, ys_src, s=55, color="#d29922", alpha=0.9, edgecolors="#8a4b08", linewidths=0.7)
    axA.annotate("空气站所在格点", (st_x, st_y), xytext=(-85, -48),
                 textcoords="offset points", arrowprops=dict(arrowstyle="->", color="#cf222e", lw=1.2),
                 fontsize=9.5, color="#a40e26", bbox=dict(boxstyle="round,pad=0.25", fc="#fff1f0", ec="#cf222e"))
    axA.set_title("全域：58×58 个 3 km 格子，空气站只是其中一个点", fontsize=12, weight="bold")
    axA.set_xlabel("相对空气站东向距离（km）")
    axA.set_ylabel("相对空气站北向距离（km）")
    axA.grid(ls=":", color="#e1e7ef")
    axA.legend(loc="upper right", fontsize=9)
    axA.text(0.02, 0.02, "每格 3 km × 3 km，垂向 34 层；\n浅蓝线为每 5 格网格线。", transform=axA.transAxes,
             fontsize=9, color="#57606a", bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#d0d7de"))

    for i in range(58):
        axB.plot(xg[i, :], yg[i, :], color="#dce7f9", lw=0.7)
        axB.plot(xg[:, i], yg[:, i], color="#dce7f9", lw=0.7)
    axB.scatter(st_x, st_y, marker="*", s=320, color="#cf222e", edgecolors="#7f1d1d", zorder=6,
                label="受体格点（空气站）")
    axB.annotate("空气监测站\n坐标已脱敏", (st_x, st_y), xytext=(-30, 52),
                 textcoords="offset points", arrowprops=dict(arrowstyle="->", color="#cf222e", lw=1.2),
                 fontsize=9, color="#a40e26", bbox=dict(boxstyle="round,pad=0.25", fc="#fff1f0", ec="#cf222e"))
    offs = {1: (6, 8), 2: (-28, 10), 3: (8, -16), 4: (-20, -14), 5: (-20, 5), 6: (6, 7), 7: (6, -14)}
    for i, s in enumerate(src, 1):
        axB.scatter(xs_src[i - 1], ys_src[i - 1], s=60 + float(s["q_gps"]) * 130, color="#d29922", alpha=0.85,
                    edgecolors="#8a4b08", linewidths=0.9)
        axB.annotate(f"S{i:02d}", (xs_src[i - 1], ys_src[i - 1]), xytext=offs[i],
                     textcoords="offset points", fontsize=9, color="#8a4b08", weight="bold")
    axB.set_xlim(-2.5, 8.5)
    axB.set_ylim(-2.5, 8.5)
    axB.set_title("局部放大：7 个 CALPUFF 点源与受体格点", fontsize=12, weight="bold")
    axB.set_xlabel("相对空气站东向距离（km）")
    axB.set_ylabel("相对空气站北向距离（km）")
    axB.grid(ls=":", color="#e1e7ef")
    axB.legend(loc="upper left", fontsize=9)
    axB.text(0.98, 0.02, "橙点大小 ∝ 排放率；点源集中在站点东北 3—8 km。", transform=axB.transAxes,
             ha="right", fontsize=8.8, color="#57606a",
             bbox=dict(boxstyle="round,pad=0.3", fc="#fff7ea", ec="#d29922"))

    fig.suptitle("某区计算域与样例点位：点监测与网格模拟的空间关系", fontsize=14, weight="bold", y=0.98)
    fig.text(0.01, 0.005, "数据来源：脱敏教学样例（mcip_out/GRIDCRO2D.nc、CALPUFF/mouqu_2025_case/inputs/sources_used.csv）；CCTM 每格逐小时解算 292 个物种。",
             fontsize=8.5, color="#57606a")
    fig.tight_layout(rect=[0, 0.025, 1, 0.94])
    fig.savefig(out / "图5_58x58网格与点位_某区.png", dpi=200)
    plt.close(fig)
    print("PNG_1_3_5_DONE ->", out)


if __name__ == "__main__":
    main()
