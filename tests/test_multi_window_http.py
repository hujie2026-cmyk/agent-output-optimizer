"""Isolated real HTTP/save checks. Fake native window; no TTS/audio calls."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlparse
from urllib.request import Request, build_opener, ProxyHandler

ROOT=Path(__file__).resolve().parents[1] / 'agent-output-optimizer/scripts/.workbench'
BASE='http://127.0.0.1:18861'

def call(route, data=None, token=None):
    headers={'Content-Type':'application/json'}
    if token:headers['X-Workbench-Session']=token
    req=Request(BASE+route, data=None if data is None else json.dumps(data).encode('utf-8'), headers=headers)
    try:
        with build_opener(ProxyHandler({})).open(req,timeout=12) as response:
            return response.status,json.load(response)
    except HTTPError as error:
        return error.code,json.load(error)

with tempfile.TemporaryDirectory(prefix='receiver-multi-window-') as directory:
    state=Path(directory)
    template=(ROOT.parent/'客户工作页-模板.html').read_text(encoding='utf-8')
    def fixture(name,body):
        target=state/name
        target.write_text(re.sub(r'(<main\b[^>]*>)[\s\S]*?(</main>)',lambda m:m[1]+body+m[2],template,count=1),encoding='utf-8')
        return target
    files=[fixture(f'doc-{i}.html',f'<h1>Document {i}</h1>') for i in range(24)]
    child_code="import sys; sys.path.insert(0,'../../../tests'); import edge_window; from fake_edge import FakeEdge; edge_window.EdgeWindow=FakeEdge; sys.argv=['server.py','--data-dir',sys.argv[1],'--first-port','18861','--last-port','18861']; import server; server.receiver_hotkeys=lambda:None; server.main()"
    child=subprocess.Popen([sys.executable,'-B','-c',child_code,directory],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    try:
        for i in range(60):
            try:
                if call('/health')[0]==200:break
            except OSError:time.sleep(.1)
        else:raise AssertionError('isolated server did not start')
        code,delivery=call('/open',{'path':str(files[0])})
        assert code==200 and not (state/'opened-url').exists(), '/open launched an external browser'
        assert delivery['mode']=='sidebar' and parse_qs(urlparse(delivery['url']).query)['file']==[str(files[0])],delivery
        assert call('/open-pending')[1]['path'] is None,'a legacy watcher can still open a browser'
        def register(target,view):
            code,result=call('/session',{'documentId':'customer-workpage-v1','path':str(target),'clientId':'shared-preview-origin','viewId':view})
            assert code==200 and result['editable'],result
            return result
        with ThreadPoolExecutor(max_workers=12) as pool:
            sessions=list(pool.map(lambda item:register(item[1],f'view-{item[0]}'),enumerate(files)))
        assert register(files[0],'view-0')['session']==sessions[0]['session']
        mirror=register(files[0],'mirror')
        def save(item):
            i,session=item
            body=f'<h1>Document {i}</h1><p>Saved only to file {i}</p>'
            code,result=call('/save',{'expected':session['hash'],'body':body},session['session'])
            assert code==200 and result['saved'],result
            assert body in files[i].read_text(encoding='utf-8')
            return result
        with ThreadPoolExecutor(max_workers=12) as pool:
            saved=list(pool.map(save,enumerate(sessions)))
        code,error=call('/save',{'expected':mirror['hash'],'body':'<p>stale change</p>'},mirror['session'])
        assert code==409 and error['code']=='version_conflict',error
        code,ack=call('/save',{'expected':sessions[0]['hash'],'body':'<h1>Document 0</h1><p>Saved only to file 0</p>'},sessions[0]['session'])
        assert code==200 and ack['saved'],'lost save acknowledgements must be retryable'
        one=fixture('copy-one.html','<p>identical body</p>');two=fixture('copy-two.html','<p>identical body</p>')
        register(one,'one');register(two,'two')
        code,error=call('/session',{'documentId':'customer-workpage-v1','clientId':'unknown','body':'<p>identical body</p>'})
        assert code==400 and '相同' in error['error'],error
        # Simulate a managed fullscreen window without opening a real browser.
        side=sessions[0]
        code,opened=call('/handoff-fast',{'expected':saved[0]['hash'],'body':'<p>fullscreen draft</p>'},side['session'])
        assert code==202,opened
        ticket=parse_qs(urlparse((state/'opened-url').read_text(encoding='utf-8')).query)['ticket'][0]
        code,edge=call('/session',{'documentId':'customer-workpage-v1','path':str(files[0]),'clientId':'external','viewId':'edge','external':True,'ticket':ticket})
        for i in range(40):
            _,edge_state=call('/state',{},edge['session'])
            if edge_state['editable']:break
            time.sleep(.05)
        assert edge_state['editable'],edge_state
        code,error=call('/save',{'expected':saved[0]['hash'],'body':'<p>blocked sidebar</p>'},mirror['session'])
        assert code==409 and error['code']=='editing_elsewhere',error
        assert call('/state',{},sessions[1]['session'])[1]['editable']
        other = sessions[1]
        code,opened=call('/handoff-fast',{'expected':saved[1]['hash'],'body':'<p>other document</p>'},other['session'])
        assert code==202,opened
        other_ticket=parse_qs(urlparse((state/'opened-url').read_text(encoding='utf-8')).query)['ticket'][0]
        assert other_ticket != ticket
        _,other_edge=call('/session',{'documentId':'customer-workpage-v1','path':str(files[1]),'clientId':'external','viewId':'other-edge','external':True,'ticket':other_ticket})
        for i in range(40):
            _,other_state=call('/state',{},other_edge['session'])
            if other_state['editable']:break
            time.sleep(.05)
        assert other_state['editable'],other_state
        assert call('/health')[1]['externalWindow']['count']==2
        for index, editor, state_before in ((0, edge, edge_state), (1, other_edge, other_state)):
            body=f'<p>Edited in Edge window {index}</p>'
            code,result=call('/save',{'expected':state_before['hash'],'body':body},editor['session'])
            assert code==200 and result['saved'],result
            assert body in files[index].read_text(encoding='utf-8')
        assert call('/close-edge',{},sessions[2]['session'])[0]==400, 'An unrelated sidebar must not close either window'
        assert call('/request-close',{},other['session'])[0]==200
        assert call('/state',{},edge['session'])[1]['commands']==[]
        assert call('/state',{},other_edge['session'])[1]['commands']==['close-edge']
        call('/close-edge',{},other_edge['session'])
        assert call('/state',{},other['session'])[1]['editable']
        assert call('/state',{},edge['session'])[1]['editable']
        assert call('/health')[1]['externalWindow']['count']==1
        call('/close-edge',{},edge['session'])
        assert call('/state',{'focused':True},side['session'])[1]['editable']
        assert call('/state',{'focused':True},mirror['session'])[1]['editable']
        assert call('/health')[1]['externalWindow']['count']==0
        print('PASS: 24 concurrent file saves and two independent Edge handoffs, writes and returns')
    finally:
        child.terminate();child.wait(timeout=8)
        errors=child.stderr.read().decode(errors='replace')
        if errors:print(errors[-1800:])
