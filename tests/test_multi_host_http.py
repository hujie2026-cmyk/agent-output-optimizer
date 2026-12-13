"""Two AI hosts sharing a document must retain their own skin and handoff source."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlparse, urlencode
from urllib.request import Request, build_opener, ProxyHandler

ROOT = Path(__file__).resolve().parents[1] / 'agent-output-optimizer/scripts/.workbench'
HTTP = build_opener(ProxyHandler({}))
URL = 'http://127.0.0.1:18814'


def call(path, data=None, token=None):
    headers = {'Content-Type': 'application/json'}
    if token:headers['X-Workbench-Session'] = token
    request = Request(URL+path, headers=headers, data=None if data is None else json.dumps(data).encode())
    try:
        with HTTP.open(request, timeout=4) as reply:return reply.status, json.load(reply)
    except HTTPError as error:
        return error.code, json.load(error)


with tempfile.TemporaryDirectory(prefix='multi-host-') as folder:
    state = Path(folder)
    target = state/'shared.html'
    target.write_bytes((ROOT.parent/'客户工作页-模板.html').read_bytes())
    code = "import runpy,sys,edge_window;sys.path.insert(0,'../../../tests');from fake_edge import FakeEdge;edge_window.EdgeWindow=FakeEdge;sys.argv=['server.py','--data-dir',sys.argv[1],'--first-port','18814','--last-port','18814'];runpy.run_path('server.py',run_name='__main__')"
    child = subprocess.Popen([sys.executable,'-B','-c',code,folder],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        for _ in range(40):
            try:
                if call('/health')[0] == 200:break
            except OSError:time.sleep(.05)
        else:raise AssertionError('Test receiver did not start')
        payload = {'documentId':'customer-workpage-v1','path':str(target)}
        _,a = call('/session',{**payload,'clientId':'workbuddy'})
        _,b = call('/session',{**payload,'clientId':'codex'})
        _,purple = call('/appearance',{'theme':'ziluolan','opacity':77,'customBg':''},a['session'])
        _,blue = call('/appearance',{'theme':'keji','opacity':55,'customBg':''},b['session'])
        _,view = call('/state',{'hash':a['hash']},a['session'])
        assert view['appearance']['theme']=='ziluolan','Codex changed the WorkBuddy skin through the shared file key'
        _,reloaded = call('/session',{**payload,'clientId':'workbuddy'})
        assert reloaded['appearance']['theme']=='ziluolan','A host reload lost its own stored skin'
        status,opened = call('/handoff-fast',{'expected':a['hash'],'body':a['body'],
                                             'appearance':{'theme':'ziluolan','opacity':77,'customBg':''}},a['session'])
        assert status==202 and opened['ok']
        ticket = parse_qs(urlparse((state/'opened-url').read_text()).query)['ticket'][0]
        with HTTP.open(URL+'/view?'+urlencode({'file':str(target),'external':1,'ticket':ticket}),timeout=3) as reply:
            html = reply.read().decode('utf-8')
        assert 'data-theme="ziluolan"' in html,'Full screen used the other host skin at first paint'
        _,edge = call('/session',{**payload,'clientId':'edge-profile','external':True,'ticket':ticket})
        assert edge['appearance']['theme']=='ziluolan' and edge['appearance']['opacity']==77
        custom = {'theme':'custom','opacity':61,'customBg':'data:image/png;base64,aA=='}
        call('/appearance',custom,edge['session'])
        assert call('/state',{'hash':a['hash']},a['session'])[1]['appearance']['theme']=='custom'
        assert call('/state',{'hash':b['hash']},b['session'])[1]['appearance']['theme']=='keji'
        status,blocked = call('/handoff-fast',{'expected':b['hash'],'body':b['body']},b['session'])
        assert status!=202 and 'error' in blocked,'A different AI host reused the wrong full-screen page'
        call('/close-edge',{},edge['session'])
        print('Two-host isolation, source-bound full-screen skin, reload, return sync and wrong-window reuse protection passed')
    finally:
        child.terminate();child.wait(timeout=5)
