# Download Overture features inside a bbox. usage: fetch.py <theme> <type> <out.parquet> xmin ymin xmax ymax [cols]
import sys,time,pyarrow.dataset as ds,pyarrow.fs as fs,pyarrow.parquet as pq,pyarrow.compute as pc
th,ty,out=sys.argv[1:4];x0,y0,x1,y1=map(float,sys.argv[4:8]);cols=sys.argv[8].split(',') if len(sys.argv)>8 else None
s3=fs.S3FileSystem(anonymous=True,region='us-west-2')
rel=sorted(f.path for f in s3.get_file_info(fs.FileSelector('overturemaps-us-west-2/release')))[-1]
d=ds.dataset(f'{rel}/theme={th}/type={ty}/',filesystem=s3,format='parquet')
f=(pc.field('bbox','xmin')<x1)&(pc.field('bbox','xmax')>x0)&(pc.field('bbox','ymin')<y1)&(pc.field('bbox','ymax')>y0)
t0=time.time();t=d.to_table(filter=f,columns=cols,use_threads=True)
pq.write_table(t,out);print(out,t.num_rows,round(time.time()-t0),'s',rel,flush=True)
