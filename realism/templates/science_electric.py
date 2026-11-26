import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'science'))
from visual import build as visual_build
def build(scene,frames):visual_build('electric',scene,frames)
