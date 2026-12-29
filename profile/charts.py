"""Two independent, script-free SVG charts. Data comes from the contribution calendar."""
from cards import txt,icon,rect,CARD,ACC,FG,SUB,BODY,MUTED,BG,heat_color

def route(ncols, occupied):
    # Visit columns from left to right. Vertical runs never double back over the body.
    trail=[]
    y=0 if any(c==0 for c,r in occupied) else 4
    bends={4:1, 10:5, 18:2, 24:4, 31:1, 36:5, 40:3, 46:1,49:4}
    for x in range(ncols):
        trail.append((x,y))
        col=[r for c,r in occupied if c==x]
        if col:
            dest=min(col) if min(col)<y else max(col)
        else:
            dest=bends.get(x,y)
        following=[r for c,r in occupied if c==x+1]
        if following:
            if not col or min(col)>=y:
                dest=max(dest,max(following)) if col else min(following,key=lambda a:abs(a-y))
                if min(following)<dest<max(following): dest=max(following)
            else:
                dest=min(dest,min(following))
        if dest!=y:
            step=1 if dest>y else -1
            trail.extend((x,k) for k in range(y+step,dest+step,step))
        y=dest
    assert occupied.issubset(set(trail))
    return trail

def snake_map(d):
    weeks=d['weeks']
    taken={(x,y) for x,w in enumerate(weeks) for y,(_,n) in enumerate(w) if n}
    path=route(len(weeks),taken)
    pad=25
    pitch=(645-2*pad)/len(weeks)
    side=round(pitch-2,2)
    def x0(x):return round(pad+pitch*x,2)
    def y0(y):return round(84+pitch*y,2)
    length=15
    span=len(path)+length+9
    duration=round(span*.2,2)
    begin=-7.0
    positions={pt:i for i,pt in enumerate(path)}
    out=[rect(0,0,645,222,"#3a3a3c",12)]
    out.append(txt(24,54,d["total"],35,FG,540,True,space=-1.5))
    out.append(txt(34+len(str(d["total"]))*20,52,"过去一年贡献",15,BODY))
    out.append(txt(620,52,weeks[0][0][0][:7].replace('-','.')+" – "+d["today"][:7].replace('-','.'),13.3,SUB,440,True,"end"))
    fixed=[]
    dynamic=[]
    months=set()
    for col,week in enumerate(weeks):
        for row,(date,n) in enumerate(week):
            dx,dy=x0(col),y0(row)
            color=heat_color(n) if n else "#505053"
            label=f'<title>{date} · {n} 次贡献</title>'
            box=f'<rect x="{dx}" y="{dy}" width="{side}" height="{side}" rx="1.9" fill="{color}">'
            if date[-2:]=="01" and col<=len(weeks)-3 and date[:7] not in months:
                months.add(date[:7])
                out.append(txt(dx,193,str(int(date[5:7]))+"月",12.5,SUB))
            where=positions.get((col,row))
            if where is None:
                out.append(box+label+'</rect>')
                continue
            fixed.append(box+label+'</rect>')
            keys={0:color}
            if where>0: keys[where]=color
            keys[where+1]="#c2e3ff"
            keys[where+2]=ACC
            keys[where+length]="#505053"
            keys[span-5]="#505053"
            keys[span-4]=color
            keys[span]=color
            timings=";".join(f"{k/span:.6f}" for k in keys)
            values=";".join(keys.values())
            ease=";".join(["0 0 0.58 1"]*(len(keys)-1))
            dynamic.append(box+label+f'<animate attributeName="fill" dur="{duration}s" repeatCount="indefinite" calcMode="spline" keySplines="{ease}" begin="{begin}s" values="{values}" keyTimes="{timings}"/></rect>')
    out.append('<g class="still">'+''.join(fixed)+'</g>')
    out.append('<g class="motion">'+''.join(dynamic)+'</g>')
    return ''.join(out)

def curve(points):
    # Monotone cubic interpolation keeps local peaks at their actual weekly values.
    sec=[b[1]-a[1] for a,b in zip(points,points[1:])]
    slopes=[sec[0]]+[0 if a*b<=0 else 2*a*b/(a+b) for a,b in zip(sec,sec[1:])]+[sec[-1]]
    path=f"M{points[0][0]},{points[0][1]}"
    for j,((x,y),(nx,ny)) in enumerate(zip(points,points[1:])):
        w=(nx-x)/3
        path+=f"C{x+w:.2f} {y+slopes[j]/3:.2f} {nx-w:.2f} {ny-slopes[j+1]/3:.2f} {nx} {ny}"
    return path

def line_chart(d):
    ws=d['weeks'][-12:]
    totals=[sum(n for _,n in w) for w in ws]
    pts=[(round(20+i*231/(len(totals)-1),2),round(132-t*68/max(max(totals),1),2)) for i,t in enumerate(totals)]
    trace=curve(pts)
    out=[rect(0,0,272,179,"#3a3a3c",10),
         txt(17,32,'近 12 周趋势',14,FG,550),
         txt(255,32,'本周 '+str(totals[-1])+' 次',13,BODY,440,False,'end')]
    out.append('<defs><linearGradient id="area" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#0a84ff" stop-opacity=".26"/><stop offset="1" stop-color="#0a84ff" stop-opacity="0"/></linearGradient></defs>')
    out.append('<path d="M20 64H251M20 98H251M20 132H251" stroke="#fff" stroke-opacity=".1" stroke-dasharray="2 4" fill="none"/>')
    out.append(f'<path d="{trace} V143H20Z" fill="url(#area)"/><path d="{trace}" stroke="#359aff" stroke-width="1.8" stroke-linecap="round" fill="none"/>')
    out.append(f'<circle cx="251" cy="{pts[-1][1]}" r="3" fill="#57adff"/>')
    for x,date,anchor in [(17,ws[0][0][0],"start"),(137,ws[5][0][0],"middle"),(255,d["today"],"end")]:
        out.append(txt(x,160,date[5:].replace('-','.'),12,BODY,430,True,anchor))
    return ''.join(out)
