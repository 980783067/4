"""安装必需 CC0 HDRI，固定来源和哈希；不覆盖用户素材。"""
import argparse, hashlib, pathlib, subprocess, tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
P=ROOT/'realism/assets/hdri/studio_small_03_1k.hdr'
URL='https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/studio_small_03_1k.hdr'
MD5='74e6ef69ea9024c2cc25b3a7de8ec2f7'
def valid(p):
    return p.is_file() and hashlib.md5(p.read_bytes()).hexdigest()==MD5
def main():
    a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');args=a.parse_args()
    if valid(P):return
    if P.exists() or args.check:raise SystemExit('HDRI 缺失或与官方资产校验不一致；不覆盖现有文件。')
    P.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=P.parent) as d:
        p=pathlib.Path(d)/P.name
        subprocess.run(['curl','-fSL','--retry','2','--max-time','90',URL,'-o',str(p)],check=True)
        if not valid(p):raise RuntimeError('HDRI 校验失败')
        p.rename(P)
if __name__=='__main__':main()
