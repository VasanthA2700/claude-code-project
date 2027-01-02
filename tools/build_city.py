import os,json,math,io,urllib.request,collections as C,heapq
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter,map_coordinates
from shapely.geometry import shape,LineString,Point,Polygon,box
from shapely.ops import unary_union,transform
from shapely.strtree import STRtree
from shapely import affinity
import sys,warnings;warnings.filterwarnings('ignore')
CT=sys.argv[1];TOWN=CT=='ptown';DIR=('big' if TOWN else CT)+'/'
import re,difflib
CFG=dict(tvm=dict(B=(76.9055,8.4640,76.9790,8.5440),pl=[
 ('East Fort',76.9476,8.4830),('Padmanabhaswamy Temple',76.9462,8.4828),('Thampanoor Central Station',76.9508,8.4879),('Secretariat, Statue',76.9485,8.4977),('Palayam',76.9509,8.5042),('Napier Museum',76.9556,8.5080),('Vellayambalam',76.9622,8.5113),('Kowdiar Junction',76.9607,8.5222),('Pattom',76.9423,8.5186),('Kesavadasapuram',76.9385,8.5297),('Medical College',76.9299,8.5222),('Ulloor',76.9288,8.5298),('Peroorkada',76.9665,8.5373),('Sasthamangalam',76.9708,8.5124),('Vazhuthacaud',76.9598,8.5025),('Jagathy',76.9651,8.4943),('Poojappura',76.9742,8.4921),('Karamana',76.9672,8.4820),('Attukal Temple',76.9548,8.4712),('Manacaud',76.9474,8.4753),('Pettah',76.9320,8.4967),('Airport',76.9188,8.4753),('Shanghumukham Beach',76.9128,8.4811)]),
 palani=dict(B=(77.4920,10.4220,77.5480,10.4720),pl=[
 ('Adivaram, foot of the hill',77.5181,10.4417),('Palani Bus Stand',77.5160,10.4492),('Palani Railway Station',77.5212,10.4575),('Thiru Avinankudi Temple',77.5163,10.4446),('Winch Station',77.5167,10.4384),('South Giri Veethi',77.5200,10.4364),('Idumban Malai',77.5262,10.4420),('Periya Nayaki Amman Temple',77.5072,10.4562),('Vaiyapuri Tank',77.5105,10.4490),('Arts College',77.5285,10.4475),('Pudhu Nagar',77.5267,10.4568),('Thattankulam',77.5300,10.4597),('TSP Camp',77.5208,10.4645),('Balasamudram Road',77.5091,10.4295)]),
 ptown=dict(B=(77.4640,10.4240,77.5700,10.6060),pl=[]))[CT]
# Palani with its villages: every street is kept inside these areas; between them, the through roads with what stands beside them.
# Korikadavu has no label in the open map; its position is from village directories and matches a village of 800 buildings there.
AREA=[('Palani',77.5170,10.4450,1900),('Kothaimangalam',77.5063,10.4735,950),('New Ayakudi',77.5532,10.4470,900),('Old Ayakudi',77.5590,10.4560,900),('Korikadavu',77.4782,10.5555,650),('Keeranur',77.5024,10.5948,850)]
OTHER=[('Narikalpatti',77.4781,10.5410),('Akkaraipatti',77.4860,10.5470),('Manoor',77.4837,10.5091),('Puliampatti',77.5328,10.4978),('Thumpalapatti',77.5250,10.5378),('Thoppampatti',77.5289,10.5762)]
LON,LAT=(77.51725,10.4446) if TOWN else ((CFG['B'][0]+CFG['B'][2])/2,(CFG['B'][1]+CFG['B'][3])/2);KX=111320*math.cos(math.radians(LAT));KY=110574
P=lambda lo,la:((lo-LON)*KX,-(la-LAT)*KY)
B=CFG['B'];x0,z1=P(B[0],B[1]);x1,z0=P(B[2],B[3]);R=box(x0,z0,x1,z1);print('extent m',x0,x1,z0,z1)
pj=lambda g:transform(lambda x,y,z=None:((np.array(x)-LON)*KX,-(np.array(y)-LAT)*KY),shape(g))
nm=lambda r:((r.get('names') or {}).get('common') or {}) and dict((r['names']['common'] if isinstance(r['names']['common'],list) else r['names']['common'].items())).get('en') or (r.get('names') or {}).get('primary')
CORE=unary_union([Point(P(a[1],a[2])).buffer(a[3]) for a in AREA]) if TOWN else None
W={'trunk':15,'primary':15,'secondary':11,'tertiary':9,'unclassified':7,'residential':6,'living_street':5.5};K=list(W)
ALIAS={'service':'living_street','unknown':'living_street','pedestrian':'living_street','track':'living_street'} if TOWN else {}
seg=json.load(open(DIR+'segment.json'));BELT=unary_union([CORE.buffer(150)]+[pj(s['geometry']).buffer(330) for s in seg if s.get('class') in('trunk','primary','secondary')]) if TOWN else None;nodes={};nl=[];E=[];rails=[]
def node(i,p):
    if i not in nodes:nodes[i]=len(nl);nl.append(p)
    return nodes[i]
