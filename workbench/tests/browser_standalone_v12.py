"""Actual Chromium compiled test reruns with UI/AI dependencies prohibited."""
import importlib.abc,sys,runpy
from pathlib import Path
class Deny(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,*args):
        if fullname.split('.')[0] in {'fastapi','uvicorn','app','ollama','graphify','graphifyy','mcp','openai','anthropic'}:raise ImportError('Standalone dependency prohibited: '+fullname)
sys.meta_path.insert(0,Deny())
runpy.run_path(str(Path(__file__).with_name('browser_v08.py')),run_name='__main__')
print('PASS: independent of UI framework and model SDK imports')
