from pathlib import Path
import os, sys, shutil, subprocess, json, re, hashlib, math
import numpy as np
R=Path(__file__).resolve().parent
ROOT=R.parents[1]
NAMES=('cantera','ngspice','meep','lammps','fenicsx','elmer','paraview')
def run(cmd, cwd, prefix=None):
    env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1',PYTHONUNBUFFERED='1')
    if prefix: env.update(CONDA_PREFIX=str(prefix),PATH=str(prefix/'bin')+':'+env['PATH'])
    if prefix and prefix.name=='elmer': env.update(ELMER_HOME=str(prefix),PATH=str(R/'envs/elmer-build/bin')+':'+env['PATH'])
    with (cwd/'solver.log').open('a') as f:
        print('COMMAND',list(map(str,cmd)),file=f,flush=True)
        subprocess.run(['/usr/bin/nice','-n','10',*map(str,cmd)],cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=90)
def prepare(engine, work):
    if engine not in NAMES: raise ValueError('未知科学引擎')
    d=Path(work)/engine;d.mkdir(parents=True,exist_ok=False)
    t=R/'tests'/engine;p=R/'envs'/engine
    def cp(name): shutil.copy2(t/name,d/name)
    def py(name): run([p/'bin/python',name],d,p)
    if engine=='ngspice':
        cp('rc.cir');run([p/'bin/ngspice','-b','rc.cir'],d,p)
        a=np.loadtxt(d/'rc.dat',skiprows=1);x,y=a[:,0],a[:,1]
        err=float(np.max(np.abs(y-5*(1-np.exp(-x/.001)))))
        assert err<.0001 and y[-1]>4.9
        data=dict(kind='curve',x=x.tolist(),y=y.tolist(),xunit='ms',yunit='V',xscale=1000,model='RC: R=1 kOhm, C=1 uF, V=5 V',checks={'max_abs_error_V':err})
    elif engine=='cantera':
        # 复制原验收脚本至隔离目录，避免写入旧结果。
        src=(R/'cantera_test.py').read_text().replace("out=root/'tests/cantera'","out=root")
        (d/'solve.py').write_text(src);run([R/'venv/bin/python','solve.py'],d)
        j=json.loads((d/'data.json').read_text());rows=j['frames']
        data=dict(kind='curve',x=[v['t_s'] for v in rows],y=[v['temperature_K'] for v in rows],xunit='ms',xscale=1000,yunit='K',model='Homogeneous adiabatic constant-pressure reactor',checks=j['checks'])
    elif engine=='meep':
        cp('verify_headless.py')
        # 同一 FDTD 模型，保存真实连续时间采样，而不是单张场图。
        (d/'verify.py').write_text("""import meep as mp,numpy as np
s=mp.Simulation(cell_size=mp.Vector3(6,4),resolution=10,boundary_layers=[mp.PML(.75)],sources=[mp.Source(mp.GaussianSource(1,fwidth=.5),component=mp.Ez,center=mp.Vector3(-1,0))])
a=[]
for i in range(24):
 s.run(until=.5)
 a.append(s.get_array(center=mp.Vector3(),size=mp.Vector3(4,2),component=mp.Ez))
a=np.array(a);assert np.isfinite(a).all() and np.max(abs(a))>1e-10
np.save('field.npy',a)
print('VERIFIED',mp.__version__,a.shape)
""");py('verify_headless.py')
        a=np.load(d/'field.npy');assert a.ndim==3 and np.isfinite(a).all()
        data=dict(kind='field',file='field.npy',model='2D Maxwell FDTD, Ez, normalized units',checks={'samples':len(a),'max_abs_Ez':float(abs(a).max())})
    elif engine=='lammps':
        cp('in.verify');run([p/'bin/lmp','-in','in.verify'],d,p)
        lines=(d/'trajectory.lammpstrj').read_text().splitlines();frames=[]
        for i,line in enumerate(lines):
            if line.startswith('ITEM: ATOMS'):
                n=int(lines[i-5]);a=np.array([list(map(float,s.split())) for s in lines[i+1:i+1+n]])
                frames.append(a[a[:,0].argsort(),2:5])
        a=np.array(frames);assert len(a)>1 and np.isfinite(a).all() and not np.allclose(a[0],a[-1])
        np.save(d/'particles.npy',a)
        log=(d/'log.lammps').read_text();rows=[]
        for line in log.splitlines():
            cols=line.split()
            if len(cols)==6:
                try: rows.append([float(v) for v in cols])
                except ValueError: pass
        assert len(rows)>=2
        e=np.array(rows)[:,-1];drift=float(np.max(abs(e-e[0]))/abs(e[0]));assert drift<.01
        data=dict(kind='particles',file='particles.npy',model='108 Lennard-Jones particles; reduced units',checks={'samples':len(a),'relative_energy_drift':drift})
    elif engine=='fenicsx':
        src=(t/'verify.py').read_text().replace("np.save('solution.npy',uh.x.array)","np.save('solution.npy',uh.x.array); np.save('coords.npy',V.tabulate_dof_coordinates())")
        (d/'verify.py').write_text(src);py('verify.py')
        a=np.load(d/'solution.npy');xy=np.load(d/'coords.npy');err=float(abs(a-(1+xy[:,0]+2*xy[:,1])).max());assert err<1e-8
        np.save(d/'points.npy',np.column_stack((xy,a)))
        data=dict(kind='points',file='points.npy',model='Steady 2D Laplace FEM; manufactured solution',checks={'max_abs_error':err})
    elif engine=='elmer':
        fixture=R/'elmer-build/fem/tests/heateq_bdf2'
        shutil.copytree(fixture/'angle',d/'angle');shutil.copy2(fixture/'TempDist.sif',d/'TempDist.sif')
        (d/'ELMERSOLVER_STARTINFO').write_text('TempDist.sif\n1\n')
        run([p/'bin/ElmerSolver'],d,p)
        log=(d/'solver.log').read_text();assert 'PASSED all 1 tests' in log
        chunks=re.split(r'MAIN: Time:\s*\d+/\d+:\s*([\d.Ee+-]+)',log)
        xy=[]
        for i in range(1,len(chunks),2):
            vals=re.findall(r'Result Norm\s*:\s*([\d.Ee+-]+)',chunks[i+1])
            if vals: xy.append((float(chunks[i]),float(vals[-1])))
        assert len(xy)==8 and abs(xy[-1][1]-.05214225320136149)<1e-8
        a=np.array(xy);data=dict(kind='curve',x=a[:,0].tolist(),y=a[:,1].tolist(),xunit='s',xscale=1,yunit='solver norm',model='Transient heat equation; BDF2; temperature norm',checks={'reference_abs_error':abs(xy[-1][1]-.05214225320136149)})
    else:
        # ParaView 消费 FEniCSx 的真实有限元结果，而不是内置几何体。
        source=d.parent/'fenicsx'/'points.npy'
        if not source.exists(): prepare('fenicsx',d.parent)
        a=np.load(source);np.savetxt(d/'input.csv',a,delimiter=',',header='x,y,z,value',comments='')
        (d/'verify.py').write_text("""import os
os.environ['QT_QPA_PLATFORM']='offscreen'
from paraview.simple import CSVReader,TableToPoints,SaveData
from paraview import servermanager
from vtkmodules.util.numpy_support import vtk_to_numpy
import numpy as np
r=CSVReader(FileName=['input.csv']);r.UpdatePipeline()
p=TableToPoints(Input=r);p.XColumn='x';p.YColumn='y';p.ZColumn='z';p.UpdatePipeline()
v=servermanager.Fetch(p);a=vtk_to_numpy(v.GetPoints().GetData());b=vtk_to_numpy(v.GetPointData().GetArray('value'))
np.save('points.npy',np.column_stack((a,b)));SaveData('field.vtp',proxy=p)
print('VERIFIED',len(a))
""");py('verify.py')
        b=np.load(d/'points.npy');assert len(b)==len(a) and np.allclose(a,b,atol=1e-6)
        data=dict(kind='points',file='points.npy',model='ParaView postprocessing of FEniCSx FEM data',checks={'points':len(b),'matches_input':True})
    data.update(engine=engine,source='fresh solver execution; benchmark fixture',artifacts={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in d.iterdir() if f.is_file()})
    (d/'manifest.json').write_text(json.dumps(data,indent=2));print('SCIENCE VERIFIED',engine,data['checks'],flush=True)
    return d/'manifest.json'

