"""Profile content and paginated public GitHub data. Requires Python 3.10+ and gh."""
import html
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "profile"
ASSETS = ROOT / "assets"
USER = "Waysyou"
BASE = f"https://github.com/{USER}"
QUERY = (DIR / "profile.graphql").read_text(encoding="utf8")
BIO = (
    "软件工程专业在读，专注于 AI 应用开发、智能体工作流与自动化工具。",
    "热衷于将实际需求转化为可运行、可验证、可持续维护的软件产品。",
)
# Keep long and compact copy together, even if the pins are rearranged.
# The first six are also the fallback when GitHub returns an incomplete selection.
PROJECTS = {
    "codex-console": ("terminal", "多智能体开发与验收", "分派编码任务，独立复核改动，在本机运行验收测试。", "JavaScript", "MCP", "Codex", "Antigravity"),
    "Last-Two": ("draft", "英雄联盟禁选推演", "推演决胜局的禁选组合，找出最值得加练的中野搭配。", "TypeScript", "Python", "英雄联盟 BP"),
    "low-token-agent-skills": ("terminal", "低上下文 Agent 工具", "把日志摘要、项目盘点和 Codex 用量审计移出模型上下文。", "Python", "零依赖", "Agent 工具"),
    "TraceGuard": ("flow", "Agent 运行轨迹对比", "对比两版 Agent 运行记录，找出首次偏离预期的操作。", "Python", "轨迹评测", "回归测试"),
    "moonprose": ("type", "中文 Markdown 检查", "检查中文 Markdown 排版，支持只检查 PR 改动行。", "MoonBit", "CLI", "GitHub Actions"),
    "JDXZX-SimulAgent": ("audio", "本地中英语音同传", "将中文演讲逐段译成英文，支持语音合成和片段回听。", "Python", "Sherpa-ONNX", "Qwen2.5", "Piper"),
    "rider-rest-stop": ("route", "骑手驿站与路线规划", "比较驿站绕行和停留时间，估算剩余的配送时间。", "TypeScript", "React", "高德地图", "OCR"),
    "tongju": ("files", "多文档金额与日期核对", "比对 Word 与 Excel 的日期、人数和金额，定位原文。", "Python", "文档核对", "本地模型"),
    "Campus-Reborn": ("box", "校园建模与航拍动画", "用 Blender 搭建校园，沿规划路线生成连续航拍镜头。", "Python", "Blender", "3D 动画"),
}
# Keep the fallback aligned with the six native GitHub pins. The live order is
# read from GraphQL, while this list keeps a useful README when the API is down.
DEFAULT_PINS = (
    "codex-console",
    "Last-Two",
    "low-token-agent-skills",
    "TraceGuard",
    "moonprose",
    "JDXZX-SimulAgent",
)


def featured(user):
    """Follow the configured six public pins and their native GitHub order."""
    nodes = (user.get("pinnedItems") or {}).get("nodes") or []
    by_owner = {f"{USER}/{name}": name for name in PROJECTS}
    pins = [by_owner.get(node.get("nameWithOwner")) for node in nodes if node]
    if len(pins) == len(set(pins)) == 6 and None not in pins and set(pins) == set(DEFAULT_PINS):
        return tuple(pins)
    return DEFAULT_PINS


def quick_links(last_two_release):
    console = ("控制台下载", BASE+"/codex-console/releases/latest")
    case = ("Last Two 复盘", BASE+"/Last-Two/blob/main/docs/CASE_STUDY.md")
    if last_two_release:
        case = ("Last Two 最新版", BASE+"/Last-Two/releases/latest")
    return [console, case, ("TOON 转换", "https://waysyou.github.io/toon4/")]


