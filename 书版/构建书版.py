#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建书版：封面 index.html、目录 00_目录.html、L-1 至 L8 章节 HTML。

用法：python 书版/构建书版.py
只读取同目录 章节/*.md 与根目录 L-1_小白起步篇.md，输出静态 HTML，不接触任何数据目录。
"""
from pathlib import Path
import html, re, json
import markdown

ROOT = Path(__file__).resolve().parent.parent
BOOK = ROOT / "书版"
CH = BOOK / "章节"
CSS = "书版/book.css"

CHAPTERS = [
    dict(id="L-1", no="L-1", title="小白起步篇：从空气站的一个读数开始",
         src=None, out="L-1_小白起步篇.html", days="D0 预备日", prereq="无",
         summary="从 106.0 μg/m³ 这个真实读数起步，建立浓度与单位、六参与组分、一次与二次、两条路线、网格与全链直觉。",
         tags=["零基础", "6 张场景图", "已完成"]),
    dict(id="L0", no="L0", title="先立骨架：把几十个缩写放进一张地图",
         src="L0_先立骨架.md", out="L0_先立骨架.html", days="D1—D3", prereq="L-1",
         summary="按四层楼把观测事实、过程机理、数值工具、证据与口径分层；建立两条路线、三类数据唯一去向与术语地图。",
         tags=["框架", "2 张新图", "当前推荐"]),
    dict(id="L1", no="L1", title="气象与化学数据源：先分清，再下载",
         src="L1_气象与化学数据源.md", out="L1_气象与化学数据源.html", days="D4—D7", prereq="L0",
         summary="GFS / GDAS1 / CAMS 的来源、规格与去向；从 .anl 610 条 + .idx 补 25 类 = 635 条 wrfready 的真实事故。",
         tags=["数据源", "2 张新图", "Q1 / Q2"]),
    dict(id="L2", no="L2", title="WPS → WRF：把 GFS 变成三维气象场",
         src="L2_WPS与WRF.md", out="L2_WPS与WRF.html", days="D8—D11", prereq="L1",
         summary="三层嵌套与 namelist 逐项解读；域心偏移 180—200 km 事故复盘与 GRIDCRO2D 验收判据。",
         tags=["气象正演", "2 张新图", "域心验收"]),
    dict(id="L3", no="L3", title="MCIP：把 WRF 的天气翻译成 CMAQ 的气象",
         src="L3_MCIP.md", out="L3_MCIP.html", days="D12—D15", prereq="L2",
         summary="I/O API 头字段、58×58×34 裁剪与派生量；exit 103 五步定位与独立输出目录清理纪律。",
         tags=["格式转换", "2 张新图", "Q3"]),
    dict(id="L4", no="L4", title="ICON/BCON 与排放清单：化学底色和本地排放从哪来",
         src="L4_ICON_BCON与排放.md", out="L4_ICON_BCON与排放.html", days="D16—D19", prereq="L3",
         summary="CAMS 三层技术链与四步加工、239 条映射、空气站六参与 CAMS 的关系、15→29 物种网格化。",
         tags=["化学边界", "2 张新图", "口径辨析"]),
    dict(id="L5", no="L5", title="CCTM 与 ISAM：一个格子里的一小时，以及标签账怎么算平",
         src="L5_CCTM与ISAM.md", out="L5_CCTM与ISAM.html", days="D20—D22", prereq="L4",
         summary="质量守恒五项收支、CRACMM3 292 物种、ANTH/BCO/ICO/OTH 四类标签与闭合偏差核验。",
         tags=["源解析", "2 张新图", "Q5"]),
    dict(id="L6", no="L6", title="CALPUFF 体系：7 根烟囱的烟团去了哪",
         src="L6_CALPUFF体系.md", out="L6_CALPUFF体系.html", days="D23—D25", prereq="L0、L5",
         summary="拉格朗日烟团与欧拉网格对比、四类源型与烟羽抬升、7 点源 96 h 实跑与 0.65% 的正确读法。",
         tags=["近场模型", "2 张新图", "Q4"]),
    dict(id="L7", no="L7", title="评估核验与迁移：模型给了数，凭什么信它",
         src="L7_评估核验与迁移.md", out="L7_评估核验与迁移.html", days="D26—D27", prereq="L3—L6",
         summary="MB/ME/RMSE/R/IOA 逐项讲透、单时次 ICON 的错误示范、四道放行门与跨城市迁移边界。",
         tags=["评估", "2 张新图", "放行门"]),
    dict(id="L8", no="L8", title="端到端复盘与考核：把八步全链走成一张检查表",
         src="L8_端到端复盘与考核.md", out="L8_端到端复盘与考核.html", days="D28—D31", prereq="L0—L7",
         summary="八步验收物、五项能力验收自测、只读观察与独立副本实操路径、结业综合自测。",
         tags=["复盘", "1 张新图", "结业考核"]),
]

QMAP = [
    ("Q1", "三类数据各喂给谁", "L0、L1、L4"),
    ("Q2", ".anl 为何不能直接用", "L1"),
    ("Q3", "MCIP exit 103 五步定位", "L3"),
    ("Q4", "CALPUFF 与 CMAQ-ISAM 何时选谁", "L0、L6"),
    ("Q5", "ISAM 四类标签闭合怎么验", "L5"),
]


def read_chapter(c):
    if c["src"] is None:
        raw = (ROOT / "L-1_小白起步篇.md").read_text(encoding="utf-8")
        raw = raw.replace("](图/", "](../../图/")
        raw = raw.replace("窑炉类高架点源烟囱", "窑炉类高架点源烟囱")
        raw = raw.replace("某区真实的监测读数", "某区样例的监测读数")
        raw = raw.replace("某区真实的", "某区样例的")
    else:
        raw = (CH / c["src"]).read_text(encoding="utf-8")
    # 为二级标题添加稳定锚点
    counter = [0]
    subs = []
    def rep(m):
        counter[0] += 1
        title = m.group(1).strip()
        subs.append((f"sec-{counter[0]}", title))
        return f"## {title} {{#sec-{counter[0]}}}"
    raw = re.sub(r"^## (.+)$", rep, raw, flags=re.M)
    body = markdown.markdown(raw, extensions=["tables", "fenced_code", "sane_lists", "attr_list"])
    return body, subs


def topbar(active="cover"):
    return f"""<header class="topbar">
<div class="brand">大气颗粒物源模型系统课程 <small>书版 · 脱敏公开教学版</small></div>
<nav>
<a href="{'../../index.html' if active=='chapter' else 'index.html'}">封面</a>
<a href="{'../../00_目录.html' if active=='chapter' else '00_目录.html'}">目录</a>
<a href="{'L0_先立骨架.html' if active=='chapter' else '书版/章节/L0_先立骨架.html'}">从 L0 继续</a>
</nav></header>"""


def common_js():
    return """<script>
const KEY='smc_book_done_v1';
function loadDone(){try{const v=JSON.parse(localStorage.getItem(KEY));if(Array.isArray(v))return v;}catch(e){}
  return ['L-1'];}
function saveDone(a){try{localStorage.setItem(KEY,JSON.stringify(a));}catch(e){}}
function markDone(id,on){const a=loadDone();const i=a.indexOf(id);
  if(on&&i<0)a.push(id);if(!on&&i>=0)a.splice(i,1);saveDone(a);}
</script>"""


def build_cover():
    stats = [("10", "章（L-1—L8）"), ("17", "张书版新图"), ("6", "张样例场景图"),
             ("5", "项能力验收"), ("31", "个学习日")]
    stat_html = "".join(f'<div class="stat"><b>{n}</b><span>{t}</span></div>' for n, t in stats)
    page = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>大气颗粒物源模型系统课程 · 封面</title>
<link rel="stylesheet" href="{CSS}"></head><body>
{topbar('cover')}
<div class="cover-wrap">
  <div class="book">
    <div class="series">SOURCE MODEL · COURSE BOOK</div>
    <h1>大气颗粒物<br>源模型系统课程</h1>
    <div class="rule"></div>
    <p class="sub">从空气站的一个读数出发，逐级建立观测、机理、工具与口径的完整体系</p>
    <div>
      <span class="badge">L-1 至 L8</span>
      <span class="badge">图文详版</span>
      <span class="badge">脱敏公开版</span>
    </div>
    <div class="meta">GFS / GDAS1 / CAMS<br>WPS → WRF → MCIP → ICON/BCON → CCTM → ISAM<br>CALPUFF · PMF / CMB · 评估核验</div>
    <div class="foot">系统学习 · 顺序可通读 · 按问题可跳读<br>版本 2026-12 · 某区脱敏教学样例</div>
  </div>
  <div class="cover-info">
    <h2>像一本书一样，从头读，或按需翻</h2>
    <p class="lead">你已经完成 L-1 小白起步篇。接下来每章都按同一标准展开：先看真实场景图，再逐层解释概念，配脱敏样例数字、误区辨析、练习与自测答案。</p>
    <div class="stats">{stat_html}</div>
    <div class="routes">
      <div class="route"><h3>① 顺序通读（推荐）</h3><p>L-1 → L0 → L1 → … → L8，按 31 个学习日逐章推进，每章末有「上一章 / 下一章」与自测。</p></div>
      <div class="route"><h3>② 按问题跳读</h3><p>带着具体疑问直接翻对应章节：数据从哪来、网格怎么定、边界怎么算、模型准不准、结论能不能写。</p></div>
      <div class="route"><h3>③ 按验收目标跳读</h3><p>Q1—Q5 五项能力验收各自标出对应章节；目录页可按章节、按问题、按工具速查切换。</p></div>
    </div>
    <div class="cta">
      <a class="btn" id="continueBtn" href="书版/章节/L0_先立骨架.html">从 L0 继续学习</a>
      <a class="btn ghost" href="00_目录.html">打开完整目录</a>
      <a class="btn ghost" href="书版/章节/L-1_小白起步篇.html">回看 L-1 小白篇</a>
    </div>
    <div class="notice"><b>阅读前必读：</b>全书由脱敏教学样例整理，地名、坐标与本机路径已移除，空间图采用相对空气站的距离（km）。样例数值仅用于方法教学与流程演示，不代表任何行政区实测结论；2025 化学评估因 IC/BC 与排放占位仅作工程彩排，不进正式报告结论。</div>
  </div>
</div>
<div class="foot-note">配套：<a href="README.md">README</a> · <a href="学习计划.md">学习计划</a> · <a href="某区案例实操手册.md">实操手册</a> · <a href="自测题库与答案.md">自测题库</a> · <a href="常见报错与诊断对照表.md">报错对照表</a></div>
{common_js()}
<script>
(function(){{const done=loadDone();
  const list={json.dumps([c["id"] for c in CHAPTERS], ensure_ascii=False)};
  const files={json.dumps({c["id"]: "书版/章节/"+c["out"] for c in CHAPTERS}, ensure_ascii=False)};
  let first=list.find(id=>!done.includes(id));
  if(!first)first='L8';
  const b=document.getElementById('continueBtn');
  b.href=files[first];b.textContent=(first==='L8'&&done.includes('L8'))?'重温 L8 结业复盘':'从 '+first+' 继续学习';
}})();
</script>
</body></html>"""
    (ROOT / "index.html").write_text(page, encoding="utf-8")


def build_toc(all_subs):
    items = []
    for i, c in enumerate(CHAPTERS):
        subs = all_subs[c["id"]]
        tags = "".join(f'<span class="tag{" done" if t=="已完成" else (" now" if t=="当前推荐" else "")}">{html.escape(t)}</span>' for t in c["tags"])
        sub_html = "".join(f'<a href="书版/章节/{c["out"]}#{a}">§{k} {html.escape(t)}</a>'
                           for k, (a, t) in enumerate(subs, 1))
        cls = " done" if c["id"] == "L-1" else (" current" if c["id"] == "L0" else "")
        items.append(f"""<article class="chap{cls}" data-ch="{c['id']}" data-days="{c['days']}">
  <div class="no">{html.escape(c['no'])}<small>{html.escape(c['days'])}</small></div>
  <div>
    <h2><a href="书版/章节/{c['out']}">{html.escape(c['title'])}</a></h2>
    <p class="desc">{html.escape(c['summary'])}</p>
    <div class="tags"><span class="tag">前置：{html.escape(c['prereq'])}</span>{tags}</div>
    <div class="sublist">{sub_html}</div>
  </div>
  <div class="side">
    <label><input type="checkbox" data-mark="{c['id']}"> 标记已学完</label>
    <a href="书版/章节/{c['out']}">进入本章 →</a>
  </div>
</article>""")
    qrows = "".join(f'<tr><td><b>{q}</b></td><td>{html.escape(t)}</td><td>{html.escape(ch)}</td></tr>' for q, t, ch in QMAP)
    page = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>课程目录 · 大气颗粒物源模型系统课程</title>
<link rel="stylesheet" href="{CSS}"></head><body>
{topbar('toc')}
<div class="toc-wrap">
  <div class="toc-head">
    <div><h1>全书目录</h1><p>共 10 章 · 顺序阅读用「上一章 / 下一章」，跳读用下方小节直达或问题索引</p></div>
    <div class="progress-box"><div class="txt"><b>学习进度</b><span id="pTxt">已学完 1 / 10 章</span></div>
      <div class="bar"><div class="fill" id="pFill"></div></div>
      <div class="txt"><span id="pNext">下一章：L0</span><a href="index.html">封面</a></div></div>
  </div>
  <div class="filter">
    <button class="on" data-filter="all">全部章节</button>
    <button data-filter="seq">只看顺序路径</button>
    <button data-filter="q">按问题跳读（Q1—Q5）</button>
    <button data-filter="tools">工具速查入口</button>
  </div>
  <div id="qPanel" style="display:none;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:16px 20px;margin-bottom:18px">
    <h3 style="margin:0 0 8px;color:var(--blue)">五项能力验收 → 对应章节</h3>
    <table style="border-collapse:collapse;width:100%;font-size:13.5px">
      <tr><th style="background:#f4f6f9;text-align:left;padding:6px 10px;border:1px solid var(--line)">编号</th>
          <th style="background:#f4f6f9;text-align:left;padding:6px 10px;border:1px solid var(--line)">能力问题</th>
          <th style="background:#f4f6f9;text-align:left;padding:6px 10px;border:1px solid var(--line)">对应章节</th></tr>
      {qrows}
    </table>
  </div>
  <div id="toolsPanel" style="display:none;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:16px 20px;margin-bottom:18px">
    <h3 style="margin:0 0 8px;color:var(--blue)">随查工具</h3>
    <div class="badge-links" style="border:none;padding:0;margin:0">
      <a href="术语缩写速查表.md">术语缩写速查表</a>
      <a href="常见报错与诊断对照表.md">常见报错与诊断对照表（25 条）</a>
      <a href="自测题库与答案.md">自测题库与答案</a>
      <a href="某区案例实操手册.md">案例实操手册</a>
      <a href="00_课程验收清单.md">课程验收清单</a>
      <a href="学习计划.md">31 日学习计划</a>
    </div>
  </div>
  <div class="chapters" id="chapters">{''.join(items)}</div>
</div>
{common_js()}
<script>
const done0=loadDone();
document.querySelectorAll('[data-mark]').forEach(cb=>{{
  const id=cb.dataset.mark;cb.checked=done0.includes(id);
  cb.addEventListener('change',()=>{{markDone(id,cb.checked);refresh();}});
}});
function refresh(){{
  const d=loadDone();const all={json.dumps([c["id"] for c in CHAPTERS], ensure_ascii=False)};
  const files={json.dumps({c["id"]: "书版/章节/"+c["out"] for c in CHAPTERS}, ensure_ascii=False)};
  document.getElementById('pTxt').textContent='已学完 '+d.length+' / '+all.length+' 章';
  document.getElementById('pFill').style.width=(d.length/all.length*100)+'%';
  const nxt=all.find(id=>!d.includes(id));
  document.getElementById('pNext').textContent=nxt?('下一章：'+nxt):'全部完成，可重温任意章节';
  document.querySelectorAll('[data-ch]').forEach(el=>el.classList.toggle('done',d.includes(el.dataset.ch)));
}}
refresh();
document.querySelectorAll('.filter button').forEach(b=>b.addEventListener('click',()=>{{
  document.querySelectorAll('.filter button').forEach(x=>x.classList.remove('on'));b.classList.add('on');
  const f=b.dataset.filter;
  document.getElementById('qPanel').style.display=f==='q'?'block':'none';
  document.getElementById('toolsPanel').style.display=f==='tools'?'block':'none';
  document.querySelectorAll('[data-ch]').forEach(el=>{{
    const show=(f==='all')||(f==='seq')||(f==='q'&&['L0','L1','L3','L5','L6'].includes(el.dataset.ch))||(f==='tools'&&['L2','L3','L4','L6','L8'].includes(el.dataset.ch));
    el.style.display=show?'grid':'none';
  }});
}}));
</script>
</body></html>"""
    (ROOT / "00_目录.html").write_text(page, encoding="utf-8")


def build_chapters():
    all_subs = {}
    for i, c in enumerate(CHAPTERS):
        body, subs = read_chapter(c)
        all_subs[c["id"]] = subs
        nav = "".join(f'<li><a href="#{a}">{html.escape(t)}</a></li>' for a, t in subs)
        allch = "".join(
            f'<li><a class="{"this" if x["id"]==c["id"] else ""}" href="{x["out"]}">{html.escape(x["no"])} · {html.escape(x["title"].split("：")[0])}</a></li>'
            for x in CHAPTERS)
        prev = CHAPTERS[i - 1] if i > 0 else None
        nxt = CHAPTERS[i + 1] if i < len(CHAPTERS) - 1 else None
        pager = ""
        if prev:
            pager += f'<a href="{prev["out"]}"><span>← 上一章</span>{html.escape(prev["no"])} · {html.escape(prev["title"].split("：")[0])}</a>'
        if nxt:
            pager += f'<a href="{nxt["out"]}" style="text-align:right"><span>下一章 →</span>{html.escape(nxt["no"])} · {html.escape(nxt["title"].split("：")[0])}</a>'
        page = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(c['no'])} · {html.escape(c['title'])}</title>
<link rel="stylesheet" href="../book.css"></head><body>
{topbar('chapter')}
<div class="reader">
<aside class="sidebar">
  <h4>本章目录</h4><ol>{nav}</ol>
  <h4>全书章节</h4><ul class="all-ch">{allch}</ul>
  <p style="font-size:11.5px;color:var(--muted);margin-top:14px">
  <a href="../../00_目录.html">完整目录</a> · <a href="../../index.html">封面</a><br>
  <a href="../../术语缩写速查表.md">术语速查</a> · <a href="../../常见报错与诊断对照表.md">报错对照</a></p>
</aside>
<main class="chapter">
  <div class="eyebrow">第 {html.escape(c['no'])} 章 ｜ {html.escape(c['days'])} ｜ 前置：{html.escape(c['prereq'])}</div>
  {body}
  <div class="pager">{pager}</div>
  <div class="mark-done"><button id="doneBtn" type="button">标记本章已学完</button></div>
</main>
</div>
<div class="foot-note">大气颗粒物源模型系统课程 · 书版脱敏公开教学版 ｜ 样例数值仅作方法教学，不进正式报告结论</div>
{common_js()}
<script>
(function(){{const id='{c['id']}';const btn=document.getElementById('doneBtn');
  function sync(){{btn.textContent=loadDone().includes(id)?'✓ 已学完（点击取消）':'标记本章已学完';}}
  sync();btn.addEventListener('click',()=>{{const on=!loadDone().includes(id);markDone(id,on);sync();}});
}})();
</script>
</body></html>"""
        (CH / c["out"]).write_text(page, encoding="utf-8")
    return all_subs


if __name__ == "__main__":
    subs = build_chapters()
    build_cover()
    build_toc(subs)
    print(f"BUILT {len(CHAPTERS)} chapters + cover + toc")
