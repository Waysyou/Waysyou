"""Rebuild the public GitHub profile. Only the marked section is managed."""
from pathlib import Path
import argparse
from hashlib import sha256
import json
import os
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

from cards import (BASE, BIO, PROJECTS, DEFAULT_PINS, quick_links, PULLS, ROOT, ASSETS, STYLE,
                   FG, ACC, MUTED, SUB, BODY, fetch, collect, txt, icon, esc, rect,
                   panel, lighting, clip)
from charts import snake_map, line_chart

TILE_WIDTH = 512
COMPACT = 208
HEADER = (1056, 408)
MOBILE = (400, 676)
NARROW = "(max-width: 650px), (min-width: 768px) and (max-width: 940px)"


def overview(d, mobile=False, *, animated=True):
    width, height = MOBILE if mobile else HEADER
    out = [rect(0, 0, width, height)]
    out.append(txt(16, 40, "Waysyou", 32 if mobile else 36, FG, 600, space=-.36))
    if mobile:
        # Keep the two bio sentences intact, including their punctuation.
        for i, (sentence, at) in enumerate(zip(BIO, ("智能体", "可验证"))):
            first, _, last = sentence.partition(at)
            out.append(txt(16, 76 + i*58, first, 17, BODY))
            out.append(txt(16, 102 + i*58, at+last, 17, BODY))
    else:
        for i, line in enumerate(BIO):
            out.append(txt(16, 82 + 32*i, line, 18, BODY))

    x, y, w, h = (16, 188, 368, 88) if mobile else (688, 12, 352, 112)
    out.append(panel(x, y, w, h, inset=True))
    stats = [("repo", "公开仓库", d["count"]), ("star", "Stars", d["stars"]), ("fork", "Forks", d["forks"])]
    for i, (symbol, label, num) in enumerate(stats):
        cx = round(x + w * (.19 + .32*i))
        baseline = y + (30 if mobile else 40)
        start = cx - (41 if not i else 31)
        out.append(icon(symbol, start, baseline-14, 18, SUB, 1.65))
        out.append(txt(start+24, baseline, label, 14, BODY, 500))
        out.append(txt(cx, baseline+(36 if mobile else 42), num, 26 if mobile else 28, FG, 600, True, "middle"))

    heat_y = 304 if mobile else 160
    trend_x, trend_y = (16, 488) if mobile else (688, 160)
    out.append(f'<g transform="translate(16 {heat_y})">'+snake_map(d, mobile, animated)+'</g>')
    out.append(f'<g transform="translate({trend_x} {trend_y})">'+line_chart(d, mobile)+'</g>')
    return "".join(out)


def project(name, mobile=False):
    symbol, short, copy, lang, *tags = PROJECTS[name]
    if mobile:
        return "".join([
            panel(8, 7, 192, 169, r=21),
            panel(24, 22, 40, 40, r=14, inset=True), icon(symbol, 34, 32, 20, ACC),
            icon("arrow", 165, 32, 19, SUB),
            txt(24, 90, name, 17, FG, 600, space=-.36),
            txt(24, 119, short, 15, BODY),
            txt(24, 151, lang, 14, SUB, 500)
        ])
    return "".join([
        panel(16, 12, 480, 168),
        panel(44, 35, 46, 46, r=16, inset=True), icon(symbol, 55, 46, 24, ACC, 1.75),
        txt(106, 65, name, 21, FG, 600, space=-.3), icon("arrow", 448, 47, 21, MUTED),
        txt(44, 114, copy, 16, BODY),
        txt(44, 150, "   /   ".join([lang]+tags), 14, SUB, 500)
    ])


def linkrow(title, symbol, day, version="", mobile=False):
    if mobile:
        return "".join([
            panel(8, 7, 192, 100, r=20),
            txt(23, 36, clip(title, 21), 14.4 if len(title)>18 else 15.5, FG, 600, space=-.28),
            txt(23, 64, clip(version, 17), 14, BODY, 500, True) if version else "",
            txt(23, 87 if version else 79, day, 14, SUB, 400, True),
            icon("arrow", 165, 72 if version else 64, 17, SUB)
        ])
    return "".join([
        panel(16, 10, 480, 70, r=21), icon(symbol, 42, 34, 21, ACC),
        txt(77, 51, clip(title, 17 if version else 28), 16, FG, 600, space=-.16),
        txt(330, 51, clip(version, 10), 14, BODY, 500, True, "end") if version else "",
        txt(436, 51, day, 14, SUB, 400, True, "end"), icon("arrow", 454, 36, 17, MUTED)
    ])


