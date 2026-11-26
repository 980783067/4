"""Concat MCP 本地客户端：直接调用真实剪辑引擎。"""
import json, subprocess, pathlib, select, time, os
ROOT=pathlib.Path(__file__).resolve().parent
BIN=pathlib.Path(os.environ.get("CONCAT_BIN",str(pathlib.Path.home()/"Applications/Concat.app/Contents/MacOS/concat")))
class Client:
    def __enter__(self):
        self.log=open(ROOT/"mcp-stderr.log","ab")
        self.p=subprocess.Popen([str(BIN),"--mcp","headless"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.log,bufsize=0)
        self.n=0
        self.buf=b""
        self.req("initialize",{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"ConcatStudio","version":"1.0"}})
        self.send({"jsonrpc":"2.0","method":"notifications/initialized"})
        return self
    def send(self,obj):
        self.p.stdin.write((json.dumps(obj,ensure_ascii=False)+"\n").encode())
    def req(self,method,params=None,timeout=60):
        self.n+=1
        i=self.n
        self.send({"jsonrpc":"2.0","id":i,"method":method,"params":params or {}})
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            if b"\n" not in self.buf:
                if not select.select([self.p.stdout],[],[],max(0,end-time.monotonic()))[0]: break
                b=os.read(self.p.stdout.fileno(),65536)
                if not b: raise RuntimeError("Concat MCP 已退出")
                self.buf+=b
                continue
            line,self.buf=self.buf.split(b"\n",1)
            obj=json.loads(line)
            if obj.get("id")!=i: continue
            if "error" in obj: raise RuntimeError(obj["error"])
            return obj["result"]
        raise TimeoutError(method)
    def call(self,name,args=None,timeout=60):
        r=self.req("tools/call",{"name":name,"arguments":args or {}},timeout)
        if r.get("isError"): raise RuntimeError(r)
        if "structuredContent" in r: return r["structuredContent"]
        c=r.get("content",[])
        if len(c)==1 and c[0].get("type")=="text":
            try: return json.loads(c[0]["text"])
            except ValueError: return c[0]["text"]
        return r
    def __exit__(self,*args):
        self.p.terminate()
        try:self.p.wait(timeout=5)
        except subprocess.TimeoutExpired:self.p.kill()
        self.log.close()
if __name__=="__main__":
    with Client() as c:
        print(json.dumps(c.call("concat_version"),ensure_ascii=False))
        t=c.req("tools/list")
        (ROOT/"tools.json").write_text(json.dumps(t,ensure_ascii=False,indent=2))
        for x in t["tools"]:
            if x["name"] in ("project_create","project_set_video","media_import","clip_add","captions_add","project_save","export_start","export_wait","track_add","clips_add_sequence"):
                print(x["name"],json.dumps(x["inputSchema"],ensure_ascii=False))
