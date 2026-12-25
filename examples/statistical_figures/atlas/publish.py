"""Compose a reading copy without rescaling the individual 183 mm PDFs."""

import base64
import csv
import json
import re
import subprocess
from pathlib import Path

from matplotlib.font_manager import FontProperties, findfont
from PIL import Image
from pypdf import PdfReader, PdfWriter
from pypdf.annotations import Link
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

book = json.loads(Path("catalogue.json").read_text())
refs = json.loads(Path("references.json").read_text())
assert len(book) == 23 and all(len(e["panels"]) == 4 for e in book)
tmp = Path("tmp")
tmp.mkdir(exist_ok=True)


def run(cmd):
    return subprocess.check_output(cmd, text=True)


def render(inp, out, w):
    run(
        [
            "pdftoppm",
            "-singlefile",
            "-png",
            "-scale-to-x",
            str(w),
            "-scale-to-y",
            "-1",
            str(inp),
            str(out),
        ]
    )
    return base64.b64encode(Path(str(out) + ".png").read_bytes()).decode()


report = []
for path in sorted(Path("figures").glob("*.pdf")) + sorted(Path("single").glob("*.pdf")):
    single = path.parent.name == "single"
    arts = PdfReader(path).pages[0]
    w, h = [float(z) / 72 * 25.4 for z in (arts.mediabox.width, arts.mediabox.height)]
    fonts = run(["pdffonts", str(path)]).splitlines()[2:]
    assert all("TrueType" in k and re.search(r"yes\s+yes\s+yes", k) for k in fonts)
    assert "Simulated data" in arts.extract_text() and not list(arts.images)
    assert abs(w - (89 if single else 183)) < 0.01 and h <= 170
    svg = path.with_suffix(".svg").read_text()
    assert "<text" in svg and "<image" not in svg
    png = path.with_suffix(".png")
    im = Image.open(png)
    assert abs(im.info["dpi"][0] - 600) < 0.1 and abs(im.width - w * 600 / 25.4) < 1.1
    if im.mode == "RGBA":
        assert im.getextrema()[-1] == (255, 255)
        im.convert("RGB").save(png, dpi=(600, 600))
    info = json.loads(Path("checks/" + path.stem[:3] + ".json").read_text())
    assert not info["layout"] and info["body_min"] >= 5 and info["max_pt"] == 8
    report.append(
        [
            path.stem,
            round(w, 2),
            round(h, 2),
            im.width,
            im.height,
            600,
            len(fonts),
            svg.count("<text"),
            path.stat().st_size,
        ]
    )
assert len(report) == 35
with open("checks/exports.tsv", "w") as f:
    t = csv.writer(f, delimiter="\t")
    t.writerow(
        [
            "figure",
            "width_mm",
            "height_mm",
            "png_width",
            "png_height",
            "dpi",
            "embedded_TrueType_fonts",
            "svg_texts",
            "pdf_bytes",
        ]
    )
    t.writerows(report)
mm = 72 / 25.4
W = 210 * mm
H = 252 * mm
for n, f in [
    ("H", FontProperties(family="HarmonyOS Sans SC", weight="bold")),
    ("T", "Droid Sans Fallback"),
    ("L", "Liberation Sans"),
]:
    fm.registerFont(TTFont(n, findfont(f, fallback_to_default=False)))
ink = "#202427"
gray = "#465662"
blue = "#005D8D"


def calc(ch, b):
    return "H" if b else "L" if ord(ch) < 256 or ch in "–−±×₂αβ≥≤" else "T"


def width(s, z=9, b=False):
    return sum(fm.stringWidth(ch, calc(ch, b), z) for ch in s)


def text(x, y, s, z=9, c=ink, b=False, align="left"):
    obj = doc.beginText()
    ww = width(s, z, b)
    left = x - ww if align == "right" else x
    assert left >= 0 and left + ww <= W and y <= H - 1, (s, ww)
    obj.setTextOrigin(left, H - y)
    obj.setFillColor(HexColor(c))
    old = ""
    for ch in s:
        fn = calc(ch, b)
        if old != fn:
            obj.setFont(fn, z)
            old = fn
        obj.textOut(ch)
    doc.drawText(obj)


