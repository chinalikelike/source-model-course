#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成书版逐章场景插图（纯 SVG，无 CSS 变量，自动换行与零重叠排版）。

用法：python 生成书版插图.py
输入：无（全部由本脚本定义）；输出：本脚本所在目录的 L0—L8 共 17 张 SVG。
所有数字与口径与课程脱敏公开版一致，不含地名、坐标与本机路径。
"""
from pathlib import Path
import html

OUT = Path(__file__).resolve().parent

TONES = {
    "blue":   ("#0b4f8a", "#eaf2fb", "#b9d4f2"),
    "teal":   ("#0f6b4f", "#e8f6f0", "#a8dcc8"),
    "amber":  ("#8a4b08", "#fff4e2", "#f0cfa0"),
    "red":    ("#a40e26", "#fff0f0", "#f2b8c0"),
    "gray":   ("#57606a", "#f6f8fa", "#d0d7de"),
    "purple": ("#55419a", "#f1eefb", "#c9bff0"),
}

def tw(s, fs):
    return sum(fs if ord(c) > 127 else fs * 0.56 for c in s)

def wrap(s, max_px, fs):
    lines, cur = [], ""
    for c in s:
        if tw(cur + c, fs) > max_px and cur:
            lines.append(cur)
            cur = c
        else:
            cur += c
    if cur:
        lines.append(cur)
    return lines

class Fig:
    def __init__(self, title, subtitle, footer, w=1200, x0=40, x1=1160):
        self.w, self.x0, self.x1 = w, x0, x1
        self.title, self.subtitle, self.footer = title, subtitle, footer
        self.parts = []
        self.y = 118
        self.ids = []

    def _rect(self, x, y, w, h, fill, stroke, sw=1.2, rx=8, extra=""):
        self.parts.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{extra}/>'
        )

    def _text(self, x, y, s, cls="b", anchor="start", fs=None):
        attr = f' class="{cls}"'
        if fs:
            attr += f' style="font-size:{fs}px"'
        self.parts.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}"{attr}>{html.escape(s)}</text>')

    def band_label(self, text, tone="gray", y=None):
        y = self.y if y is None else y
        fg, bg, bd = TONES[tone]
        self._rect(self.x0, y, 112, 26, bg, bd, 1, 13)
        self._text(self.x0 + 56, y + 18, text, "bl", "middle", 12)
        self.y = y + 34
        return y

    def row(self, items, gap=16, min_h=0, arrow_labels=None, arrow_color="#0b4f8a"):
        """items: list of dict(weight, title, lines, tone, tag)"""
        total_w = self.x1 - self.x0
        avail = total_w - gap * (len(items) - 1)
        wsum = sum(it.get("weight", 1) for it in items)
        boxes = []
        x = self.x0
        max_h = min_h
        for it in items:
            bw = avail * it.get("weight", 1) / wsum
            fs = 12.0
            pad = 13
            wrapped = []
            for line in it.get("lines", []):
                wrapped += wrap(line, bw - 2 * pad, fs)
            need = 36 + len(wrapped) * 18 + 10
            bh = max(min_h, need)
            max_h = max(max_h, bh)
            boxes.append(dict(x=x, y=self.y, w=bw, h=bh, item=it, lines=wrapped, fs=fs))
            x += bw + gap
        for b in boxes:
            it = b["item"]
            fg, bg, bd = TONES[it.get("tone", "blue")]
            self._rect(b["x"], b["y"], b["w"], b["h"], bg, bd, 1.3)
            self._rect(b["x"], b["y"], 4, b["h"], fg, fg, 0, 2)
            ty = b["y"] + 24
            if it.get("tag"):
                self._text(b["x"] + b["w"] - 12, ty, it["tag"], "tag", "end", 10.5)
            self._text(b["x"] + 13, ty, it["title"], "bt", "start", 14)
            for j, ln in enumerate(b["lines"]):
                c = fg if (j == 0 and it.get("lines")) else "#1f2328"
                self._text(b["x"] + 13, ty + 22 + j * 18, ln, "b", "start", b["fs"])
        if arrow_labels:
            for i, lab in enumerate(arrow_labels):
                if i >= len(boxes) - 1:
                    break
                a, b2 = boxes[i], boxes[i + 1]
                ax, bx = a["x"] + a["w"] + 2, b2["x"] - 3
                ay = a["y"] + a["h"] / 2
                self._arrow(ax, ay, bx, ay, arrow_color)
                if lab:
                    self._text((ax + bx) / 2, ay - 8, lab, "al", "middle", 10.5)
        self.y += max_h + (34 if arrow_labels else 20)
        self.ids.append(boxes)
        return boxes

    def _arrow(self, x1, y1, x2, y2, color="#0b4f8a", lw=1.8):
        import math
        ang = math.atan2(y2 - y1, x2 - x1)
        L = 8
        p1 = (x2 - L * math.cos(ang - 0.45), y2 - L * math.sin(ang - 0.45))
        p2 = (x2 - L * math.cos(ang + 0.45), y2 - L * math.sin(ang + 0.45))
        self.parts.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{color}" stroke-width="{lw}" marker-end="url(#ah)"/>'
        )

    def v_arrow(self, upper, lower, label=None, dx=0, color="#0b4f8a"):
        x = (upper["x"] + upper["w"] / 2) + dx
        y1 = upper["y"] + upper["h"] + 2
        y2 = lower["y"] - 4
        if y2 > y1 + 4:
            self._arrow(x, y1, x, y2, color)
        if label:
            self._text(x + 10, (y1 + y2) / 2 + 4, label, "al", "start", 10.5)
        return self

    def callout(self, text, tone="red", y=None):
        y = self.y if y is None else y
        fg, bg, bd = TONES[tone]
        lines = wrap(text, 1060, 12.5)
        h = 16 + 19 * len(lines) + 12
        self._rect(self.x0, y, self.x1 - self.x0, h, bg, bd, 1.2, 8)
        for j, ln in enumerate(lines):
            self._text(self.x0 + 14, y + 22 + j * 19, ln, "cb", "start", 12.5)
        self.y = y + h + 18
        return self

    def spacer(self, h=14):
        self.y += h
        return self

    def save(self, name):
        H = self.y + 52
        style = """
    text{font-family:"Microsoft YaHei","PingFang SC",sans-serif}
    .tt{font-size:21px;font-weight:700;fill:#0b4f8a}
    .st{font-size:12.5px;fill:#57606a}
    .bt{font-size:14px;font-weight:700;fill:#1f2328}
    .bl{font-size:12px;font-weight:700}
    .b{font-size:12px;fill:#1f2328}
    .cb{font-size:12.5px;font-weight:600}
    .al{font-size:10.5px;font-weight:600;fill:#0b4f8a}
    .tag{font-size:10.5px;font-weight:700;fill:#57606a}
    .ft{font-size:10.5px;fill:#57606a}
    """
        svg = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {H:.0f}" width="{self.w}" height="{H:.0f}">',
            "<defs>",
            '<marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">',
            '<path d="M 0 0 L 10 5 L 0 10 z" fill="#0b4f8a"/></marker>',
            "</defs>",
            f"<style>{style}</style>",
            f'<rect x="0" y="0" width="{self.w}" height="{H:.0f}" fill="#ffffff"/>',
            f'<rect x="0" y="0" width="{self.w}" height="96" fill="#0b4f8a"/>',
            f'<rect x="0" y="92" width="{self.w}" height="4" fill="#d29922"/>',
            f'<text x="40" y="44" class="tt" fill="#ffffff">{html.escape(self.title)}</text>',
            f'<text x="40" y="72" class="st" fill="#dbe9f8">{html.escape(self.subtitle)}</text>',
        ]
        svg += self.parts
        svg += [
            f'<line x1="40" y1="{H-44:.0f}" x2="1160" y2="{H-44:.0f}" stroke="#d0d7de" stroke-width="1"/>',
            f'<text x="40" y="{H-22:.0f}" class="ft">{html.escape(self.footer)}</text>',
            "</svg>",
        ]
        p = OUT / name
        p.write_text("\n".join(svg), encoding="utf-8")
        return p, len(svg)


def build():
    made = []

    # ---------- L0 ----------
    f = Fig("L0 · 先立骨架：从空气站读数到来源结论的四层楼",
            "你说不清的不是某条命令，而是各概念处在哪个层次、谁给谁供数",
            "课程书版 · L0 配图 1 ｜ 数字口径与脱敏公开版一致，仅作方法教学")
    f.band_label("认知的四层", "blue")
    f.row([
        dict(weight=1, title="第 1 层 · 观测事实", tone="blue", tag="L-1 已学",
             lines=["空气站六参与组分：日均 106.0 μg/m³、O₃ 午后 117 μg/m³",
                    "回答「空气有多脏」，不含来源归属；六参中 PM2.5 仅作总量核对"]),
        dict(weight=1, title="第 2 层 · 过程机理", tone="teal", tag="L-1 已学",
             lines=["一次排放 + 二次转化 + 气象输送 + 边界层变化",
                    "回答「浓度为什么这样起伏」，解释烟囱与光化学的分工"]),
    ])
    f.row([
        dict(weight=1, title="第 3 层 · 数值工具", tone="amber", tag="L0—L6",
             lines=["受体侧：PMF / CMB 反推占比；源侧：CALPUFF 与 CMAQ-ISAM 正算浓度场",
                    "上游还需要 GFS / GDAS1 / CAMS 三类数据及 WPS→WRF→MCIP 转换"]),
        dict(weight=1, title="第 4 层 · 证据与口径", tone="purple", tag="L7—L8",
             lines=["MB/ME/RMSE/R/IOA 评估、ISAM 闭合核验、结论放行条件",
                    "源模型只作空间与过程佐证，不替换 PMF 主口径"]),
    ])
    f.callout("学习策略：L0 只做一件事——把这四层与每一类的输入输出摆进固定格子；之后 L1—L8 只是逐格填充细节，不再死记平铺的缩写清单。", "blue")
    made.append(f.save("L0_图1_课程四层楼.svg"))

    f = Fig("L0 · 三种数据、三条去向：不可互换的输入纪律",
            "名字里都带「气象」或「大气」，但服务的是三个完全不同的程序",
            "课程书版 · L0 配图 2 ｜ 去向唯一是后面所有诊断与复核的第一条判据")
    f.band_label("三条输入河", "blue")
    f.row([
        dict(weight=1, title="GFS 全球气象预报", tone="blue", tag="0.25° / 6 h",
             lines=["NOAA；三维风、温、湿、压与地表土壤",
                    "唯一去向：WPS → WRF → MCIP"]),
        dict(weight=1, title="GDAS1 同化气象", tone="teal", tag="1° / 3 h",
             lines=["NOAA 全球资料同化系统；再分析气象",
                    "唯一去向：HYSPLIT 48 h 后向轨迹 → PSCF/CWT"]),
        dict(weight=1, title="CAMS 全球化学预报", tone="amber", tag="3 h / 8 气压层",
             lines=["Copernicus ADS；O₃/NO₂ 等气体与气溶胶混合比",
                    "唯一去向：物种映射 → ICON / BCON"]),
    ])
    f.callout("禁止混用：GFS 不含 O₃/气溶胶浓度，不能生成 ICON/BCON；GDAS1 分辨率远粗于 3 km，不驱动 WRF；CAMS 是化学场而非气象场，不能替代 GFS。交叉使用会直接报错或产出错结论。", "red")
    f.row([
        dict(weight=1, title="空气站六参（PM2.5 等）", tone="purple", tag="地面实测",
             lines=["唯一角色：模型独立验证与分来向背景基线",
                    "不喂给 CCTM，也不用于反推或替换 IC/BC"]),
        dict(weight=1, title="受体组分（约 40 物种）", tone="gray", tag="PMF 原料",
             lines=["进入 PMF 因子分解，给出来源占比主口径",
                    "CMB 用源成分谱对账，不替换 PMF"]),
    ])
    made.append(f.save("L0_图2_三种数据三条去向.svg"))

    # ---------- L1 ----------
    f = Fig("L1 · 三类数据体检表：先分清，再下载",
            "每个数据产品都有固定的分辨率、变量集与下游程序；混用之前先查这张表",
            "课程书版 · L1 配图 1 ｜ 数据源与规格以公开版 L1 讲义为准")
    f.band_label("逐项对照", "blue")
    f.row([
        dict(weight=1, title="GFS · 三维气象", tone="blue", tag="驱动 WRF",
             lines=["0.25° 全球格点，6 h 一帧，中国区裁剪约 87 MB/帧",
                    "需地表 2m/10m 与 4 层土壤变量，完整分析在 f000",
                    "格式：GRIB2（.anl / .f000 / .idx / .wrfready）"]),
        dict(weight=1, title="GDAS1 · 轨迹气象", tone="teal", tag="驱动 HYSPLIT",
             lines=["1° 全球格点，3 h 一帧，再分析气象场",
                    "用于 100 / 500 / 1000 m 高度 48 h 后向轨迹",
                    "输出 PSCF 概率与 CWT 浓度权重，不写成排放量"]),
        dict(weight=1, title="CAMS · 化学背景", tone="amber", tag="生成 IC/BC",
             lines=["gas / aero / surface 三组 GRIB，8 个气压层",
                    "surface 组地面 PM 已下载但未参与 ICON/BCON 转换",
                    "aermr 编号按 long_name 核对，与 EAC4 不同"]),
    ])
    f.callout("分辨率直觉：0.25° 约 25 km、1° 约 100 km，而目标 d03 网格只有 3 km。粗网格给的是区域背景与天气形势，局地排放与地形微气象必须由 WRF 与排放清单补上。", "blue")
    made.append(f.save("L1_图1_三类数据体检表.svg"))

    f = Fig("L1 · 一个真实事故：为什么 .anl 不能直接用",
            "从 610 条到 635 条：按 .idx 逐帧补齐 25 类 WRF 必需消息",
            "课程书版 · L1 配图 2 ｜ 对应总验收 Q2 与 L1 自测 L1-2、L1-3")
    f.band_label("故障与修复", "red")
    f.row([
        dict(weight=1, title="现象：real.exe 中止", tone="red", tag="FATAL",
             lines=["namelist 写 num_metgrid_soil_levels = 4",
                    "met_em 读出 NUM_METGRID_SOIL_LEVELS = 0",
                    "缺 2m/10m 与 4 层土壤变量（TSOIL、SOILW、TMP:2m 等）"]),
        dict(weight=1, title="根因：.anl 只有 610 条", tone="amber", tag="高空分析",
             lines=["公共镜像的 gfs.tHHz.pgrb2.0p25.anl 仅含高空消息",
                    "完整分析场在同帧 f000（696 条消息，477 MB/帧）",
                    "Vtable.GFS 所需但 anl 缺失的共 25 类键"]),
        dict(weight=1, title="修复：.idx 动态补帧", tone="teal", tag="635 条",
             lines=["解析逐帧 .idx 精确字节偏移，从 f000 补取 25 类",
                    "中国区裁剪后与 anl 拼接为 .wrfready（635 条）",
                    "严格等价校验：WRF 所需字段缺 0 / 多 0"]),
    ], arrow_labels=["报错", "补帧"])
    f.band_label("为什么不能用固定偏移", "amber")
    f.row([
        dict(weight=1, title="固定字节区间（已废弃）", tone="red", tag="静默漏数",
             lines=["单帧严格等价，但各时次 f000 文件大小 477—495 MB 波动",
                    "145 帧审计：116 帧静默漏掉 1—13 类地表变量，且不报错"]),
        dict(weight=1, title="逐帧 .idx 定位（现行）", tone="teal", tag="25/25 命中",
             lines=["逐帧解析 var:level 键与精确偏移，补后逐条校验 GRIB 头与长度",
                    "2025-02-06/06 严格对照验证：25/25 命中、缺 0、多 0"]),
    ])
    f.callout("可迁移教训：任何基于字节偏移的补数，必须逐帧动态定位并做全量完整性审计；仅凭单帧等价就批量推广，会产生「不报错却漏变量」的静默故障。", "red")
    made.append(f.save("L1_图2_消息补齐610加25等于635.svg"))

    # ---------- L2 ----------
    f = Fig("L2 · 三层嵌套与域心偏移：跑通了不等于算对地方",
            "27 / 9 / 3 km 逐层缩小；i/j_parent_start 决定 d03 放在哪",
            "课程书版 · L2 配图 1 ｜ 与图 5「58×58 网格与点位」配合阅读")
    f.band_label("域心偏移事故对照", "amber")
    f.row([
        dict(weight=1, title="修正前：i/j_parent_start = 16", tone="red", tag="受体点在域外",
             lines=["d03 中心相对目标位置偏移约 180—200 km",
                    "三层 WRF 与 MCIP 全部跑完，但受体点不在 d03 内",
                    "教训：第一步验收不是「跑完」，而是「算对地方」"]),
        dict(weight=1, title="修正后：i/j_parent_start = 36", tone="teal", tag="受体点在域内",
             lines=["MCIP GRIDDESC XORIG = -87000",
                    "GRIDCRO2D 经纬度范围包围受体点（坐标已脱敏）",
                    "d03 网格点 61×61 → MCIP 裁剪后 58×58"]),
    ], arrow_labels=["修正"])
    f.callout("验收动作：每次换城市或换时段，先检查 GRIDCRO2D 的经纬度范围是否覆盖受体点，再进入后续 ICON/BCON 与 CCTM。域心偏了，后面全链白跑。", "blue")
    made.append(f.save("L2_图1_三层嵌套与域心偏移.svg"))

    f = Fig("L2 · WPS 三步 + WRF 两步：把 GFS 变成三维气象场",
            "每一步都有固定输入、固定输出和固定的报错落点",
            "课程书版 · L2 配图 2 ｜ 对应 L2 自测 L2-1、L2-2、L2-4")
    f.band_label("准备阶段", "blue")
    f.row([
        dict(weight=1, title="① geogrid.exe", tone="blue", tag="静态地理",
             lines=["输入：地形/土地利用静态数据 + namelist.wps",
                    "输出：geo_em.d01/d02/d03.nc（网格、投影、地形）"]),
        dict(weight=1, title="② ungrib.exe", tone="blue", tag="气象解码",
             lines=["输入：.wrfready（GRIB2）+ Vtable.GFS",
                    "输出：FILE:YYYY-MM-DD_HH（WPS 中间格式）"]),
        dict(weight=1, title="③ metgrid.exe", tone="blue", tag="水平插值",
             lines=["输入：geo_em.d0X + FILE:*",
                    "输出：met_em.d0X.时次.nc（水平插值到各域）"]),
    ], arrow_labels=["地理", "解码"])
    f.band_label("求解阶段", "teal")
    f.row([
        dict(weight=1, title="④ real.exe", tone="teal", tag="初边界",
             lines=["输入：met_em.d0X + namelist.input",
                    "输出：wrfinput_d0X、wrfbdy_d01；不积分方程"]),
        dict(weight=1, title="⑤ wrf.exe", tone="teal", tag="数值积分",
             lines=["输入：wrfinput、wrfbdy + TBL（臭氧与 RRTMG 查找表）",
                    "输出：wrfout_d0X 逐时三维气象场（60 h 共 61 帧）"]),
        dict(weight=1, title="日志与排错", tone="amber", tag="按文件定位",
             lines=["geogrid.log / ungrib.log / metgrid.log / real.log",
                    "rsl.error.0000 为并行运行第一错误日志"]),
    ], arrow_labels=["积分"])
    f.callout("数字辨析：e_we/e_sn = 61 是 d03 网格点数；num_metgrid_levels = 34 是输入气压层数；e_vert = 35 是 WRF 模式层数；MCIP 输出是 58×58×34。四者含义不同，不可混填。", "red")
    made.append(f.save("L2_图2_WPS三步WRF两步流水线.svg"))

    # ---------- L3 ----------
    f = Fig("L3 · MCIP：把 WRF 的「天气」翻译成 CMAQ 能读的「气象」",
            "只取 d03，裁剪、补算派生量、写为 I/O API 格式",
            "课程书版 · L3 配图 1 ｜ 对应 L3 自测与总验收 Q3")
    f.band_label("格式转换", "blue")
    f.row([
        dict(weight=1, title="输入：wrfout_d03_*", tone="blue", tag="netCDF",
             lines=["WRF 逐时三维气象场（61 帧）",
                    "含风、温、压、湿、降水、边界层高度等"]),
        dict(weight=1, title="MCIP 处理", tone="teal", tag="裁剪 + 派生",
             lines=["从 01:00 起共 60 时次；水平裁剪为 58×58、垂向 34 层",
                    "派生 PBL 高度、DENS 空气密度等 CMAQ 必需量"]),
        dict(weight=1, title="输出：I/O API 文件组", tone="amber", tag="TSTEP=10000",
             lines=["METCRO3D（含 DENS）、METBDY3D、GRIDCRO2D、GRIDDESC",
                    "供 ICON/BCON 重网格与 CCTM 直接读取"]),
    ], arrow_labels=["转译", "写出"])
    f.callout("I/O API 头字段必须核对：TSTEP=10000 表示逐小时、VGLVLS 垂直层界面、GDNAM=MOUQU3KM 域标识、VAR-LIST 变量清单。头字段错误会让 CCTM 在读取阶段直接中止。", "blue")
    made.append(f.save("L3_图1_WRF到MCIP格式转换.svg"))

    f = Fig("L3 · MCIP exit 103：按顺序排查的五步",
            "看到退出码 103 不要盲目重跑，逐步核对路径、网格、时间与目录",
            "课程书版 · L3 配图 2 ｜ 对应五项能力验收 Q3")
    f.band_label("五步定位", "red")
    for step, title, lines, tone in [
        ("①", "看 MCIP 日志末尾", ["先定位第一条 ERROR / FATAL，区分是读不到文件还是维度不匹配"], "blue"),
        ("②", "查 GRIDDESC 与 XORIG", ["确认投影、原点与分辨率一致；XORIG=-87000 为样例修正后值"], "blue"),
        ("③", "查 GRIDCRO2D 受体点", ["确认受体点落在 d03 域内；域心偏移是最高频根因"], "amber"),
        ("④", "查时间轴与输入帧", ["wrfout 61 帧 → MCIP 从 01:00 起 60 时次；缺帧会中途退出"], "teal"),
        ("⑤", "只清独立输出目录", ["仅清理 MCIP 独立输出目录中的旧 .nc，不得泛化到原始数据目录"], "red"),
    ]:
        f.row([dict(weight=1, title=f"{step} {title}", lines=lines, tone=tone)])
    f.callout("纪律：独立输出目录清理与原始数据目录清理是两回事。原始数据目录清理冻结，禁止删除、移动或覆盖性清理；不得为修 MCIP 而动它。", "red")
    made.append(f.save("L3_图2_exit103五步定位.svg"))

    # ---------- L4 ----------
    f = Fig("L4 · CAMS 化学场变成 ICON/BCON 的四步加工",
            "化学浓度由 CAMS 全球模式算好，本地做的是映射、插值、重网格",
            "课程书版 · L4 配图 1 ｜ 对应「ICON/BCON 是怎么来的」完整回答")
    f.band_label("加工链", "blue")
    f.row([
        dict(weight=1, title="① 下载 ADS 预报", tone="blue", tag="gas / aero / surface",
             lines=["20—40°N、100—130°E，8 个气压层，0—48 h 每 3 h",
                    "surface 地面 PM 组已下载但未进入 ICON/BCON 转换"]),
        dict(weight=1, title="② 物种映射与换算", tone="teal", tag="239 条映射",
             lines=["A 直接 16 / B 模态族分配 12 / C 机理默认零值 211",
                    "Lambert 反算 + 双线性插值；气态 kg/kg→ppmV、气溶胶→μg/m³",
                    "密度取 MCIP METCRO3D 域平均 DENS，不用理想气体近似"]),
        dict(weight=1, title="③ 对齐与逐小时", tone="amber", tag="292 物种",
             lines=["按 benchmark ICON 292 物种全集对齐，未映射填 0",
                    "修补 I/O API 头；3 h → 1 h 线性插值，TSTEP=10000"]),
        dict(weight=1, title="④ 官方程序重网格", tone="purple", tag="ICON / BCON",
             lines=["ICON_v6.exe / BCON_v6.exe，TYPE=regrid",
                    "以 METCRO3D、METBDY3D 为目标网格与边界"]),
    ], arrow_labels=["映射", "对齐", "重网格"])
    f.row([
        dict(weight=1, title="ICON_MOUQU3KM.nc", tone="purple", tag="1 时次",
             lines=["模拟起始时刻域内三维浓度；O₃ 0.04553 ppmV",
                    "ISAM 标签 ICO 追踪这部分贡献"]),
        dict(weight=1, title="BCON_MOUQU3KM.nc", tone="purple", tag="60 时次",
             lines=["四条边界逐时流入浓度；O₃ 0.04966 ppmV",
                    "ISAM 标签 BCO 追踪这部分贡献"]),
    ])
    f.callout("使用边界：这套 IC/BC 为 2026-12 技术链路验证准备；2025 四季彩排沿用它属于占位，因此 2025 化学评估仅作工程彩排，不进正式报告结论。", "red")
    made.append(f.save("L4_图1_CAMS到ICONBCON四步加工.svg"))

    f = Fig("L4 · 排放清单怎么变成 CCTM 能读的 EMIS",
            "从「某台设备一年排多少」到「每个 3 km 格子每小时排多少、是什么物种」",
            "课程书版 · L4 配图 2 ｜ 与 L4 讲义第 3 节对照")
    f.band_label("网格化与物种化", "teal")
    f.row([
        dict(weight=1, title="局方排放清单", tone="blue", tag="清单",
             lines=["按企业/设备给出年度或日均排放量、坐标与排放高度",
                    "通常为 15 个粗类别，不能直接进入化学机理"]),
        dict(weight=1, title="空间与时间分配", tone="teal", tag="落到格子与小时",
             lines=["坐标匹配到 58×58 网格，按行业活动规律做小时分配",
                    "点源按烟囱高度分层注入，面源按地表层分配"]),
        dict(weight=1, title="物种细化与输出", tone="amber", tag="29 物种",
             lines=["粗类别拆分为 CRACMM3 29 物种：VOC 分种 84.29%、卤代烃 15.7% 披露",
                    "输出 I/O API 格式 EMIS STREAM(S) 供 CCTM 读取"]),
    ], arrow_labels=["", "物种化"])
    f.callout("排放清单是源模型最大的不确定性来源之一。清单缺口会直接低估模拟浓度；因此报告中的占比主口径仍由 PMF 给出，源模型只提供空间与过程佐证。", "red")
    made.append(f.save("L4_图2_排放清单网格化.svg"))

    # ---------- L5 ----------
    f = Fig("L5 · 一个格子里的一小时：CCTM 究竟在算什么",
            "CCTM 在每个 3 km×3 km×34 层的格子里，逐小时解算质量守恒",
            "课程书版 · L5 配图 1 ｜ 292 个化学物种、60 h 运行、59 h 逐时输出")
    f.band_label("质量守恒的五项收支", "blue")
    f.row([
        dict(weight=1, title="排放注入", tone="amber", tag="EMIS",
             lines=["本地点源、面源、移动源按小时注入对应网格与高度"]),
        dict(weight=1, title="平流与扩散", tone="blue", tag="MCIP 风场",
             lines=["风把污染物从上游格子带到下游，湍流使其混合稀释"]),
        dict(weight=1, title="化学反应", tone="purple", tag="CRACMM3",
             lines=["NOx/VOCs/O₃ 光化学，生成二次硫酸盐、硝酸盐与二次有机气溶胶"]),
        dict(weight=1, title="干湿沉降", tone="teal", tag="清除项",
             lines=["颗粒与气体沉降到地面或被降水清除"]),
    ])
    f.row([
        dict(weight=1, title="底色：ICON（初始场）", tone="gray", tag="t = 0",
             lines=["模拟开始那一刻域内各格子的浓度"]),
        dict(weight=1, title="底色：BCON（边界场）", tone="gray", tag="逐小时",
             lines=["四条边界持续流入的区域背景浓度"]),
        dict(weight=1, title="结果：ACONC / SA_ACONC", tone="blue", tag="逐小时",
             lines=["总浓度场 + ISAM 源标签浓度场，输出 59 h 零 NaN/Inf"]),
    ])
    f.callout("理解要点：空气站测到的一小时浓度 ≈ 初始/边界输入 + 本地排放 + 气象输送 + 化学反应 − 沉降。CAMS 只提供第一项，空气站观测用来检验全部项加起来的结果。", "blue")
    made.append(f.save("L5_图1_一个格子里的一小时.svg"))

    f = Fig("L5 · ISAM 四类源标签：怎么证明「账算平了」",
            "给每个来源贴标签，再检查四类之和是否等于总浓度",
            "课程书版 · L5 配图 2 ｜ 对应五项能力验收 Q5")
    f.band_label("四类标签", "purple")
    f.row([
        dict(weight=1, title="ANTH · 人为排放", tone="amber", tag="EMIS",
             lines=["域内人为源排放（工业、移动、民用、扬尘等）",
                    "是减排情景分析最直接对应的部分"]),
        dict(weight=1, title="BCO · 边界流入", tone="blue", tag="BCON",
             lines=["模拟期间从四条边界进入的区域传输"]),
        dict(weight=1, title="ICO · 初始场", tone="teal", tag="ICON",
             lines=["模拟起始时刻已存在于域内的浓度"]),
        dict(weight=1, title="OTH · 其他", tone="gray", tag="其余项",
             lines=["未归入前三类的剩余贡献，保持账目闭合"]),
    ])
    f.band_label("闭合核验", "teal")
    f.row([
        dict(weight=1, title="SA_ACONC 四类之和 vs ACONC 总量", tone="teal", tag="逐时逐格",
             lines=["样例核验：O₃ / NO₂ 闭合偏差 0.0000%，一次 PM 为 −0.0159%",
                    "偏差量级 ≤ 0.016%，说明标签账目自洽"]),
        dict(weight=1, title="标签份额 ≠ PMF 来源占比", tone="red", tag="口径边界",
             lines=["标签按「人为/边界/初始/其他」划分，不是行业百分比",
                    "只作区域传输与二次来源的过程佐证，不替换 PMF 主口径"]),
    ])
    made.append(f.save("L5_图2_ISAM四类标签与闭合.svg"))

    # ---------- L6 ----------
    f = Fig("L6 · CALPUFF 近场三件套：从气象场到烟囱影响",
            "拉格朗日烟团随风移动，逐源可分辨，适合少数高架点源的局地影响",
            "课程书版 · L6 配图 1 ｜ 7 点源 96 h 样例实跑，峰值 7.47 μg/m³")
    f.band_label("三段程序", "blue")
    f.row([
        dict(weight=1, title="CALMET · 气象诊断", tone="blue", tag="三维风场",
             lines=["输入：地面站 + 探空 + DEM + 土地利用",
                    "输出：逐时三维风场、湍流与混合层高度"]),
        dict(weight=1, title="CALPUFF · 烟团输送", tone="amber", tag="逐源计算",
             lines=["输入：CALMET + 7 个点源（合计 4.915 g/s PM10，烟囱 15—35 m）",
                    "烟团随风平移、扩散、抬升，逐时落地到受体点"]),
        dict(weight=1, title="CALPOST · 后处理", tone="teal", tag="统计输出",
             lines=["受体点逐时浓度、网格最大浓度与时段统计",
                    "输出 MREG / IPRTU 等控制参数决定结果格式"]),
    ], arrow_labels=["风场", "浓度"])
    f.row([
        dict(weight=1, title="样例结果", tone="purple", tag="仅作量级演示",
             lines=["受体峰值 7.47 μg/m³（12-28 14:00）；61×61 网格最大 11.42 μg/m³（12-30 23:00）",
                    "49 个有效对时次模拟总量/实测总量 = 0.65%，不能写成「7 家企业贡献率」"]),
    ])
    f.callout("0.65% 的正确读法：清单中只有 7 个点源的一次 PM10，没有移动源、扬尘、民用源与区域背景。它的用途是判断点源影响的空间方位与量级，不是全域来源归因。", "red")
    made.append(f.save("L6_图1_CALPUFF近场三件套.svg"))

    f = Fig("L6 · 源型与烟羽抬升：为什么烟囱高度很关键",
            "同一排放率，排到 15 m 与 35 m 高处，落地浓度可以差出一个量级",
            "课程书版 · L6 配图 2 ｜ 四种源型与烟羽抬升的物理直觉")
    f.band_label("四类源型", "amber")
    f.row([
        dict(weight=1, title="点源", tone="amber", tag="烟囱",
             lines=["明确坐标、排放率、排气温度与烟囱高度",
                    "样例中的 7 个高架/工业点源即属此类"]),
        dict(weight=1, title="面源", tone="blue", tag="区域",
             lines=["无组织排放、扬尘片区按面积均摊，需给出范围与高度"]),
        dict(weight=1, title="体源", tone="teal", tag="体积",
             lines=["厂房、料场等有一定初始扩散体积的源"]),
        dict(weight=1, title="线源", tone="purple", tag="道路",
             lines=["道路机动车等沿线段分布，按路段切分"]),
    ])
    f.band_label("烟羽抬升", "blue")
    f.row([
        dict(weight=1, title="影响抬升高度的三件事", tone="blue", tag="物理直觉",
             lines=["排气温度与出口速度带来的浮力/动量；环境风速越大抬升越受抑制",
                    "大气稳定度决定烟羽形态：不稳定时快速混合，静稳时抬升后缓慢扩散"]),
        dict(weight=1, title="对落地浓度的影响", tone="red", tag="易错点",
             lines=["抬升越高，近处落地浓度通常越低，影响可能转移到更远处",
                    "因此烟囱高度、排气参数写错，会直接改变受体点估值"]),
    ])
    made.append(f.save("L6_图2_四类源与烟羽抬升.svg"))

    # ---------- L7 ----------
    f = Fig("L7 · 模型算得准不准：五个评估指标各看什么",
            "同一站点、同一小时、同一单位下，把逐时模拟与逐时观测配对",
            "课程书版 · L7 配图 1 ｜ 对应 eval 脚本口径")
    f.band_label("指标分工", "blue")
    f.row([
        dict(weight=1, title="MB · 平均偏差", tone="blue", tag="系统偏高/偏低",
             lines=["Mean Bias = 平均(模拟 − 观测)",
                    "正值表示整体高估，负值表示整体低估"]),
        dict(weight=1, title="ME · 平均误差", tone="teal", tag="平均偏离幅度",
             lines=["Mean Error = 平均|模拟 − 观测|",
                    "抵消正负号后看平均偏差幅度"]),
        dict(weight=1, title="RMSE · 均方根误差", tone="amber", tag="惩罚大偏差",
             lines=["√平均(模拟 − 观测)²",
                    "对少数高浓度时次的大偏差更敏感"]),
    ])
    f.row([
        dict(weight=1, title="R · 相关系数", tone="purple", tag="变化同步性",
             lines=["看模拟与观测的起伏是否同步",
                    "同步性好不代表数值准，还须看 MB/RMSE"]),
        dict(weight=1, title="IOA · 一致性指数", tone="gray", tag="综合一致性",
             lines=["同时兼顾偏差与方差匹配，取值 0—1",
                    "越接近 1 表示模拟与观测整体越一致"]),
    ])
    f.callout("配对纪律：先统一单位（ppmV→μg/m³ 需按物种分子量与温压换算；CO 用 mg/m³），再按站点、时刻逐条配对；单时次或跨年不同日只能演示算法，不能作为评估结论。", "red")
    made.append(f.save("L7_图1_评估指标图解.svg"))

    f = Fig("L7 · 从「工程彩排」到「正式结论」的四道门",
            "四道门全部通过，才允许把模型数值写进正式报告",
            "课程书版 · L7 配图 2 ｜ 结论使用边界与跨城市迁移纪律")
    f.band_label("四道放行门", "teal")
    f.row([
        dict(weight=1, title="① 受体点在域内", tone="blue", tag="GRIDCRO2D",
             lines=["坐标已脱敏，以 GRIDCRO2D 覆盖范围为判据",
                    "域心偏移未修正时，后面全部结果无效"]),
        dict(weight=1, title="② 时间与单位配对", tone="blue", tag="同一小时",
             lines=["同一站点、同一小时、同一单位；有效样本量充足",
                    "ICON 是单时次初始场，不能替代 CCTM 逐时 ACONC"]),
        dict(weight=1, title="③ 性能评估达标", tone="teal", tag="MB/ME/RMSE/R/IOA",
             lines=["按约定指标逐项核验，不达标先排查气象、排放与边界",
                    "气象评估与化学评估分别判定"]),
        dict(weight=1, title="④ 输入非占位", tone="red", tag="IC/BC 与 EMIS",
             lines=["IC/BC 与排放须对应目标年份与时段",
                    "占位输入的结果只作工程彩排，不进正式结论"]),
    ])
    f.callout("跨城市迁移边界：来源占比、点源清单与模型参数均为具体城市专属，换城市必须重新定域、重建清单、重做评估；不得继承上一城市的结论数字。", "red")
    made.append(f.save("L7_图2_结论放行四道门.svg"))

    # ---------- L8 ----------
    f = Fig("L8 · 端到端复盘：一趟 60 小时全链怎么过",
            "从 GFS 635 条消息到 59 小时零 NaN/Inf 输出，每一步都有验收物",
            "课程书版 · L8 配图 1 ｜ 与图 6「60 小时全链过关样例时间线」配合阅读")
    f.band_label("八步过关检查表", "blue")
    f.row([
        dict(weight=1, title="① GFS 补帧", tone="blue", tag="635 条",
             lines=[".anl 610 + .idx 补 25 类 = .wrfready；缺 0/多 0"]),
        dict(weight=1, title="② WPS → WRF", tone="blue", tag="27/9/3 km",
             lines=["i/j_parent_start=36；三层 61 帧；受体点落在 d03 内"]),
        dict(weight=1, title="③ MCIP", tone="teal", tag="58×58×34",
             lines=["XORIG=-87000；60 时次 I/O API 气象场"]),
        dict(weight=1, title="④ CAMS 映射", tone="amber", tag="239 / 292",
             lines=["239 条物种映射、292 物种对齐、3h→1h 逐小时"]),
    ])
    f.row([
        dict(weight=1, title="⑤ ICON / BCON", tone="purple", tag="1 / 60 时次",
             lines=["CMAQ 官方程序重网格，O₃ 0.04553 / 0.04966 ppmV"]),
        dict(weight=1, title="⑥ EMIS 排放", tone="amber", tag="29 物种",
             lines=["15 粗物种→29 CRACMM3 物种；VOC 分种 84.29%"]),
        dict(weight=1, title="⑦ CCTM + ISAM", tone="teal", tag="59 h",
             lines=["8 MPI；零 NaN/Inf；ANTH/BCO/ICO/OTH 四类标签"]),
        dict(weight=1, title="⑧ 核验与评估", tone="purple", tag="≤0.016%",
             lines=["ISAM 闭合偏差；观测 MB/ME/RMSE/R/IOA；四道放行门"]),
    ])
    f.callout("五项能力验收：Q1 三类数据各喂给谁（L0/L1）；Q2 .anl 为何不能直接用（L1）；Q3 MCIP exit 103 五步定位（L3）；Q4 CALPUFF 与 CMAQ-ISAM 何时选谁（L0/L6）；Q5 ISAM 四类标签闭合怎么验（L5）。", "blue")
    made.append(f.save("L8_图1_60小时全链复盘.svg"))

    return made


if __name__ == "__main__":
    files = build()
    print(f"GENERATED {len(files)} SVGs")
    for p, n in files:
        print(" ", p.name, f"{p.stat().st_size} B", f"{n} lines")