def render(manifest, out, w, h, frames):
    from PIL import Image,ImageDraw,ImageFont
    import matplotlib
    from matplotlib import colormaps
    d=Path(manifest).parent;j=json.loads(Path(manifest).read_text());k=j['kind']
    # 每个帧根据真实数据的时间采样更新；时间插值只做显示。
    if k!='curve': a=np.load(d/j['file'])
    else: x=np.array(j['x'])*j['xscale'];y=np.array(j['y'])
    font='/System/Library/Fonts/Supplemental/Arial.ttf'
    def ft(n): return ImageFont.truetype(font,max(12,int(n*w/540)))
    def text(dr,xy,s,n=18,fill='#d8e8f4'): dr.text(tuple(int(v*w/540) for v in xy),s,font=ft(n),fill=fill)
    def line(dr,xy,fill='#4c657a',width=2): dr.line([tuple(int(v*w/540) for v in q) for q in xy],fill=fill,width=max(1,int(width*w/540)))
    def rect(dr,xy,fill): dr.rectangle(tuple(int(v*w/540) for v in xy),fill=fill)
    cmd=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','30','-i','-','-an','-c:v','libx264','-preset','ultrafast','-threads','2','-pix_fmt','yuv420p',str(out)]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE);hashes=set()
    try:
        for i in range(frames):
            u=i/max(1,frames-1);im=Image.new('RGB',(w,h),'#0b1824');dr=ImageDraw.Draw(im)
            text(dr,(30,65),'SCIENTIFIC SIMULATION',25,'#88d8ff');text(dr,(30,108),j['engine'].upper(),42,'white')
            if j['engine']=='ngspice':
                text(dr,(30,170),'RC charging | 5 V step input',23)
                # 电路结构示意，电容充电高度和电压表由求解值驱动。
                v=float(np.interp(x[0]+u*(x[-1]-x[0]),x,y))
                line(dr,[(100,270),(185,270)],'#9bc8dc',4)
                line(dr,[(185,270),(197,250),(213,290),(229,250),(245,290),(261,250),(277,270),(390,270)],'#f9b65b',4)
                line(dr,[(390,270),(390,345)],'#9bc8dc',4);line(dr,[(355,345),(425,345)],'#edf4f9',5);line(dr,[(355,365),(425,365)],'#edf4f9',5)
                line(dr,[(390,365),(390,430),(100,430),(100,378)],'#9bc8dc',4);line(dr,[(100,327),(100,270)],'#9bc8dc',4)
                line(dr,[(75,327),(125,327)],'#9bc8dc',5);line(dr,[(85,378),(115,378)],'#9bc8dc',5)
                text(dr,(194,215),'1 kOhm',19);text(dr,(425,335),'1 uF',16);text(dr,(35,345),'5 V',18)
                rect(dr,(320,280,336,335),'#244254');rect(dr,(320,335-55*v/5,336,335),'#57e4d1')
                text(dr,(35,458),f'Capacitor: {v:.3f} V',30,'#57e4d1')
            else: text(dr,(30,175),j['model'][:45],16)
            if k=='curve':
                left,top,right,bottom=65,520,485,705
                if j['engine']!='ngspice': top=290
                lo=min(0,float(y.min())) if j['engine']=='ngspice' else float(y.min());hi=5.0 if j['engine']=='ngspice' else max(float(y.max()),lo+1e-9)
                for q in range(6):
                    yy=bottom-(bottom-top)*q/5;line(dr,[(left,yy),(right,yy)],'#263c4d',1);text(dr,(9,yy-9),f'{lo+(hi-lo)*q/5:.2g}',14)
                xx=x[0]+u*(x[-1]-x[0]);v=float(np.interp(xx,x,y))
                coords=[(left+(right-left)*(t-x[0])/(x[-1]-x[0]),bottom-(bottom-top)*(z-lo)/(hi-lo)) for t,z in zip(x,y) if t<=xx]
                coords.append((left+(right-left)*u,bottom-(bottom-top)*(v-lo)/(hi-lo)))
                if len(coords)>1: line(dr,coords,'#57e4d1',3)
                line(dr,[(left,top),(left,bottom),(right,bottom)],'#8aa0b1')
                text(dr,(65,bottom+14),f'{xx:.3f} {j["xunit"]}   |   {v:.4g} {j["yunit"]}',19)
            elif k=='field':
                frame=a[min(int(u*(len(a)-1)),len(a)-1)]
                rgb=(colormaps['RdBu_r']((frame.T/max(abs(a).max(),1e-20)+1)/2)[:,:,:3]*255).astype('uint8')
                im.paste(Image.fromarray(rgb).resize((int(w*.86),int(w*.65)),Image.Resampling.BILINEAR),(int(w*.07),int(w*.55)))
                text(dr,(40,695),f'FDTD sample {int(u*(len(a)-1))+1}/{len(a)}',20)
            elif k=='particles':
                z=a[min(int(u*(len(a)-1)),len(a)-1)];m=max(float(a.max()),1)
                for q in z[z[:,2].argsort()]:
                    px,py=70+400*q[0]/m,310+400*q[1]/m;rad=3+5*q[2]/m
                    dr.ellipse(tuple(int(v*w/540) for v in (px-rad,py-rad,px+rad,py+rad)),fill='#57e4d1')
            else:
                # 静态场明确标注；不是时间演化。
                vals=a[:,-1];lo,hi=vals.min(),vals.max()
                for q in a:
                    px,py=65+410*q[0],720-410*q[1];c=tuple(int(c*255) for c in colormaps['viridis']((q[-1]-lo)/max(hi-lo,1e-20))[:3])
                    rect(dr,(px-6,py-6,px+6,py+6),c)
                text(dr,(40,760),'Steady field (not time evolution)',20)
            text(dr,(30,870),'Numerical data visualization | not footage',15,'#8aa0b1')
            b=im.tobytes()
            if i in (0,frames//2,frames-1): hashes.add(hashlib.sha256(b).hexdigest())
            p.stdin.write(b)
        p.stdin.close();assert p.wait()==0
    except BaseException:
        p.kill();p.wait();raise
    if k!='points' and frames>2: assert len(hashes)>1
    return dict(engine=j['engine'],manifest=str(manifest),frames=frames,source_fps=30,distinct_sample_frames=len(hashes),mode='numerical data visualization')
if __name__=='__main__':
    import argparse
    q=argparse.ArgumentParser();q.add_argument('engine',choices=(*NAMES,'all'));q.add_argument('work');args=q.parse_args()
    for n in NAMES if args.engine=='all' else [args.engine]: prepare(n,args.work)