def line(y, x=38, x2=W - 38, c="#C2CDD1"):
    doc.setStrokeColor(HexColor(c))
    doc.setLineWidth(0.55)
    doc.line(x, H - y, x2, H - y)


def para(x, y, s, maxw, z=9, colour=ink, lh=13):
    row = ""
    for token in re.findall(r"[A-Za-z0-9_.%()–+-]+|.", s):
        if width(row + token, z) > maxw:
            text(x, y, row, z, colour)
            y += lh
            row = ""
        row += token
    if row:
        text(x, y, row, z, colour)
    return y


def ext(x, y, label, href, z=8):
    text(x, y, label, z, blue, True)
    w = width(label, z, True)
    doc.linkURL(href, (x, H - y - 2, x + w, H - y + z + 1), relative=0, thickness=0)
    return x + w + 16


def stamp(s):
    text(38, 32, "PlasmidSolver    /    " + s, 8.5, blue, True)
    text(W - 38, 32, "模拟数据    ·    X、Y 两组各 12 个样本", 8.4, gray, False, "right")


def foot(s):
    line(H - 41)
    text(38, H - 23, s, 8, gray)
    text(W - 38, H - 23, "返回目录", 8.5, blue, True, "right")


doc = Canvas("tmp/sheets.pdf", pagesize=(W, H))
stamp("FIGURE ATLAS")
text(38, 78, "宏基因组统计图册", 25, ink, True)
text(38, 106, "23 个主题   /   92 个面板   /   120 个共享候选特征", 11, gray)
line(128, c=ink)
text(38, 155, "按阶段阅读", 11, blue, True)
text(308, 155, "队列统计与新增分析", 11, blue, True)
links = []
for i, p in enumerate(book):
    u = 38 + 270 * (i // 12)
    y = 184 + 29 * (i % 12)
    if i >= 17:
        doc.setFillColor(HexColor("#EAF3F7"))
        doc.rect(u - 4, H - y - 9, 250, 28, stroke=0, fill=1)
    text(u, y, f"F{i + 1:02}", 8.6, blue, True)
    text(u + 27, y, p["title"], 9.3, ink, True)
    line(y + 9, u, u + 246)
    links.append((u - 2, H - y - 9, u + 246, H - y + 18))
text(308, 503, "浅蓝底为新增主题，点击图名跳转。", 8, gray)
text(38, 550, "使用说明", 11, blue, True)
para(
    38,
    573,
    "各幅英文统计图均按双栏原尺寸呈现，中文图注与文献放在图外。图内的圆点和三角形用于区分两组。箱体由第 25 至 75 百分位界定，横线为中位数，须线延至 1.5 倍四分位距内的最远观测值。",
    W - 76,
)
para(
    38,
    614,
    "本图册在模拟表上计算统计结果。读段、分型、注释等分支采用独立的示例汇总，未运行全部工具。图中没有真实研究对象，不能用于性能评估或生物学推断。",
    W - 76,
)
line(H - 41)
text(38, H - 23, "图稿另附独立 PDF、SVG 和 PNG。", 8, gray)
text(W - 38, H - 23, "图形规范与文献  /  末页", 8.5, blue, True, "right")
doc.showPage()
imgs = {}
captions = [
    "# 统计图注与文献索引",
    "",
    "模拟队列。独立两组各 12 个样本，候选特征为共享片段。箱线图显示中位数、上下四分位数和 1.5 倍四分位距内的最远观测值。",
]
for p in book:
    k = p["no"]
    fid = f"F{k:02}"
    stamp(fid)
    text(38, 60, p["title"], 15, ink, True)
    text(W - 38, 59, p["source"], 8, gray, False, "right")
    line(72)
    bottom = 80 + p["height"] * mm
    y = bottom + 16
    line(y - 7)
    y = para(38, y + 9, p["summary"], W - 76, 9, ink, 12) + 18
    captions += ["", f"## {fid}　{p['title']}", "", p["summary"], ""]
    for v in p["panels"]:
        text(38, y, v["letter"], 9.4, ink, True)
        desc = v["cn"] + "　" + v["desc"]
        y = para(52, y, desc, W - 90, 8.45, ink, 11) + 14
        captions.append(f"- **{v['letter']}　{v['name']}**　" + desc)
    y = para(38, y + 3, p["note"], W - 76, 8.2, gray, 11) + 16
    captions += ["", p["note"], ""]
    if p["refs"]:
        text(38, y, "图形参考", 8.3, gray, True)
        u = 90
        for ref in p["refs"]:
            label, title, url, reason = refs[ref]
            u = ext(u, y, label, url)
            captions.append(f"- [{label} · {title}]({url})　" + reason)
    assert y < H - 42, (k, y)
    foot("图形为独立示例。导出规格见末页，面板说明与数据表另附。")
    doc.showPage()
    imgs[fid] = render("figures/" + fid + ".pdf", "tmp/" + fid + "_web", 1512)
    for v in p["panels"]:
        if "single" in v:
            n = v["single"]
            imgs[n] = render("single/" + n + ".pdf", "tmp/" + n + "_web", 900)
stamp("SOURCES")
text(38, 63, "制图规范与参考文献", 16, ink, True)
para(
    38,
    91,
    "原图宽 183 mm，另有 12 幅独立面板宽 89 mm。正文 5–7 pt，复合图面板字母 8 pt。使用 Liberation Sans 字体。PDF 嵌入 TrueType 字体，SVG 保留文字对象，600 dpi PNG 用于预览和汇报。",
    W - 76,
    9,
    gray,
)
y = 134
for j, (name, title, url, detail) in enumerate(refs.values()):
    line(y - 11)
    label = name + "   /   " + (url.split("/")[-1] if j >= 2 else title)
    ext(38, y + 3, label, url, 8.6)
    if j >= 2:
        y = para(38, y + 16, title, W - 76, 8.5, ink, 10)
    else:
        y += 3
    y = para(38, y + 12, detail, W - 76, 8, gray, 10) + 24
assert y < H - 18, y
foot("蓝色文献链接可打开原文。图册未使用论文的图像或原始研究数据。")
doc.save()
Path("legends.md").write_text("\n".join(captions) + "\n")
pages = PdfReader("tmp/sheets.pdf")
out = PdfWriter()
for i, source_page in enumerate(pages.pages):
    page = out.add_page(source_page)
    if 1 <= i <= 23:
        p = book[i - 1]
        art = PdfReader(f"figures/F{i:02}.pdf").pages[0]
        page.merge_translated_page(art, 13.5 * mm, H - 80 - p["height"] * mm)
    page.compress_content_streams()
    title = "目录" if not i else ("文献与规格" if i == 24 else f"F{i:02}  " + book[i - 1]["title"])
    out.add_outline_item(title=title, page_number=i)
for i, r in enumerate(links, 1):
    out.add_annotation(0, Link(rect=r, target_page_index=i))
out.add_annotation(0, Link(rect=(W - 160, 8, W - 33, 39), target_page_index=24))
for i in range(1, 25):
    out.add_annotation(i, Link(rect=(W - 117, 8, W - 33, 39), target_page_index=0))
out.add_metadata({"/Title": "PlasmidSolver · 宏基因组统计图册 | 模拟数据"})
Path("output/pdf").mkdir(exist_ok=True, parents=True)
out.write("output/pdf/Atlas.pdf")
render("figures/F22.pdf", "preview", 1280)
Path("tmp/images.json").write_text(json.dumps(imgs))
print("Verified", len(report), "vector + bitmap sets. Atlas pages:", len(out.pages))
