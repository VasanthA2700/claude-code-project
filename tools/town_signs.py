# Used by build_city.py for the detailed town: fix each place's sign to its building, and read roof colours from the satellite image.
sat=Image.open('sat.png');SB=(77.4625,10.4225,77.5715,10.6075);SA=np.array(sat);sx0,sz1=P(SB[0],SB[1]);sx1,sz0=P(SB[2],SB[3])
def col(x,z):
    u=(x-sx0)/(sx1-sx0)*(SA.shape[1]-1);v=(z-sz0)/(sz1-sz0)*(SA.shape[0]-1);return SA[min(SA.shape[0]-1,max(0,round(v))),min(SA.shape[1]-1,max(0,round(u)))]
polys=[o[7] for o in out];TP=STRtree(polys);roads_=STRtree([e[5] for e in E]);slots=C.defaultdict(list);signs=[];posts=[]
for n,(name,k,p,cf,nd,dr) in enumerate(PL):
    pt=Point(p);i=int(TP.query_nearest(pt)[0]);d=polys[i].distance(pt)
    if k=='village':posts.append(n);continue
    lm=[v for v in LM.values() if math.dist(v[:2],p)<max(v[2],v[3])*.7+6]
    if k=='fuel' or d>22 or lm:posts.append(n);continue
    c=list(polys[i].exterior.coords);best=None
    for a,b in zip(c,c[1:]):
        L=math.dist(a,b)
        if L<2.6:continue
        m=((a[0]+b[0])/2,(a[1]+b[1])/2);nx,nz=(b[1]-a[1])/L,-(b[0]-a[0])/L
        if polys[i].contains(Point(m[0]+nx*.3,m[1]+nz*.3)):nx,nz=-nx,-nz
        t=Point(m[0]+nx*1,m[1]+nz*1);ei=int(roads_.query_nearest(t)[0]);rd=E[ei][5].distance(t);q=E[ei][5].interpolate(E[ei][5].project(t));dot=((q.x-m[0])*nx+(q.y-m[1])*nz)/(math.dist((q.x,q.y),m)+.01)
        s=rd-9*dot-min(L,9)*.5+E[ei][2]*.8+Point(m).distance(pt)*.3
        if best is None or s<best[0]:best=[s,a,b,nx,nz,L]
    if not best:posts.append(n);continue
    slots[(i,best[1],best[2])].append((n,best))
for (i,a,b),l in slots.items():
    L=l[0][1][5];nx,nz=l[0][1][3:5];per=max(1,int(L//5.5))
    for j,(n,_) in enumerate(l[:per*4]):
        row=j//per;m=min(per,len(l)-row*per);t=(j%per+.5)/m;w=min(8.5,L/m*.94)
        signs.append([n,round((a[0]+(b[0]-a[0])*t)*10),round((a[1]+(b[1]-a[1])*t)*10),round(math.atan2(nx,-nz)*1000),round(w*10),row])
for n in posts:
    p=PL[n][2];pt=Point(p);e=min(E,key=lambda e:e[5].distance(pt));q=e[5].interpolate(e[5].project(pt));dx,dz=p[0]-q.x,p[1]-q.y;d=math.hypot(dx,dz) or 1;s=e[5].project(pt);q2=e[5].interpolate(min(e[5].length,s+1));q1=e[5].interpolate(max(0,s-1));h=math.atan2(q2.x-q1.x,-(q2.y-q1.y))
    nx,nz=math.cos(h),math.sin(h)
    if dx*nx+dz*nz<0:nx,nz=-nx,-nz
    o=wid(e)/2+(8 if PL[n][1]=='fuel' else 2.6);signs.append([n,round((q.x+nx*o)*10),round((q.y+nz*o)*10),round(math.atan2(-nx,nz)*1000),0,-1])
    if PL[n][1]=='fuel':
        f=Point(q.x+nx*o,q.y+nz*o).buffer(8);k=[i for i,g in enumerate(polys) if out[i] and g.intersects(f)]
        for i in k:out[i]=None
dead={i for i,o in enumerate(out) if o is None}
out=[o for o in out if o];print('signs on buildings',sum(1 for s in signs if s[5]>=0),'on posts',sum(1 for s in signs if s[5]<0))
kinds=sorted({q[1] for q in PL})
near_area=lambda p:min(range(len(AREA)+len(OTHER)),key=lambda i:math.dist(P(*(AREA+OTHER)[i][1:3]),p)-(900 if i==0 else 0))
EXTRA_D=dict(areas=[a[0] for a in AREA+OTHER],pa=[near_area(q[2]) for q in PL],kinds=kinds,poi=[[q[0],kinds.index(q[1]),round(q[2][0]*10),round(q[2][1]*10),ren.get(q[4],-1),round(q[3]*100)] for q in PL],signs=signs,ew=[round(w*10) for w in EW],
 poly=[[round(v*10) for p in list(o[7].exterior.coords)[:-1] for v in p] for o in out],roof=['%02x%02x%02x'%tuple(int(v) for v in col(o[0],o[1])) for o in out],sat=[round(v*10) for v in(sx0,sz0,sx1,sz1)])
sat.save('palani-sat.jpg',quality=80)
