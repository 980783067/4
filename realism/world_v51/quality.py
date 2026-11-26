"""同视角同尺寸参考图的基础像素质检；不以图像相似度证明物理正确。"""
import argparse,json
from PIL import Image
import numpy as np
def compare(reference,render):
 with Image.open(reference) as a,Image.open(render) as b:
  if a.size!=b.size:raise ValueError('参考与渲染尺寸不同，需先配准')
  x=np.asarray(a.convert('RGB'),dtype=float)/255;y=np.asarray(b.convert('RGB'),dtype=float)/255
 mse=float(np.mean((x-y)**2))
 return dict(mae=float(np.mean(abs(x-y))),rmse=mse**.5,psnr_db=None if mse==0 else float(-10*np.log10(mse)),identical=mse==0,render_dark_fraction=float(np.mean(y.mean(axis=2)<.02)),render_bright_fraction=float(np.mean(y.mean(axis=2)>.98)),scope='aligned images only; not perceptual or physics validation; no automatic photorealism claim')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('reference');p.add_argument('render');a=p.parse_args();print(json.dumps(compare(a.reference,a.render),ensure_ascii=False,indent=2))
