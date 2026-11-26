import pychrono as ch, pathlib,json
sys=ch.ChSystemNSC();sys.Set_G_acc(ch.ChVectorD(0,-9.80665,0))
b=ch.ChBody();b.SetMass(1);b.SetPos(ch.ChVectorD(0,2,0));sys.AddBody(b)
rows=[]
for i in range(500):
 sys.DoStepDynamics(.001)
 if (i+1)%50==0:
  p=b.GetPos();rows.append([sys.GetChTime(),p.x,p.y,p.z])
y=b.GetPos().y;expected=2-.5*9.80665*.5**2
assert abs(y-expected)<.01,(y,expected)
out=pathlib.Path(__file__).parent/'tests/chrono';out.mkdir(exist_ok=True)
(out/'report.json').write_text(json.dumps({'status':'verified','y_m':y,'analytic_m':expected,'samples':rows},indent=2))
print('CHRONO_VERIFIED',y,expected)
