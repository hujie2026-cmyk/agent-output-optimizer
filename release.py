"""Build the Windows skill from the versioned source tree."""
import argparse
import hashlib
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parent
PKG = ROOT / 'agent-output-optimizer'
ENGINE = PKG / 'scripts/.workbench'


def build():
    version = re.search(r'^BUILD = "([0-9.]+)"', (ENGINE/'server.py').read_text(encoding='utf-8'), re.M)[1]
    for path, pattern, replacement in [
        (PKG/'SKILL.md', r'版本 [0-9.]+。', '版本 '+version+'。'),
        (PKG/'scripts/workpage.py', r'VERSION = "[0-9.]+"', 'VERSION = "'+version+'"'),
    ]:
        text = path.read_text(encoding='utf-8')
        updated, count = re.subn(pattern, replacement, text, count=1)
        assert count == 1
        if updated != text:
            path.write_text(updated, encoding='utf-8')
    template = PKG / 'scripts/客户工作页-模板.html'
    original = template.read_text(encoding='utf-8')
    script = (ENGINE/'page-script.js').read_text(encoding='utf-8')
    updated, count = re.subn(r'<script data-workpage-client="[^"]+">[\s\S]*?</script>',
        lambda _: f'<script data-workpage-client="{version}">{script}</script>', original, count=1)
    assert count == 1
    if updated != original:
        template.write_text(updated, encoding='utf-8', newline='\n')
    files = [PKG/n for n in ('SKILL.md','install.py','安装提示词.txt','agents/openai.yaml',
             'scripts/workpage.py','scripts/md2workpage.py','scripts/客户工作页-模板.html')]
    files += [ENGINE/n for n in ('server.py','workbench_sync.py','host_identity.py','edge_window.py',
              'receiver_browser.py','tts_worker.py','page-script.js','developer-contact.js')]
    files += sorted((ENGINE/'themes').glob('*.jpg'))
    assert len(files) == 28
    dist = ROOT / 'dist'
    dist.mkdir(exist_ok=True)
    archive = dist / f'{PKG.name}-{version}.zip'
    temporary = archive.with_suffix('.part')
    with zipfile.ZipFile(temporary,'w') as z:
        for file in files:
            data = file.read_bytes()
            if file.suffix != '.jpg':
                assert not re.search(r'AI\s*对讲机|网页接收端|[A-Za-z]:[\\/]Users[\\/]|杰哥|胡杰', data.decode('utf-8'),re.I), file
            item = zipfile.ZipInfo(file.relative_to(ROOT).as_posix(),(2026,1,1,0,0,0))
            z.writestr(item,data,compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(temporary) as z:
        assert z.testzip() is None
        for file in files:
            assert z.read(file.relative_to(ROOT).as_posix()) == file.read_bytes()
    temporary.replace(archive)
    print(archive.name,hashlib.sha256(archive.read_bytes()).hexdigest())
    return archive


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['build'])
    parser.parse_args()
    build()
