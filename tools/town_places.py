# Used by build_city.py for the detailed town: choose real named places and give each one a road node in front of it.
CATS=[('hospital','hospital|health_care|medical_service|womens_care|specialized_health'),('pharmacy','pharmacy'),('clinic','clinic|diagnos|dental|alternative_medicine|wellness'),
 ('atm','^atm$'),('bank','bank|financial'),('fuel','gas_station'),('school','school|place_of_learning|^education|preschool'),('college','college'),
 ('gov','government|courthouse|police|fire_station|public_util|civic|community'),('temple','hindu|religious'),('mosque','muslim'),('church','christian'),
 ('hotel','hotel|lodging|resort|bed_and|private_lodging'),('food','restaurant|eatery|cafe|coffee|bar|beverage_venue'),('cinema','movie|theatre'),
 ('bus','transit|train_station|bus'),('hall','event_or'),('store','store|shopping|flowers|mobile|electronics|supplier'),('service','service|dealer|gym|manufactur|b2b|office|printing')]
BAD=re.compile('tattoo|memes|makeup|மாவட்டம்|குழந்தையின்மை|DISTRICT|𝐃|bhagavn|online|booking|Varathaman|sangam|^Pa[lz]h?ani$|^Palani (City|Hills|Tourism|Periyappa)|அழகிய|வணக்கம்|Vanakkam|^Church$|^Park$|^Palani Temple$|Mahal at|wedding|bridals|realestate|freelanc|Rope Car Station$|^Winch Station|Hill Temple|^Oddanchatram|Palani TNKV|^Dharapuram Road',re.I)
FIX={'Small Masjid':'mosque','Pattathu Vinayagar Kovil':'temple','Velayutham koyil':'temple','Palani Head Post Office':'gov','Palani Devasthanam Sub Post Office':'gov','Uzhavar santhai':'store','Palani Fire Station':'gov','Combined Court Buildings, Palani':'gov','Murgan Tea Stall':'tea','Blood Bank':'hospital','Government Hospital':'hospital','Hindustan Petroleum':'fuel','Indian Oil Corporation Ltd.':'fuel','Palani Bus Stop':'bus','Palani Municipal High School':'school','Valluvar Theater':'cinema','Palani Devasthanam Tonsuring Centre':'gov','Devasthanam Accommodation':'hotel','Rope Car Girivalam Station':'bus','Palani Malai Adivaram':'temple'}
RE=[('store','jewell|thangam(a|ali)|tiles|kandhalaxmi|home decor'),('bank','finance|muthoot|broking'),('service','indane|gas agenc'),('clinic','metropolis|vaidhyam|vaidyasalai|herbals|homoeo'),('hotel','lodge|residency|nilayam$'),('atm','ATM$')]
def clean(t):
    t=re.sub(r'^(OYO|Capital O|SPOT ON)\s*\d+\s*','',t).strip();t=re.sub(r'\s*\((?:[^)]*)\)?','',t)
    if len(t)>30:t=re.split(r'\s+[-|–]\s*|\s*\|\s*',t)[0]
    t=re.sub(r'[,.]?\s*(palani|tamilnadu|palani tamilnadu)\.?$','',t,flags=re.I) if len(t)>24 else t
    return t.strip(' ,.-')
raw=[]
for r in json.load(open(DIR+'place.json')):
    n=(r.get('names') or {}).get('primary') or '';bc=str(r.get('basic_category'));x,y=r['geometry']['coordinates'];tx=' '.join(((r.get('taxonomy') or {}).get('hierarchy') or [])[-1:])
    k=FIX.get(n) or next((a for a,b in CATS if re.search(b,bc)),None) or next((a for a,b in CATS if re.search(b,tx)),None)
    if n not in FIX:k=next((a for a,b in RE if re.search(b,n,re.I)),k) if k not in('temple','food') or 'Lodge' in n else k
    raw.append([r.get('confidence') or 0,k,n,x,y])
for r in json.load(open(DIR+'infrastructure.json')):
    n=(r.get('names') or {}).get('primary') or '';c=r.get('class');m=shape(r['geometry']).centroid
    k={'bus_station':'bus','bus_stop':'bus','atm':'atm','toilets':'gov','parking':'gov','viewpoint':'gov','information':'gov','aerialway_station':'bus'}.get(c)
    if k:raw.append([.95,k,n+(' ATM' if c=='atm' and n and 'ATM' not in n else '') or {'toilets':'Public Toilet','parking':'Parking','aerialway_station':'Rope Car Station'}.get(c,''),m.x,m.y])
for f in('building.json','land_use.json'):
    for r in json.load(open(DIR+f)):
        n=(r.get('names') or {}).get('primary') or ''
        if not n:continue
        m=shape(r['geometry']).representative_point();k=next((a for a,b in [('school','School'),('college','College|Polytechnic'),('temple','Kovil|Temple'),('gov','Office|Ration|Station')] if re.search(b,n)),None)
        if k and f=='building.json' or k in('school','college'):raw.append([.96,k,n,m.x,m.y])
for a in AREA+OTHER:raw.append([1.2,'village',a[0],a[1],a[2]])
cnt=C.Counter((round(a[3],5),round(a[4],5)) for a in raw)
raw.sort(key=lambda a:-a[0])
for cf,k,n,x,y in raw:
    if k=='village':PL.append([n,k,P(x,y),1,None]);continue
    if not k or cf<.28 or BAD.search(n) or not n or len(n)>70:continue
    if cnt[(round(x,5),round(y,5))]>3:continue   # geocoder default points, not real positions
    if not(B[0]+.0002<x<B[2]-.0002 and B[1]+.0002<y<B[3]-.0002):continue
    n=clean(n);p=P(x,y);key=re.sub(r'[^a-z0-9]','',n.lower())
    if len(n)<3:continue
    dup=0
    for q in PL:
        d=math.dist(q[2],p);a=re.sub(r'[^a-z0-9]','',q[0].lower())
        if key and a and (d<260 and difflib.SequenceMatcher(None,a,key).ratio()>.84 or d<90 and min(len(a),len(key))>5 and(a in key or key in a)) or n==q[0] and d<260:dup=1;break
    if dup:continue
    PL.append([n,k,p,cf,None])
print('real places',len(PL),C.Counter(q[1] for q in PL))
# a node on the road in front of each place
for q in PL:
    pt=Point(q[2]);i=min(range(len(E)),key=lambda i:E[i][5].distance(pt)+(0 if E[i][3] else 3));e=E[i];s0=e[5].project(pt);L0=e[5].length;q.append(round(e[5].distance(pt)))
    if s0<12:q[4]=e[0];continue
    if s0>L0-12:q[4]=e[1];continue
    c=list(e[5].coords);m=e[5].interpolate(s0);d=[0]
    for a,b in zip(c,c[1:]):d.append(d[-1]+math.dist(a,b))
    nl.append((m.x,m.y));k=len(nl)-1
    A=[p for p,t in zip(c,d) if t<s0-.05]+[(m.x,m.y)];Z=[(m.x,m.y)]+[p for p,t in zip(c,d) if t>s0+.05]
    E[i]=[e[0],k,*e[2:5],LineString(A)];E.append([k,e[1],*e[2:5],LineString(Z)]);q[4]=k
