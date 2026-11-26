"""图像统计质检，不使用伪造的视觉模型评分。"""
import numpy as np
def metrics(rgb):
 a=np.asarray(rgb,dtype=float)
 if a.ndim!=3 or a.shape[-1]<3 or not np.isfinite(a).all():raise ValueError('图像无效')
 y=a[:,:,:3]@np.array([.2126,.7152,.0722])
 return dict(median=float(np.median(y)),dark=float(np.mean(y<.035)),bright=float(np.mean(y>.965)),contrast=float(np.percentile(y,90)-np.percentile(y,10)))
def acceptable(m):
 return .13<=m['median']<=.65 and m['dark']<.55 and m['bright']<.25 and m['contrast']>.035
def adjust(m,current):
 return float(np.clip(current+np.clip(np.log2(.42/max(.015,m['median'])),-1.5,1.5),-3,3))