PULLS = [
    ("Minecraft-Desktop-Pet", 14, "新增可选的 74 键立体机械键盘样式", "https://github.com/DLmember/Minecraft-Desktop-Pet/pull/14"),
    ("privateer-sdk", 415, "校正文档中的 Go 版本要求，与 go.mod 对齐", "https://github.com/privateerproj/privateer-sdk/pull/415")
]
# The README sits on GitHub white. Instruments share one nearly-white surface.
PAPER = "#ffffff"
CARD = "#f8fafc"
FG = "#3d4451"
BODY = "#495669"
SUB = "#5d6b80"
MUTED = "#667387"
ACC = "#6d5dfc"
EMPTY = "#e3e8ef"
ICONS = {
    "terminal":"M5 4h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2ZM7 9l3 3-3 3M13 15h4",
    "draft":"M4 3h5v5H4zM15 16h5v5h-5zM15 5h6m-3-3v6M3 19l5-5m-5 0 5 5M10 14l4-4",
    "arrow":"M6 18 18 6 M7 6h11v11",
    "flow":"M6 8v8M18 8v8M6 11c0 4 12-2 12 4 M6 2.3a2.8 2.8 0 1 0 .01 0M6 16a2.8 2.8 0 1 0 .01 0M18 2.3a2.8 2.8 0 1 0 .01 0M18 16a2.8 2.8 0 1 0 .01 0",
    "type":"M3 5V3.5h13V5M9.5 4v13M6.5 17h6M3 21h14M15 15l3.8 3.8L22 15M18.7 9v9",
    "files":"M7.5 3h8l4 4v10H7.5zM15 3v5h4M11 11h5M11 14h3M4 7v14h11",
    "audio":"M2 10v4M6 6v12M10 2v20M14 8v8M18 5v14M22 10v4",
    "route":"M7 6a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0ZM7 6h10a3 3 0 0 1 0 6H7a3 3 0 0 0 0 6h10M22 18a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0Z",
    "box":"M12 2 21 7v10l-9 5-9-5V7zM3 7l9 5 9-5M12 12v10M7.5 4.5l9 5v4",
    "repo":"M5 19V4a2 2 0 0 1 2-2h12v16H7a2 2 0 1 0 0 4h12v-4M9 7h6",
    "star":"m12 2 3.1 6.6 7.2 1-5.2 5.1 1.2 7.1-6.3-3.4-6.3 3.4 1.2-7.1-5.2-5.1 7.2-1Z",
    "fork":"M6 7v2.5a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2V7M12 11.5V17M6 2a2.5 2.5 0 1 0 .01 0M18 2a2.5 2.5 0 1 0 .01 0M12 17a2.5 2.5 0 1 0 .01 0",
    "tag":"M3 4v7l10 10 8-8L11 3H4a1 1 0 0 0-1 1zM8 6.8A1.2 1.2 0 1 0 8.01 6.8",
    "pr":"M6 7v10m0-15a2.5 2.5 0 1 0 .01 0M6 17a2.5 2.5 0 1 0 .01 0M18 17a2.5 2.5 0 1 0 .01 0M18 17v-6a5 5 0 0 0-5-5h-1M15 3l-3 3 3 3",
    "map":"M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2zM9 3v16M15 5v16",
    "code":"M7 6l-6 6 6 6m10-12 6 6-6 6M14 3l-4 18",
    "film":"M3 5h18v14H3zM10 9l5 3-5 3Z",
    "tick":"M4 12l5 5L20 6"
}

def fetch():
    result = None
    cursor = None
    while True:
        args = ["gh", "api", "graphql", "-F", "query=@-", "-f", f"user={USER}"]
        if cursor:
            args.extend(["-f", "cursor="+cursor])
        raw = subprocess.run(args, input=QUERY.encode(), stdout=subprocess.PIPE, timeout=70, check=True)
        page = json.loads(raw.stdout)
        if page.get("errors") or not page.get("data",{}).get("user"):
            raise RuntimeError("Incomplete data from GitHub")
        profile = page["data"]["user"]
        if result is None:
            result = profile
        else:
            result["repositories"]["nodes"].extend(profile["repositories"]["nodes"])
        paging = profile["repositories"]["pageInfo"]
        if not paging["hasNextPage"]:
            break
        cursor = paging["endCursor"]
    return result

