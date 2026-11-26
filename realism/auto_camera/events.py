"""从真实求解时间序列生成镜头与变速计划。"""
import math
def plan(data):
 rows=data['trajectory'];n=len(rows);duration=float(data['duration_s'])
 if n<12 or duration<=0:raise ValueError('轨迹不足')
 checks=data['checks'];k=data['profile']
 if k=='outdoor-bounce':
  t=checks['impact_time_s'];event='collision'
  # 用实际位移转向核验触地事件；不能把任意速度变化说成破裂。
  i=min(range(1,n-1),key=lambda j:abs(rows[j]['t_s']-t))
  z=[r['position_m'][2] for r in rows]
  near=min(range(max(1,i-2),min(n-1,i+3)),key=lambda j:z[j])
  if not (z[near]<=z[near-1] and z[near]<=z[near+1]):raise ValueError('碰撞事件与轨迹不符')
  a=max(2,round(n*(t-.12*duration)/duration));b=min(n-2,round(n*(t+.16*duration)/duration))
  shots=[(1,a-1,'wide',1.),(a,b,'close',4.),(b+1,n,'medium',1.)]
 elif k=='outdoor-slide':
  t=checks['stop_time_s'];event='stop';a=max(2,round(n*.4));b=min(n-2,round(n*.8))
  shots=[(1,a-1,'wide',1.),(a,b,'medium',1.),(b+1,n,'close',2.)]
 else:raise ValueError('未支持事件类型')
 return dict(event=event,event_time_s=t,physical_duration_s=duration,source_frames=n,shots=[dict(start=a,end=b,shot=s,weight=w) for a,b,s,w in shots])
def source_map(plan,n):
 if n<len(plan['shots']):raise ValueError('输出帧数不足以覆盖所有分镜')
 weights=[(s['end']-s['start']+1)*s['weight'] for s in plan['shots']];total=sum(weights)
 counts=[1]*len(weights)
 for i in range(n-len(weights)):
  j=max(range(len(weights)),key=lambda k:(i+1)*weights[k]/total-(counts[k]-1));counts[j]+=1
 out=[]
 for s,count in zip(plan['shots'],counts):
  out.extend([round((s['start']+s['end'])/2)] if count==1 else [round(s['start']+(s['end']-s['start'])*i/(count-1)) for i in range(count)])
 assert len(out)==n and out==sorted(out)
 return out
