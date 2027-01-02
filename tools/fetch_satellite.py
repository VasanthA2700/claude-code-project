import rasterio,numpy as np
from rasterio.warp import transform
from PIL import Image
from scipy.ndimage import map_coordinates
B=(77.4625,10.4225,77.5715,10.6075)
src=rasterio.open('https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/43/P/GM/2026/3/S2A_43PGM_20260310_0_L2A/TCI.tif')
xs,ys=transform('EPSG:4326',src.crs,[B[0],B[2],B[0],B[2]],[B[1],B[1],B[3],B[3]])
c0,r0=~src.transform*(min(xs)-50,max(ys)+50);c1,r1=~src.transform*(max(xs)+50,min(ys)-50)
c0,r0,c1,r1=map(int,(c0,r0,c1,r1));a=src.read(window=((r0,r1),(c0,c1))).astype(float)
W=1300;H=int(W*(B[3]-B[1])*110574/((B[2]-B[0])*109480))
lo=np.linspace(B[0],B[2],W);la=np.linspace(B[3],B[1],H);LO,LA=np.meshgrid(lo,la)
X,Y=transform('EPSG:4326',src.crs,LO.ravel(),LA.ravel());cc,rr=~src.transform*(np.array(X),np.array(Y))
o=np.stack([map_coordinates(b,[rr-r0-.5,cc-c0-.5],order=3,mode='nearest') for b in a],-1).reshape(H,W,3)
lo_,hi=np.percentile(o,1),np.percentile(o,99.5);o=np.clip((o-lo_*.6)/(hi-lo_*.6),0,1)**.9*255
im=Image.fromarray(o.astype('uint8'));im.save('sat.png');print(im.size,a.shape,a.mean((1,2)))
