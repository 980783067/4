"""无界面仿真：避免 macOS 全系统字体枚举，不改第三方软件文件。"""
import os, pathlib, subprocess, runpy, faulthandler
os.environ['MPLBACKEND']='Agg'
os.environ['MPLCONFIGDIR']=str(pathlib.Path(__file__).resolve().parent/'mpl-cache')
faulthandler.dump_traceback_later(20, repeat=True)
original=subprocess.check_output
def skip_font_scan(args,*a,**kw):
    if isinstance(args,(list,tuple)) and args and (str(args[0])=='fc-list' or list(args)==['system_profiler','-xml','SPFontsDataType']):
        raise FileNotFoundError('headless test intentionally skips global font enumeration')
    return original(args,*a,**kw)
subprocess.check_output=skip_font_scan
try:
    from matplotlib import font_manager
finally:
    subprocess.check_output=original
print('FONT_CACHE_READY',flush=True)
runpy.run_path('verify.py',run_name='__main__')
