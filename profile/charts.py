"""Contribution calendar and trend, with no client-side scripts."""
from cards import txt, panel, ACC, EMPTY, FG, SUB, BODY, heat_color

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

def snake_map(d,mobile=False,animated=True):
    weeks=d['weeks']
    taken={(x,y) for x,w in enumerate(weeks) for y,(_,n) in enumerate(w) if n}
    path=route(len(weeks),taken)
    width,height,pad,top=(368,156,20,66) if mobile else (640,224,32,86)
    pitch=min(11,(width-2*pad)/len(weeks))
    side=round(pitch*.794,2)
    length=12
    span=len(path)+length+9
    duration=round(span*.19,2)
    positions={pt:i for i,pt in enumerate(path)}
    out=[panel(0,0,width,height)]
    count=str(d["total"])
    size=26 if mobile else 32
    top_y=40 if mobile else 55
    out.append(txt(pad,top_y,count,size,FG,600,True,space=-.45))
    out.append(txt(pad+12+round(len(count)*size*.635),top_y-2,"过去一年贡献",14 if mobile else 16,BODY,500))
    period=weeks[0][0][0][:7].replace('-','.')+" – "+d["today"][:7].replace('-','.')
    if not mobile or len(count)<6:
        out.append(txt(width-pad,top_y-2,period,12.5 if mobile else 14,SUB,400,True,"end"))
    fixed=[]
    dynamic=[]
    months=set()
    for col,week in enumerate(weeks):
        for row,(date,n) in enumerate(week):
            dx,dy=round(pad+pitch*col,2),round(top+pitch*row,2)
            color=heat_color(n)
            label=f'<title>{date} · {n} 次贡献</title>'
            box=f'<rect x="{dx}" y="{dy}" width="{side}" height="{side}" rx="{round(side*.24,2)}" fill="{color}">'
            month=int(date[5:7])
            if date[-2:]=="01" and col<=len(weeks)-3 and date[:7] not in months:
                months.add(date[:7])
                if not mobile or month%2:
                    out.append(txt(dx,height-(20 if mobile else 27),str(month)+"月",12.5 if mobile else 14,SUB))
            where=positions.get((col,row))
            if where is None or not animated:
                out.append(box+label+'</rect>')
                continue
            fixed.append(box+label+'</rect>')
            keys={0:color,where:color,where+1:"#5443d2",where+2:ACC,
                  where+length-2:"#b2a9fe",where+length:EMPTY,
                  span-5:EMPTY,span-4:color,span:color}
            timings=";".join(f"{k/span:.6f}" for k in keys)
            values=";".join(keys.values())
            dynamic.append(box+label+f'<animate attributeName="fill" dur="{duration}s" repeatCount="indefinite" begin="-6s" values="{values}" keyTimes="{timings}"/></rect>')
    if animated:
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

def line_chart(d,mobile=False):
    ws=d['weeks'][-12:]
    totals=[sum(n for _,n in w) for w in ws]
    width,height,pad,top,bottom=(368,164,20,64,116) if mobile else (352,224,32,86,162)
    end=width-pad
    title_y=36 if mobile else 51
    out=[panel(0,0,width,height),txt(pad,title_y,'近 12 周趋势',16 if mobile else 18,FG,600),
         txt(end,title_y,'本周 '+str(totals[-1])+' 次',14 if mobile else 15,BODY,500,True,'end')]
    out.append(f'<defs><linearGradient id="area" x1="0" x2="0" y1="0" y2="1"><stop stop-color="{ACC}" stop-opacity=".18"/><stop offset="1" stop-color="{ACC}" stop-opacity="0"/></linearGradient></defs>')
    mid=(top+bottom)/2
    out.append(f'<path d="M{pad} {top}H{end}M{pad} {mid}H{end}M{pad} {bottom}H{end}" stroke="#b8bcc2" stroke-opacity=".6" stroke-dasharray="2 5" fill="none"/>')
    pts=[(round(pad+i*(end-pad)/max(1,len(totals)-1),2),
          round(bottom-t*(bottom-top)/max(max(totals),1),2)) for i,t in enumerate(totals)]
    if len(pts)>1:
        trace=curve(pts)
        out.append(f'<path d="{trace} V{bottom+8}H{pad}Z" fill="url(#area)"/><path d="{trace}" stroke="{ACC}" stroke-width="2.6" stroke-linecap="round" fill="none"/>')
    hx,hy=pts[-1]
    out.append(f'<circle cx="{hx}" cy="{hy}" r="8" fill="{ACC}" opacity=".13"/><circle cx="{hx}" cy="{hy}" r="4" fill="{ACC}"/>')
    labels=[(pad,ws[0][0][0],"start")]
    if len(pts)>3:
        i=(len(pts)-1)//2
        labels.append((pts[i][0],ws[i][0][0],"middle"))
    if len(pts)>1:
        labels.append((end,d["today"],"end"))
    for x,date,anchor in labels:
        out.append(txt(x,height-(20 if mobile else 27),date[5:].replace('-','.'),13 if mobile else 14,SUB,400,True,anchor))
    return ''.join(out)