for s in seg:
    if s.get('subtype')=='rail':
        g=pj(s['geometry']).intersection(R)
        for q in getattr(g,'geoms',[g]):
            if q.geom_type=='LineString' and q.length>5:rails.append(q)
        continue
    c=s.get('class');c=ALIAS.get(c,c)
    if c not in W: continue
    if c=='residential' and s.get('subclass') in('driveway','parking_aisle'):continue
    g=pj(s['geometry'])
    if not g.intersects(R):continue
    if TOWN and not g.intersects(CORE) and (s.get('class') in('service','unknown','pedestrian','track','living_street') or c=='residential' and g.length<250):continue
    if TOWN and c=='unclassified' and not BELT.contains(g.centroid):continue
    ow=0
    for a in s.get('access_restrictions') or []:
        w=a.get('when') or {}
        if a.get('access_type')=='denied' and w.get('heading') and not w.get('mode') and not w.get('during'):ow=1 if w['heading']=='backward' else -1
    cs=sorted((k['at'],k['connector_id']) for k in s['connectors'])
    L=g.length;co=list(g.coords);d=[0]
    for a,b in zip(co,co[1:]):d.append(d[-1]+math.dist(a[:2],b[:2]))
    for(a,ia),(b,ib) in zip(cs,cs[1:]):
        pa=g.interpolate(a,normalized=True);pb=g.interpolate(b,normalized=True)
        pts=[(pa.x,pa.y)]+[co[i][:2] for i in range(len(co)) if a*L+.05<d[i]<b*L-.05]+[(pb.x,pb.y)]
        ls=LineString(pts)
        if ls.length<.3 or not(R.contains(pa) or R.contains(pb)):continue
        E.append([node(ia,pts[0]),node(ib,pts[-1]),K.index(c),nm(s) or '',ow,ls.simplify(.35)])
adj=C.defaultdict(list)
for i,e in enumerate(E):adj[e[0]].append(i);adj[e[1]].append(i)
seen={};best=[]
for n in range(len(nl)):
    if n in seen:continue
    st=[n];seen[n]=1;cp=[]
    while st:
        u=st.pop();cp.append(u)
        for i in adj[u]:
            for v in E[i][:2]:
                if v not in seen:seen[v]=1;st.append(v)
    if len(cp)>len(best):best=cp
bs=set(best);E=[e for e in E if e[0] in bs]
# merge degree-2 nodes with same class/name/oneway
def merge():
    adj=C.defaultdict(list)
    for i,e in enumerate(E):
        if e:adj[e[0]].append(i);adj[e[1]].append(i)
    k=0
    for n,l in list(adj.items()):
        l=[i for i in adj[n] if E[i]]
        if len(l)!=2 or l[0]==l[1]:continue
        a,b=E[l[0]],E[l[1]]
        if a[2]!=b[2] or (a[3] and b[3] and a[3]!=b[3]) or a[0]==a[1] or b[0]==b[1]:continue
        if a[1]!=n:a=[a[1],a[0],a[2],a[3],-a[4],LineString(list(a[5].coords)[::-1])]
        if b[0]!=n:b=[b[1],b[0],b[2],b[3],-b[4],LineString(list(b[5].coords)[::-1])]
        if a[4]!=b[4] or a[0]==b[1]:continue
        E[l[0]]=[a[0],b[1],a[2],a[3] or b[3],a[4],LineString(list(a[5].coords)+list(b[5].coords)[1:])];E[l[1]]=None
        adj[b[1]]=[l[0] if i==l[1] else i for i in adj[b[1]]];k+=1
    return k