def collect(user):
    repos = user["repositories"]["nodes"]
    if user["login"] != USER or len({r["name"] for r in repos}) != user["repositories"]["totalCount"]:
        raise ValueError("Wrong account or incomplete repository list")
    own = [r for r in repos if not r["isFork"] and not r["isArchived"] and r["name"].lower()!=USER.lower()]
    news = sorted(own,key=lambda r:r["createdAt"],reverse=True)[:3]
    rel = []
    last_two_release = False
    for r in own:
        a = r["latestRelease"]
        if a and a["publishedAt"] and not a["isDraft"] and not a["isPrerelease"]:
            if r["name"] == "Last-Two":
                last_two_release = True
            rel.append((a["publishedAt"],r["name"],a["tagName"],a["url"]))
    rel = sorted(rel,reverse=True)[:3]
    cc = user["contributionsCollection"]["contributionCalendar"]
    days = [[(d["date"],int(d["contributionCount"])) for d in w["contributionDays"]] for w in cc["weeks"]]
    if not days or sum(n for w in days for _,n in w)!=cc["totalContributions"]:
        raise ValueError("Contribution count mismatch")
    return dict(featured=featured(user), last_two_release=last_two_release,
                count=len(repos),stars=sum(r["stargazerCount"] for r in repos),
                forks=sum(r["forkCount"] for r in repos),weeks=days,
                total=cc["totalContributions"],today=days[-1][-1][0],
                new=[(r["name"],r["createdAt"][:10],r["url"]) for r in news],rel=rel)

STYLE = """text{font-family:Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Microsoft YaHei','Noto Sans CJK SC',sans-serif;font-kerning:normal}
.num{font-variant-numeric:tabular-nums lining-nums;font-feature-settings:'tnum' 1}
.still{display:none}@media(prefers-reduced-motion:reduce){.still{display:inline}.motion{display:none}}"""

# Work in sRGB so a soft grey shadow stays neutral across SVG renderers.
def lighting(body):
    defs=[]
    if "url(#raised)" in body:
        defs.append("""<filter id="raised" x="-25%" y="-50%" width="150%" height="200%" color-interpolation-filters="sRGB">
<feDropShadow in="SourceGraphic" dx="-6" dy="-6" stdDeviation="6" flood-color="#ffffff" result="light"/>
<feDropShadow in="SourceGraphic" dx="5" dy="6" stdDeviation="6.5" flood-color="#b8bcc2" flood-opacity=".48" result="shade"/>
<feMerge><feMergeNode in="light"/><feMergeNode in="shade"/></feMerge></filter>""")
    if "url(#well)" in body:
        defs.append("""<filter id="well" x="-15%" y="-40%" width="130%" height="180%" color-interpolation-filters="sRGB">
<feGaussianBlur in="SourceAlpha" stdDeviation="3.6" result="soft"/>
<feOffset in="soft" dx="3.5" dy="3.5" result="a"/>
<feOffset in="soft" dx="-3.5" dy="-3.5" result="b"/>
<feComposite in="SourceAlpha" in2="a" operator="out" result="top"/>
<feComposite in="SourceAlpha" in2="b" operator="out" result="bottom"/>
<feFlood flood-color="#b8bcc2" flood-opacity=".63" result="grey"/>
<feComposite in="grey" in2="top" operator="in" result="inner"/>
<feFlood flood-color="#ffffff" result="white"/>
<feComposite in="white" in2="bottom" operator="in" result="rim"/>
<feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="inner"/><feMergeNode in="rim"/></feMerge></filter>""")
    return "<defs>"+"".join(defs)+"</defs>" if defs else ""

def panel(x,y,w,h,*,inset=False,r=24):
    light="well" if inset else "raised"
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{CARD}" filter="url(#{light})"/>'

def esc(v):
    return html.escape(str(v),quote=True)

def txt(x,y,label,size=16,color=FG,bold=400,mono=False,anchor="start",space=0):
    cls=' class="num"' if mono else ""
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{bold}" fill="{color}" text-anchor="{anchor}" letter-spacing="{space}"{cls}>{esc(label)}</text>'

def icon(name,x,y,size=20,color=SUB,stroke=1.7):
    return f'<path d="{ICONS[name]}" transform="translate({x} {y}) scale({size/24:.4f})" fill="none" stroke="{color}" stroke-width="{stroke}" stroke-linejoin="round" stroke-linecap="round"/>'

def rect(x,y,w,h,color=PAPER,r=24):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"/>'

def clip(s,n):
    s="".join(c for c in s if c.isprintable())
    return s if len(s)<=n else s[:n-1]+"…"

def heat_color(n):
    if n<=0: return EMPTY
    return ("#c8c1ff","#aca2ff","#9083fe",ACC)[int(n>=3)+int(n>=8)+int(n>=20)]
