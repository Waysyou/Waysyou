"""Rebuild the public GitHub profile. Only the marked section is managed."""
from pathlib import Path
import argparse
import json
import os
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET
from cards import (BASE,BIO,PROJECTS,QUICK,PULLS,ROOT,ASSETS,STYLE,
                   FG,BG,CARD,MUTED,SUB,BODY,fetch,collect,txt,icon,esc,rect,clip)
from charts import snake_map,line_chart

def window(d,mobile=False):
    width,height=(560,456) if mobile else (1072,416)
    out=[rect(0,0,width,height,CARD,14),
         f'<path d="M0 52V14Q0 0 14 0H{width-14}Q{width} 0 {width} 14V52Z" fill="#3a3a3c"/>',
         f'<path d="M0 51.5H{width}" stroke="#fff" stroke-opacity=".1"/>']
    out.append(txt(width/2,31,"Waysyou   /   GitHub",15,FG,400,False,"middle").replace("<text ",'<text class="display" '))
    x=20 if mobile else 240
    out.append(txt(x,113,"Waysyou",40,FG,700,space=-.45).replace("<text ",'<text class="display" '))
    out.append(txt(x+1,150,BIO[0],16.4 if mobile else 18,BODY,400))
    out.append(txt(x+1,179,BIO[1],16.4 if mobile else 18,BODY,400))
    stats=[("repo","公开仓库",d['count']),("star","Stars",d['stars']),("fork","Forks",d['forks'])]
    if not mobile:
        out.extend(['<defs><linearGradient id="side" x2="0.7" y2="1"><stop stop-color="#414246"/><stop offset="1" stop-color="#242629"/></linearGradient></defs>',
                    '<path d="M0 52H216V416H14Q0 416 0 402Z" fill="url(#side)"/>',
                    '<path d="M215.5 52v364" stroke="#fff" stroke-opacity=".1"/>',
                    txt(24,88,"开发方向",13,SUB,550),rect(12,101,192,37,"#214362",6)])
        for i,(symbol,label) in enumerate([('flow','Agent 评测'),('type','开发工具'),('box','地图与三维')]):
            y=125+i*40
            out.append(icon(symbol,25,y-14,17,BODY if i else '#55acff')+txt(54,y,label,15,FG if i==0 else BODY))
        out.append(txt(24,256,"仓库统计",13,SUB,550))
        for i,(symbol,label,num) in enumerate(stats):
            y=295+i*40
            out.append(icon(symbol,25,y-14,17,BODY)+txt(54,y,label,15,BODY)+txt(190,y,num,15,FG,480,True,'end'))
        out.append('<g transform="translate(776 212)">'+line_chart(d)+'</g>')
    else:
        for xx,(symbol,label,num) in zip((22,232,403),stats):
            out.append(icon(symbol,xx,206,19,BODY)+txt(xx+26,222,label+'  '+str(num),17,FG))
    y=252 if mobile else 212
    out.append(f'<g transform="translate({x} {y}) scale(.8062)">'+snake_map(d)+'</g>')
    return ''.join(out)

def compact_project(detail,label):
    name,symbol,copy,lang,*tags=detail
    return ''.join([rect(0,0,240,124),icon(symbol,14,16,19,FG),txt(41,32,name,17,FG,590,space=-.58),
                    txt(15,67,label,15,BODY),txt(15,103,lang,14,SUB),icon('arrow',208,89,16,SUB)])

def compact_update(name,date,tag):
    return ''.join([rect(0,0,240,82),txt(14,30,clip(name,22),16.2,FG,520,space=-.3),
                    txt(14,60,date.replace('-','.'),14,SUB,440,True),
                    txt(225,60,clip(tag,11),14,'#79baff',450,True,'end') if tag else icon('arrow',206,45,17,SUB)])

def project(detail):
    name,symbol,copy,*tags=detail
    parts=[rect(0,0,504,140),icon(symbol,23,22,25,FG,1.65),txt(60,42,name,21,FG,605,space=-.6),
           icon('arrow',460,25,20,MUTED),txt(24,80,copy,14.6,BODY,425)]
    parts.append(txt(24,115,'   /   '.join(tags),13.6,SUB,450))
    return ''.join(parts)

def linkrow(title,symbol,day,version=''):
    out=[rect(0,0,504,60),icon(symbol,23,20,19,SUB)]
    out.append(txt(56,36,clip(title,26 if not version else 15),16.1,FG,515,space=-.25))
    if version: out.append(txt(346,36,clip(version,12),13.5,"#79baff",470,True,'end'))
    out += [txt(454,36,day,13,MUTED,440,True,'end'),icon('arrow',466,23,15,SUB)]
    return ''.join(out)