while merge():pass
E=[e for e in E if e]
PL=[]
if TOWN:exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'town_places.py')).read())
used=sorted({n for e in E for n in e[:2]});ren={n:i for i,n in enumerate(used)}
print('nodes',len(used),'edges',len(E),'km',sum(e[5].length for e in E)/1000,'oneway',sum(1 for e in E if e[4]),C.Counter(K[e[2]] for e in E))
wid=lambda e:W[K[e[2]]]*(.62 if e[4] and e[2]<3 else 1)
bl=json.load(open(DIR+'building.json'));EW=[]
if TOWN:
    # real street widths: how far apart the buildings on both sides stand
    G0=[g for g in (pj(b['geometry']) for b in bl) if R.contains(g.centroid)];TB=STRtree(G0);W0=wid
    CAP=dict(zip(K,[20,20,16,12,9,7.5,7]))
    for e in E:
        ds=[]
        for k in range(int(e[5].length/6)+1):
            p=e[5].interpolate(min(e[5].length,k*6+1));i=TB.query_nearest(p);d=G0[i[0]].distance(p);ds.append(d)
        ds.sort();d=ds[len(ds)//6];EW.append(round(max(5,min(CAP[K[e[2]]]*(.7 if e[4] and e[2]<3 else 1),2*d-1.2)),1))
    for e,w in zip(E,EW):e.append(w)
    wid=lambda e:e[6]
    print('street widths',sorted(EW)[::max(1,len(EW)//10)])
rb=[e[5].buffer(wid(e)/2+1.6,cap_style=1) for e in E];T=STRtree(rb);rb2=[e[5].buffer(wid(e)/2+(30 if CT=='tvm' else 42)) for e in E];T2=STRtree(rb2)
out=[];drop=0;LM={}
want={'Secretariat of Kerala Main Block':'sec','Napier Museum':'nap','Kerala Legislative Assembly':'leg',"Saint Joseph's Metropolitan Cathedral":'cath','Palayam Juma Masjid':'mos','Kanakakunnu Palace':'kan','Kowdiar Palace':'kow','University College of Kerala':'uni','East Fort Gate':'gate','Natural History Museum':'nhm','Queen of Peace Malankara Catholic Basilica, Palayam':'queen','Attukal Devi Temple':'att','Domestic Terminal':'air','Thiru Dandayuthapani Swami Kovil':'hill','Thiru Aavinankudi Murugan Temple':'avi','Idumbar Temple':'idu','Palani Adivaaram':'win'}
def ob(g):
    r=g.minimum_rotated_rectangle
    if r.geom_type!='Polygon':return None
    c=list(r.exterior.coords);a=math.dist(c[0],c[1]);b=math.dist(c[1],c[2]);an=math.atan2(c[1][1]-c[0][1],c[1][0]-c[0][0]);m=r.centroid;return m.x,m.y,a,b,an
for r in bl:
    if (r.get('is_underground')):continue
    g=pj(r['geometry'])
    if g.is_empty or not R.contains(g.centroid):continue
    n=nm(r);o=ob(g)
    if not o:continue
    if n in want and want[n] not in LM:LM[want[n]]=[round(v,2) for v in o];print('LM',n,LM[want[n]]);continue
    if g.area<14 or not len(T2.query(g.centroid,predicate='within')):continue
    if TOWN and not CORE.contains(g.centroid) and g.area<24:continue
    if TOWN:
        near=[rb[i] for i in T.query(g)]
        g2=g.difference(unary_union(near)) if near else g
        if g2.geom_type!='Polygon':g2=max(getattr(g2,'geoms',[g2]),key=lambda q:q.area)
        g2=g2.simplify(.5)
        if g2.geom_type!='Polygon' or g2.area<9 or g2.area<g.area*.35:drop+=1;continue
        o=ob(g2)
        if not o:drop+=1;continue
        out.append([*o,(r.get('height') or 0),g2.area,g2]);continue
    x,z,a,b,an=o
    fill=g.area/(a*b)
    if fill<.6:s=math.sqrt(fill/.75);a*=s;b*=s
    for s in(1,.88,.76,.64,.5):
        q=affinity.rotate(affinity.translate(box(-a*s/2,-b*s/2,a*s/2,b*s/2),x,z),an,origin=(x,z),use_radians=True)
        if not len(T.query(q,predicate='intersects')):break
    else:drop+=1;continue
    h=r.get('height') or (r.get('num_floors') or 0)*3.2
    out.append([x,z,a*s,b*s,an,h,g.area])
print('buildings',len(out),'dropped',drop)
lu=json.load(open(DIR+'land_use.json'));parks=[];
for r in lu:
    n=nm(r)
    if n in('Sri Padmanabhaswamy Temple',):LM['tem']=[round(v,2) for v in ob(pj(r['geometry']))];print('temple',LM['tem'])
    if n in('Chandrasekharan Nair Stadium','University Stadium','Thiruvananthapuram Central Stadium'):LM.setdefault({'C':'std','U':'ust','T':'cst'}[n[0]],[round(v,2) for v in ob(pj(r['geometry']))])
    if r.get('class') in('park','garden','zoo','recreation_ground','pitch','cemetery','grass','forest'):
        g=pj(r['geometry'])
        if g.geom_type=='Polygon' and g.intersects(R) and g.area>400:parks.append([[round(v) for v in p] for p in g.simplify(3).exterior.coords[:-1]])
wt=[]
for r in json.load(open(DIR+'water.json')):
    g=pj(r['geometry'])
    for q in getattr(g,'geoms',[g]):
        if q.geom_type=='Polygon' and q.intersects(R) and q.area>150 and q.area<4e6 and r.get('class') not in('ocean','sea','swimming_pool'):
            q=q.simplify(1);wt.append([[round(v,1) for v in p] for p in q.exterior.coords[:-1]]);(nm(r) and print('water',nm(r),r.get('class'),round(q.area),[round(v) for v in q.centroid.coords[0]]))
print('parks',len(parks),'water',len(wt),'rails',len(rails))
# elevation
z=14;n=2**z
def tp(lo,la):return((lo+180)/360*n,(1-math.asinh(math.tan(math.radians(la)))/math.pi)/2*n)
a=tp(B[0]-.004,B[3]+.004);b=tp(B[2]+.004,B[1]-.004);tx,ty=int(a[0]),int(a[1]);nx,ny=int(b[0])-tx+1,int(b[1])-ty+1;D=np.zeros((ny*256,nx*256))
for i in range(nx):
    for j in range(ny):
        im=np.array(Image.open(io.BytesIO(urllib.request.urlopen(f'https://elevation-tiles-prod.s3.amazonaws.com/terrarium/{z}/{tx+i}/{ty+j}.png').read())).convert('RGB')).astype(float);D[j*256:j*256+256,i*256:i*256+256]=im[...,0]*256+im[...,1]+im[...,2]/256-32768
D=gaussian_filter(D,7 if CT=='tvm' else 4);G=30 if TOWN else 40;gx0=math.floor(x0/G)*G-200;gz0=math.floor(z0/G)*G-200;GW=int((x1-gx0+240)/G)+1;GH=int((z1-gz0+240)/G)+1;H=[]
for j in range(GH):
    for i in range(GW):
        lo=(gx0+i*G)/KX+LON;la=-(gz0+j*G)/KY+LAT;u,v=tp(lo,la);H.append((v-ty)*256);H.append((u-tx)*256)
H=map_coordinates(D,[H[0::2],H[1::2]],order=1,mode='nearest');print('elev',H.min(),H.max(),GW,GH)
sea=[pj(r['geometry']) for r in json.load(open(DIR+'water.json')) if r.get('class') in('ocean','sea') and r['geometry']['type']!='Point']
if sea and CT=='tvm':
    # shapes are huge: test grid points in lon/lat
    from shapely import prepared
    g0=unary_union([shape(r['geometry']).intersection(box(76.85,8.4,77.05,8.6)) for r in json.load(open(DIR+'water.json')) if r.get('class') in('ocean','sea') and r['geometry']['type']!='Point']);pg=prepared.prep(g0)
    M=np.array([1.0 if pg.contains(Point((gx0+i*G)/KX+LON,-(gz0+j*G)/KY+LAT)) else 0 for j in range(GH) for i in range(GW)]);print('sea cells',M.sum());H=np.where(M>0,-3,np.maximum(H,2))
mn=2 if CT=='tvm' else H.min();H=H-(0 if CT=='tvm' else mn-4)
def snap(lo,la):
    x,z=P(lo,la);b=min(range(len(used)),key=lambda i:math.dist(nl[used[i]],(x,z))-(6 if any(True for _ in ()) else 0));print('  place',round(math.dist(nl[used[b]],(x,z))),'m');return b
places=[]
if TOWN:exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'town_signs.py')).read())
for n0,lo,la in CFG['pl']:print(n0,end='');places.append([n0,snap(lo,la)])
names=sorted({e[3] for e in E});ni={v:i for i,v in enumerate(names)}
fl=lambda ls:[round(v*10) for p in ls.coords for v in p[:2]]
paths=[]
if CT!='tvm':
    for r in seg:
        if r.get('class')=='steps' or 'Paadhai' in (nm(r) or ''):paths.append([0]+fl(pj(r['geometry']).simplify(.5)))
        if r.get('class')=='funicular':paths.append([1]+fl(pj(r['geometry']).simplify(.5)))
d=dict(v=1,paths=paths,places=places,sea=1 if CT=='tvm' else 0,names=names,W=[W[k] for k in K],nodes=[round(v*10) for n in used for v in nl[n]],edges=[[ren[e[0]],ren[e[1]],e[2],ni[e[3]],e[4],*fl(e[5])[2:-2]] for e in E],
 b=[v for o in out for v in(round(o[0]*10),round(o[1]*10),round(o[2]*10),round(o[3]*10),round((o[4]%math.pi)*1000),round(o[5]*10))],lm=LM,parks=parks,water=wt,rails=[fl(r.simplify(1)) for r in rails],h=dict(x=gx0,z=gz0,g=G,w=GW,n=GH,d=[round(v*10) for v in H]),ext=[round(v) for v in(x0,z0,x1,z1)])
if TOWN:d.update(EXTRA_D)
if TOWN:
    a=[round(v*10) for v in H];d['h']['d']=[v-(a[i-1] if i else 0) for i,v in enumerate(a)];d['h']['dl']=1  # differences are much shorter to store
    d['lim']=round(float(map_coordinates(H.reshape(GH,GW),[[(0-gz0)/G],[(0-gx0)/G]],order=1)[0])+34)
p='city-'+CT+'.json'
open(p,'w').write('{\n'+',\n'.join(json.dumps(k)+':'+json.dumps(v,separators=(',',':'),ensure_ascii=False) for k,v in d.items())+'\n}');print(os.path.getsize(p))
im=Image.new('RGB',(1300,int(1300*(z1-z0)/(x1-x0))),'#fff')
from PIL import ImageDraw
dr=ImageDraw.Draw(im);sc=1300/(x1-x0);q=lambda x,z:((x-x0)*sc,(z-z0)*sc)
for o in out:dr.point(q(o[0],o[1]),fill='#999')
for e in E:dr.line([q(*p[:2]) for p in e[5].coords],fill=['#c00','#c00','#e80','#08c','#4a4','#4a4','#4a4'][e[2]],width=4-min(3,e[2]))
for k,v in LM.items():dr.ellipse([q(v[0],v[1])[0]-5,q(v[0],v[1])[1]-5,q(v[0],v[1])[0]+5,q(v[0],v[1])[1]+5],fill='#00f');dr.text(q(v[0]+20,v[1]),k,fill='#00f')

for n0,i in places:p=q(*nl[used[i]]);dr.ellipse([p[0]-5,p[1]-5,p[0]+5,p[1]+5],fill='#a0a');dr.text((p[0]+6,p[1]-12),n0,fill='#a0a')
im.save(DIR+'map.png')