def pullrow(p, mobile=False):
    name, number, description, _ = p
    if mobile:
        return "".join([
            panel(8, 7, 192, 106, r=20),
            txt(23, 38, name, 15, FG, 600, space=-.35),
            txt(23, 81, "#"+str(number), 15, SUB, 500, True),
            icon("tick", 116, 68, 15, ACC, 2), txt(184, 81, "已合并", 15, BODY, 500, False, "end")
        ])
    return "".join([
        panel(16, 11, 480, 112), icon("pr", 43, 37, 21, ACC),
        txt(78, 54, name, 17, FG, 600, space=-.18),
        txt(434, 54, "#"+str(number), 14, SUB, 500, True, "end"), icon("arrow", 454, 40, 17, MUTED),
        txt(44, 94, description, 15, BODY), icon("tick", 402, 81, 15, ACC, 2),
        txt(466, 94, "已合并", 14, BODY, 500, False, "end")
    ])


def titlebar(label, mobile=False):
    w, h = (COMPACT, 41) if mobile else (TILE_WIDTH, 48)
    return rect(0, 0, w, h, r=12) + txt(8 if mobile else 16, 30 if mobile else 36, label, 19 if mobile else 23, FG, 600)


def write_file(path,content):
    encoded=content.encode('utf8')
    if path.exists() and path.read_bytes()==encoded:
        return
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+".part")
    temp.write_bytes(encoded)
    os.replace(temp,path)

def addr(href):
    u=urlsplit(href)
    if u.scheme!='https' or u.netloc not in ('github.com','waysyou.github.io'):
        raise ValueError("Expected public GitHub URL")
    return esc(href)