def pullrow(p):
    title,num,description,href=p
    return ''.join([rect(0,0,504,96),icon('pr',23,19,20,BODY),txt(56,35,title,16.3,FG,550),
                    txt(460,35,'#'+str(num),14,SUB,470,True,'end'),icon('arrow',466,22,15,SUB),
                    txt(24,72,description,14.5,BODY),icon("tick",408,58,16,"#30d158",2),
                    txt(480,72,"已合并",13.2,BODY,460,False,"end")])

def titlebar(label,href=False):
    out=rect(0,0,504,54,CARD)+txt(18,36,label,20,FG,590,space=-.3)
    if href: out+=txt(474,35,'全部仓库',13.5,SUB,440,False,'end')+icon('arrow',480,21,17,SUB)
    return out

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

    def art(self,slug,w,h,pieces,alt,href=None,width='100%',small=None):
        template=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(alt)}"><title>{esc(alt)}</title>'
        svg=template+'<style>'+STYLE+'</style>'+pieces+'</svg>'
        ET.fromstring(svg)
        self.assets[slug]=svg
        img=f'<img src="./assets/{slug}.svg" width="{width}" alt="{esc(alt)}">'
        if small:
            sw,sh,sub=small
            self.art(slug+'-sm',sw,sh,sub,alt)
            img=f'<picture><source media="(max-width: 650px)" srcset="./assets/{slug}-sm.svg">'+img+'</picture>'
        if href:
            link=addr(href)
            img=f'<a href="{link}">{img}</a>'
        return img

    def pair(self,imgs):
        self.md.append('<p align="center">'+' '.join(imgs)+'</p>')

    def sub(self,code,label,link=None):
        block=self.art('label-'+code,504,54,titlebar(label,bool(link)),label+(' · 全部仓库' if link else ''),link,width='49%',small=(240,45,rect(0,0,240,45)+txt(14,29,label,17,FG,580)))
        return block

    def build(self,d):
        alt='Waysyou · '+' '.join(BIO)+f' 过去一年贡献 {d["total"]} 次，公开仓库 {d["count"]} 个，Stars {d["stars"]}，Forks {d["forks"]}。'
        hero=self.art('overview',1072,416,window(d),alt)
        self.art('overview-mobile',560,456,window(d,True),alt)
        self.md.append('<p align="center"><picture><source media="(max-width: 600px)" srcset="./assets/overview-mobile.svg">'+hero+'</picture></p>')
        self.md.append(' · '.join('['+label+']('+url+')' for label,url,_ in QUICK))
        repo_url=BASE+'?tab=repositories'
        self.md.append('### 精选项目')
        short=['Agent 运行轨迹对比','中文 Markdown 检查','多文档金额与日期核对','本地中英语音同传','骑手驿站与路线规划','校园建模与航拍动画']
        for i in range(0,len(PROJECTS),2):
            row=[]
            for j,detail in enumerate(PROJECTS[i:i+2]):
                n,s,c,*tags=detail
                row.append(self.art('project-'+n.lower(),504,140,project(detail),f"{n} · {c} {' / '.join(tags)}",BASE+'/'+n,'49%',(240,124,compact_project(detail,short[i+j]))))
            self.pair(row)
        labels=[('new','新建项目'),('release','版本发布')]
        headings=[self.sub(*v) for v in labels]
        self.pair(headings)
        columns=[[],[]]
        for j,items in enumerate([d['new'],d['rel']]):
            for idx,item in enumerate(items):
                if j==0:
                    name,date,link=item
                    sym,tag='repo',''
                else:
                    published,name,tag,link=item
                    date,sym=published[:10],'tag'
                art=linkrow(name,sym,date.replace('-','.'),tag)
                columns[j].append(self.art(f'{labels[j][0]}-{idx+1}',504,60,art,f'{name} {tag} · {date}',link,'49%',(240,82,compact_update(name,date,tag))))
        for index in range(max(len(c) for c in columns)):
            vals=[c[index] if len(c)>index else self.art('blank',504,60,'','',width='49%') for c in columns]
            self.pair(vals)
        self.md.append('### 开源协作')
        self.pair([self.art('pr-'+str(p[1]),504,96,pullrow(p),f'{p[0]} #{p[1]} · {p[2]} · 已合并',p[3],'49%',(240,89,rect(0,0,240,89)+txt(12,32,p[0],16.8,FG,550)+txt(14,65,'#'+str(p[1]),14,SUB,450,True)+txt(221,65,'已合并',15,BODY,440,False,'end'))) for p in PULLS])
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
