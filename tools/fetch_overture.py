import sys,json,time,urllib.request,re,concurrent.futures as cf
import pyarrow.parquet as pq, pyarrow.fs as fs, pyarrow.compute as pc
from shapely import wkb
fs.initialize_s3(fs.S3LogLevel.Off) if hasattr(fs,'initialize_s3') else 0
import os
S=fs.S3FileSystem(anonymous=True,region='us-west-2',proxy_options=os.environ.get('HTTPS_PROXY'),connect_timeout=20,request_timeout=60) if True else 0
import ast
W,So,E,N=ast.literal_eval(sys.argv[2]);DIR=sys.argv[3]+'/'
theme,t=sys.argv[1].split('/')
pre=f'release/2026-12-16.0/theme={theme}/type={t}/'
u=f'https://overturemaps-us-west-2.s3.amazonaws.com/?list-type=2&max-keys=1000&prefix={pre}'
keys=re.findall('<Key>([^<]*parquet)',urllib.request.urlopen(u).read().decode())
t0=time.time()
def one(k):
    for a in range(3):
        try:
            f=pq.ParquetFile(S.open_input_file('overturemaps-us-west-2/'+k)); m=f.metadata; out=[]
            ix={m.row_group(0).column(i).path_in_schema:i for i in range(m.num_columns)}
            for g in range(m.num_row_groups):
                r=m.row_group(g); s=lambda c:r.column(ix['bbox.'+c]).statistics
                if s('xmin').min<=E and s('xmax').max>=W and s('ymin').min<=N and s('ymax').max>=So: out.append(g)
            if not out: return []
            drop={'sources','bbox','id','version'}
            cols=[c for c in f.schema_arrow.names if c not in drop]+['bbox']
            tb=f.read_row_groups(out,columns=cols); b=tb['bbox'].combine_chunks()
            q=lambda c:b.field(c)
            mask=pc.and_(pc.and_(pc.less_equal(q('xmin'),E),pc.greater_equal(q('xmax'),W)),pc.and_(pc.less_equal(q('ymin'),N),pc.greater_equal(q('ymax'),So)))
            return tb.filter(mask).to_pylist()
        except Exception as e: err=e
    print('FAIL',k[-30:],str(err)[:200],flush=True); return []
rows=[]
with cf.ThreadPoolExecutor(16) as ex:
    for r in ex.map(one,keys): rows+=r
for r in rows: r['geometry']=wkb.loads(r['geometry']).__geo_interface__; r.pop('bbox',None)
json.dump(rows,open(DIR+t+'.json','w'),default=str,ensure_ascii=False)
print(t,len(keys),'files',len(rows),'rows',round(time.time()-t0),'s')