class Site:
    def __init__(self):
        self.md=[]
        self.assets={}

    def source(self,slug):
        # Stable for unchanged files. Each new image gets a fresh browser/cache URL.
        content = (self.assets[slug] + "\n").encode("utf8")
        version = sha256(content).hexdigest()[:12]
        return f"./assets/{slug}.svg?v={version}"

    def art(self,slug,w,h,pieces,alt,href=None,width='100%',small=None):
        template=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(alt)}"><title>{esc(alt)}</title>'
        svg=template+'<style>'+STYLE+'</style>'+lighting(pieces)+pieces+'</svg>'
        ET.fromstring(svg)
        self.assets[slug]=svg
        img=f'<img src="{self.source(slug)}" width="{width}" alt="{esc(alt)}">'
        if small:
            sw,sh,sub=small
            self.art(slug+'-sm',sw,sh,sub,alt)
            img=f'<picture><source media="{NARROW}" srcset="{self.source(slug+"-sm")}">'+img+'</picture>'
        if href:
            link=addr(href)
            img=f'<a href="{link}">{img}</a>'
        return img

    def grid(self, rows):
        # A single paragraph keeps horizontal and vertical shadow gaps consistent.
        self.md.append('<p align="center">'+'<br>\n'.join(' '.join(row) for row in rows)+'</p>')

    def build(self,d):
        alt='Waysyou · '+' '.join(BIO)+f' 过去一年贡献 {d["total"]} 次，公开仓库 {d["count"]} 个，Stars {d["stars"]}，Forks {d["forks"]}。'
        hero=self.art('overview', *HEADER, overview(d), alt)
        self.art('overview-mobile', *MOBILE, overview(d,True), alt)
        # Prefer a genuinely static image when the browser requests less motion.
        # Some browsers do not pass this preference through to an SVG in an img.
        self.art('overview-still', *HEADER, overview(d,animated=False), alt)
        self.art('overview-mobile-still', *MOBILE, overview(d,True,animated=False), alt)
        reduce='(prefers-reduced-motion: reduce)'
        narrow_reduce=', '.join(reduce+' and '+query for query in NARROW.split(', '))
        self.md.append('<p align="center"><picture>'
                       f'<source media="{narrow_reduce}" srcset="{self.source("overview-mobile-still")}">'
                       f'<source media="{reduce}" srcset="{self.source("overview-still")}">'
                       f'<source media="{NARROW}" srcset="{self.source("overview-mobile")}">'
                       +hero+'</picture></p>')
        released=d.get("last_two_release",False)
        self.md.append(' · '.join('['+label+']('+url+')' for label,url in quick_links(released)))
        repo_url=BASE+'?tab=repositories'
        self.md.append('### 精选项目')
        projects=[]
        for name in d.get("featured", DEFAULT_PINS):
            _,_,copy,*tags=PROJECTS[name]
            alt=f"{name} · {copy} {' / '.join(tags)}"
            projects.append(self.art('project-'+name.lower(),TILE_WIDTH,202,project(name),
                                     alt,BASE+'/'+name,'49%',
                                     (COMPACT,189,project(name,mobile=True))))
        self.grid([projects[i:i+2] for i in range(0,len(projects),2)])

        if not released:
            self.md.append('Last Two 可[从源码运行]('+BASE+'/Last-Two#open-it)，便携版尚未发布。')
        labels=[('new','新建项目'),('release','版本发布')]
        headings=[self.art('label-'+code,TILE_WIDTH,48,titlebar(label),label,
                           width='49%',small=(COMPACT,41,titlebar(label,True))) for code,label in labels]
        rows=[headings]
        columns=[[],[]]
        for j,items in enumerate([d['new'],d['rel']]):
            for idx,item in enumerate(items):
                if j==0:
                    name,date,link=item
                    sym,tag='repo',''
                else:
                    published,name,tag,link=item
                    date,sym=published[:10],'tag'
                args=(name,sym,date.replace('-','.'),tag)
                alt=' '.join(s for s in (name,tag) if s)+' · '+date
                columns[j].append(self.art(f'{labels[j][0]}-{idx+1}',TILE_WIDTH,100,
                                           linkrow(*args),alt,link,'49%',(COMPACT,122,linkrow(*args,mobile=True))))
        for index in range(max(len(c) for c in columns)):
            rows.append([c[index] if len(c)>index else self.art('blank',TILE_WIDTH,100,'','',width='49%') for c in columns])
        self.grid(rows)
        self.md.append('### 开源协作')
        self.grid([[self.art('pr-'+str(p[1]),TILE_WIDTH,145,pullrow(p),
                             f'{p[0]} #{p[1]} · {p[2]} · 已合并',p[3],'49%',
                             (COMPACT,128,pullrow(p,True))) for p in PULLS]])
        self.md.append('[进点双子星 · 团队分工]('+BASE+'/JDXZX-SimulAgent/blob/main/CONTRIBUTORS.md) · [全部公开仓库]('+repo_url+')')

    def export(self):
        marker='<!-- waysyou:begin -->'
        end='<!-- waysyou:end -->'
        old=(ROOT/'README.md').read_text(encoding='utf8') if (ROOT/'README.md').exists() else marker+'\n'+end+'\n'
        if old.count(marker)!=1 or old.count(end)!=1 or old.index(end)<old.index(marker):
            raise RuntimeError('Expected an existing generated region. The unmarked README was left intact.')
        body='\n\n'.join(self.md)
        md=old[:old.index(marker)]+marker+'\n'+body+'\n'+old[old.index(end):]
        for slug,art in self.assets.items():
            write_file(ASSETS/(slug+'.svg'), art+'\n')
        write_file(ROOT/'README.md',md)

def main():
    arg=argparse.ArgumentParser()
    arg.add_argument('--snapshot',type=Path,help='Saved GraphQL response for local testing')
    op=arg.parse_args()
    profile=json.loads(op.snapshot.read_text(encoding='utf8'))["data"]["user"] if op.snapshot else fetch()
    data=collect(profile)
    site=Site()
    site.build(data)
    site.export()
    print(data['today'],data['total'],'contributions,',data['count'],'repos,',data['stars'],'stars,',data['forks'],'forks')
    print('New:', [x[0] for x in data['new']])
    print('Release:',[x[1:3] for x in data['rel']])

if __name__=='__main__':
    main()
