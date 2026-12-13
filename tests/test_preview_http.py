"""Local AI preview origins may bridge; remote sites and fake hosts may not."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, build_opener, ProxyHandler

ROOT = Path(__file__).resolve().parents[1] / 'agent-output-optimizer/scripts/.workbench'
URL = 'http://127.0.0.1:18816'
ORIGIN = 'http://127.0.0.1:18159'
HTTP = build_opener(ProxyHandler({}))


def call(route, data=None, token=None, origin=ORIGIN, method=None, extra=None):
    headers = {'Content-Type': 'application/json', 'Origin': origin, **(extra or {})}
    if token:
        headers['X-Workbench-Session'] = token
    request = Request(URL+route, headers=headers, method=method,
                      data=None if data is None else json.dumps(data).encode())
    try:
        response = HTTP.open(request, timeout=4)
    except HTTPError as error:
        response = error
    with response:
        raw = response.read()
        return response.status, dict(response.headers), raw


with tempfile.TemporaryDirectory(prefix='preview-bridge-') as folder:
    state = Path(folder)
    target = state/'客户回归页.html'
    body = '<h1>跨端口预览专用</h1><h2>正文目录</h2><p>不碰用户正文。</p><table><tr><td>甲 &amp; 乙</td></tr></table>'
    browser_body = body.replace('<h2>', '<h2 id="section-1">').replace('<tr>', '<tbody><tr>').replace('</tr>', '</tr></tbody>')
    source = (ROOT.parent/'客户工作页-模板.html').read_text(encoding='utf-8')
    source = re.sub(r'(<main\b[^>]*>)[\s\S]*?(</main>)', lambda m:m[1]+body+m[2], source, count=1)
    target.write_text(source, encoding='utf-8', newline='')
    code = "import runpy,sys,edge_window;sys.path.insert(0,'../../../tests');from fake_edge import FakeEdge;edge_window.EdgeWindow=FakeEdge;sys.argv=['server.py','--data-dir',sys.argv[1],'--first-port','18816','--last-port','18816'];runpy.run_path('server.py',run_name='__main__')"
    child = subprocess.Popen([sys.executable,'-B','-c',code,folder],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        for _ in range(40):
            try:
                if call('/health',origin='null')[0] == 200:
                    break
            except OSError:
                time.sleep(.05)
        else:
            raise AssertionError('Isolated test receiver did not start')
        status,headers,_ = call('/health')
        assert status == 200, 'Another local preview port was rejected'
        assert headers['Access-Control-Allow-Origin'] == ORIGIN
        assert headers['Vary'] == 'Origin'
        status,headers,_ = call('/session',method='OPTIONS',extra={
            'Access-Control-Request-Method':'POST',
            'Access-Control-Request-Headers':'content-type,x-workbench-session',
            'Access-Control-Request-Private-Network':'true'})
        assert status == 204
        assert headers['Access-Control-Allow-Private-Network'] == 'true'
        for origin in ['https://example.com','http://localhost.evil:18159',
                       'http://127.0.0.1.evil:18159','http://user@127.0.0.1:18159',
                       'http://127.0.0.1:18159/path','http://127.0.0.1:18159?x=1']:
            assert call('/health',origin=origin)[0] == 403, origin
        assert call('/health',extra={'Host':'attacker.invalid:18816'})[0] == 403
        assert call('/health',origin='http://localhost:18160')[0] == 200
        # Register the original, then bind a static preview solely by its real body.
        assert call('/view?'+urlencode({'file':str(target)}))[0] == 200
        status,_,raw = call('/session',{'documentId':'customer-workpage-v1','clientId':'static-preview','body':browser_body})
        result = json.loads(raw)
        assert status == 200 and result['path'] == str(target)
        changed = body+'<p>跨端口写回成功</p>'
        status,_,raw = call('/save',{'expected':result['hash'],'body':changed},result['session'])
        assert status == 200 and json.loads(raw)['saved']
        assert changed in target.read_text(encoding='utf-8')
        assert b'\r\n' not in target.read_bytes()
        assert call('/theme/qinglv.jpg')[0] == 200
        # Never guess between two originals that are indistinguishable to a preview.
        twin = state/'另一份相同正文.html'
        twin.write_text(target.read_text(encoding='utf-8').replace(changed, changed+'<!--copy-->'),encoding='utf-8',newline='')
        assert call('/view?'+urlencode({'file':str(twin)}))[0] == 200
        ambiguous = changed.replace('<h2>', '<h2 id="section-1">').replace('<tr>', '<tbody><tr>').replace('</tr>', '</tr></tbody>')
        status,_,raw = call('/session',{'documentId':'customer-workpage-v1','clientId':'ambiguous-preview','body':ambiguous})
        assert status == 400 and '多份原文件' in json.loads(raw)['error']
        print('Local preview CORS/preflight, body-only original-file save and remote-origin rejection passed')
    finally:
        child.terminate()
        child.wait(timeout=5)
