"""视觉反馈只允许调整摄影参数，不能运行模型输出的代码或改变物理。"""
def revise(action,state):
 s=dict(state)
 if action=='wider':s['target_area']=max(.035,s['target_area']*.65)
 elif action=='closer':s['target_area']=min(.46,s['target_area']*1.4)
 elif action=='alternate_angle':s['angle_offset']+=35
 elif action=='brighter':s['ev']=min(3,s['ev']+.4)
 elif action=='darker':s['ev']=max(-3,s['ev']-.4)
 elif action=='more_samples':s['samples']=min(16,s['samples']*2)
 elif action=='accept':s['angle_offset']+=35 # 低分但模型返回accept，仍必须重拍
 else:raise ValueError('非法视觉动作')
 return s
