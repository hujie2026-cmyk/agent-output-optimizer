from __future__ import annotations

from hashlib import sha256
from html.parser import HTMLParser
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlencode, urlsplit
import argparse
import hmac
import json
import msvcrt
import sys
import os
import queue
import re
import secrets
import socket
import subprocess
import tempfile
import threading
import time
import ctypes
from workbench_sync import WorkbenchHub
from edge_window import EdgeWindow
import receiver_browser as receiver_view
from host_identity import foreground_pid, foreground_window, process_ancestors


# ---------- 朗读时静音其它程序（按音频会话静音，放行正在朗读的浏览器进程） ----------
class _GUID(ctypes.Structure):
    _fields_ = [("Data1", ctypes.c_ulong), ("Data2", ctypes.c_ushort),
                ("Data3", ctypes.c_ushort), ("Data4", ctypes.c_ubyte * 8)]


def _guid(text):
    g = _GUID()
    ctypes.windll.ole32.CLSIDFromString(text, ctypes.byref(g))
    return g


_CLSID_ENUM = _guid("{BCDE0395-E52F-467C-8E3D-C4579291692E}")
_IID_ENUM = _guid("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
_IID_SESSION_MGR2 = _guid("{77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F}")
_IID_SIMPLE_VOL = _guid("{87CE5498-68D6-44E5-9215-6DA47EF883D8}")


def _vt(ptr, index, restype=ctypes.c_long, *argtypes):
    """取 COM 对象 vtable 第 index 个方法，绑成可直接调用的函数（第 0 参是 this）。"""
    table = ctypes.cast(ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
    return ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)(table[index])


def _release(ptr):
    try:
        if ptr:
            _vt(ptr, 2, ctypes.c_ulong)(ptr)
    except Exception:
        pass


def _client_pid(client_port):
    """从 TCP 连接表反查本服务端口上 client_port 这条连接的进程 PID（即发出请求的浏览器）。
    读不到就返回 None——宁可放弃静音，也绝不能把朗读自己静掉。
    注意：一条连接在表里有两行（客户端视角 + 服务端视角），必须取“客户端视角”
    那一行（localPort=客户端端口），否则拿到的是服务进程自己的 PID。"""
    try:
        class _Row(ctypes.Structure):
            _fields_ = [("state", ctypes.c_ulong), ("localAddr", ctypes.c_ulong),
                        ("localPort", ctypes.c_ulong), ("remoteAddr", ctypes.c_ulong),
                        ("remotePort", ctypes.c_ulong), ("pid", ctypes.c_ulong)]

        class _Table(ctypes.Structure):
            _fields_ = [("num", ctypes.c_ulong), ("rows", _Row * 32768)]

        iphlp = ctypes.windll.iphlpapi
        size = ctypes.c_ulong(0)
        iphlp.GetExtendedTcpTable(None, ctypes.byref(size), False, 2, 5, 0)
        buffer = ctypes.create_string_buffer(max(size.value, 64))
        if iphlp.GetExtendedTcpTable(buffer, ctypes.byref(size), False, 2, 5, 0) != 0:
            return None
        table = ctypes.cast(buffer, ctypes.POINTER(_Table)).contents
        want_local = socket.htons(PORT)
        want_remote = socket.htons(int(client_port))
        for row in table.rows[: table.num]:
            if row.state != 5:  # 只要已建立的连接，跳过 TIME_WAIT 等残留行
                continue
            if row.localPort == want_remote and row.remotePort == want_local:
                pid = int(row.pid)
                if pid and pid != os.getpid():
                    return pid
    except Exception:
        pass
    return None


def _proc_name(pid):
    """按 PID 取进程可执行文件名（小写），取不到返回空串。"""
    if not pid:
        return ""
    try:
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return ""
        size = ctypes.c_ulong(32768)
        buffer = ctypes.create_unicode_buffer(size.value)
        ok = kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size))
        kernel32.CloseHandle(handle)
        return Path(buffer.value).name.lower() if ok else ""
    except Exception:
        return ""


def _mute_other_sessions(on, allow_pid):
    """静音/恢复默认输出设备上其它程序的音频会话。

    allow_pid 是正在播放朗读音频的浏览器进程，永远不碰；同时放行与其同名的
    进程族（WebView2/Chrome 的网络请求进程和音频会话进程 PID 不同，靠文件名对齐）。
    静音时只处理当前正在出声（Active）的会话，恢复时全部放开。
    任何一步失败都会整体失败（返回 False），由页面决定是否提示。"""
    ole32 = ctypes.windll.ole32
    allow_name = _proc_name(allow_pid) if allow_pid else ""
    try:
        ole32.CoInitialize(None)
    except Exception:
        pass
    enum = dev = mgr = senum = None
    try:
        enum = ctypes.c_void_p()
        if ole32.CoCreateInstance(ctypes.byref(_CLSID_ENUM), None, 1,
                                  ctypes.byref(_IID_ENUM), ctypes.byref(enum)) != 0:
            return False
        dev = ctypes.c_void_p()
        get_default = _vt(enum, 4, ctypes.c_long, ctypes.c_int, ctypes.c_int,
                          ctypes.POINTER(ctypes.c_void_p))
        if get_default(enum, 0, 1, ctypes.byref(dev)) != 0:
            return False
        activate = _vt(dev, 3, ctypes.c_long, ctypes.POINTER(_GUID), ctypes.c_uint,
                       ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))
        mgr = ctypes.c_void_p()
        if activate(dev, ctypes.byref(_IID_SESSION_MGR2), 23, None, ctypes.byref(mgr)) != 0:
            return False
        get_enum = _vt(mgr, 5, ctypes.c_long, ctypes.POINTER(ctypes.c_void_p))
        senum = ctypes.c_void_p()
        if get_enum(mgr, ctypes.byref(senum)) != 0:
            return False
        count = ctypes.c_int(0)
        get_count = _vt(senum, 3, ctypes.c_long, ctypes.POINTER(ctypes.c_int))
        if get_count(senum, ctypes.byref(count)) != 0:
            return False
        get_session = _vt(senum, 4, ctypes.c_long, ctypes.c_int,
                          ctypes.POINTER(ctypes.c_void_p))
        ok = True
        for index in range(count.value):
            sess = ctypes.c_void_p()
            if get_session(senum, index, ctypes.byref(sess)) != 0:
                ok = False
                continue
            try:
                pid = ctypes.c_ulong(0)
                _vt(sess, 14, ctypes.c_long, ctypes.POINTER(ctypes.c_ulong))(
                    sess, ctypes.byref(pid))
                pid_value = int(pid.value)
                if pid_value == allow_pid:
                    continue
                if allow_name and _proc_name(pid_value) == allow_name:
                    continue
                if on:
                    state = ctypes.c_int(0)
                    _vt(sess, 3, ctypes.c_long, ctypes.POINTER(ctypes.c_int))(
                        sess, ctypes.byref(state))
                    if state.value != 1:  # 只在正在出声时才静音
                        continue
                vol = ctypes.c_void_p()
                qi = _vt(sess, 0, ctypes.c_long, ctypes.POINTER(_GUID),
                         ctypes.POINTER(ctypes.c_void_p))
                if qi(sess, ctypes.byref(_IID_SIMPLE_VOL), ctypes.byref(vol)) != 0:
                    ok = False
                    continue
                set_mute = _vt(vol, 5, ctypes.c_long, ctypes.c_int, ctypes.c_void_p)
                if set_mute(vol, 1 if on else 0, None) != 0:
                    ok = False
                _release(vol)
            finally:
                _release(sess)
        return ok
    except Exception:
        return False
    finally:
        for item in (senum, mgr, dev, enum):
            _release(item)


SERVICE_NAME = "ai-talkie-receiver"
INSTANCE_ID = "receiver-v1"
MAIN = re.compile(
    r'(<main\b(?=[^>]*\bdata-workbench-id="([A-Za-z0-9._:-]{8,100})")(?=[^>]*\bdata-body-hash=")'
    r'[^>]*\bdata-body-hash=")([a-f0-9]{64})("[^>]*>)([\s\S]*?)(</main>)',
    re.I,
)
UNSAFE = re.compile(r'<\s*/?\s*(script|main|iframe|object|embed)\b|\bon\w+\s*=|javascript:', re.I)
MAX_WORKPAGE_REQUEST_BYTES = 32_000_000


class RequestTooLarge(ValueError):
    pass


SAVE_LOCK = threading.RLock()
REGISTRY_LOCK = threading.RLock()
OPEN_LOCK = threading.RLock()
_LOG_LOCK = threading.Lock()
_DOC_CACHE_LOCK = threading.Lock()
_DOC_CACHE = {}
_CANON_CACHE = {}
_DOC_CACHE_MAX = 512
HUB = WorkbenchHub()
SESSIONS = HUB.sessions
PORT = 0
BUILD = "1.0.0"
PACKAGE_ID = sha256(str(Path(__file__).resolve().parent).casefold().encode("utf-8")).hexdigest()[:16]


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--first-port", type=int, default=18790)
    parser.add_argument("--last-port", type=int, default=18800)
    return parser.parse_args()


ARGS = parse_args()
DATA_DIR = Path(ARGS.data_dir).resolve()
DATA_DIR.mkdir(parents=True, exist_ok=True)
STATE_FILE = DATA_DIR / "state.json"
LOG_FILE = DATA_DIR / "service.log"
LOCK_FILE = DATA_DIR / "service.lock"
THEMES_DIR = (Path(__file__).resolve().parent / "themes").resolve()
PATH_REGISTRY_FILE = DATA_DIR / "path-registry.json"
APPEARANCE_FILE = DATA_DIR / "appearance.json"
APPEARANCE_LOCK = threading.RLock()
try:
    APPEARANCES = json.loads(APPEARANCE_FILE.read_text(encoding="utf-8"))
    if not isinstance(APPEARANCES,dict):APPEARANCES={}
except (OSError,ValueError):
    APPEARANCES = {}


def appearance_key(target, client_id=None):
    if client_id and client_id.startswith('agent-'):
        return client_id
    key = str(target).casefold()
    return key + '|view:' + client_id if client_id else key


def document_appearance(target, client_id=None):
    with APPEARANCE_LOCK:
        value=APPEARANCES.get(appearance_key(target, client_id))
        return dict(value) if isinstance(value,dict) else None


def set_document_appearance(target, payload, client_id=None):
    theme=payload.get("theme")
    allowed={"songshi","keji","shenkong","nuan","ziluolan","yinghua","nuannzong","custom",
             "qinglv","qifeng","caihui","dancai","jinbi","jinlan","caimo","heli","fencai","yulan","xiangyun","xuejing","huaniao"}
    opacity=float(payload.get("opacity",68))
    image=payload.get("customBg","")
    if theme not in allowed or not 40<=opacity<=95:raise ValueError("风格或透明度不支持")
    if not isinstance(image,str) or len(image)>10_000_000 or (image and not re.fullmatch(r"data:image/(?:png|jpeg|webp|gif|bmp);base64,[A-Za-z0-9+/=\s]+",image)):
        raise ValueError("背景图需为 PNG、JPEG、WebP、GIF 或 BMP，且编码后不超过 10MB")
    value={"theme":theme,"opacity":round(opacity),"customBg":image,"version":secrets.token_hex(12)}
    with APPEARANCE_LOCK:
        updated=dict(APPEARANCES);updated[appearance_key(target,client_id)]=value
        fd,temporary=tempfile.mkstemp(dir=DATA_DIR,suffix=".appearance.tmp")
        try:
            with os.fdopen(fd,"w",encoding="utf-8") as output:
                json.dump(updated,output,ensure_ascii=False);output.flush();os.fsync(output.fileno())
            os.replace(temporary,APPEARANCE_FILE)
            APPEARANCES.clear();APPEARANCES.update(updated)
        finally:
            if os.path.exists(temporary):os.unlink(temporary)
    return value


def log(message):
    from datetime import datetime
    line = f"{datetime.now():%Y-%m-%d %H:%M:%S} {message}\n"
    with _LOG_LOCK:
        with LOG_FILE.open("a", encoding="utf-8") as output:
            output.write(line)


EDGE = EdgeWindow(DATA_DIR / "edge-workpage-profile", HUB.window_closed, log)


def close_managed_edge(ticket):
    if HUB.request_close(ticket) == "native":
        EDGE.close(ticket)


def session_foreground(session):
    hwnd = foreground_window()
    pid = session.get("pid")
    return hwnd if hwnd and pid and foreground_pid(hwnd) in process_ancestors(pid) else None


def commit_handoff(token, ticket, body, expected):
    session = SESSIONS[token]
    error = None
    started = time.perf_counter()
    try:
        with SAVE_LOCK:
            target, source, match, current_hash = load_document(str(session["target"]), session["documentId"])
            new_hash = digest(body)
            if current_hash != new_hash:
                if not hmac.compare_digest(current_hash, expected):
                    raise ValueError("原文件版本已变化，保留当前草稿")
                updated = source[:match.start(3)] + new_hash + source[match.end(3):match.start(5)] + body + source[match.end(5):]
                atomic_write(target, updated)
                if load_document(str(target), session["documentId"])[3] != new_hash:
                    raise OSError("保存后核对失败")
            session["lastSavedHash"] = new_hash
            register_document(target)
    except Exception as failure:
        error = str(failure)
        log("后台交接保存失败：" + error)
    HUB.finish_external_save(session["target"], ticket, error)
    log("后台交接落盘完成：" + str(round(time.perf_counter()-started,3)) + "s")


def open_handoff(token, body, expected, from_hotkey=False):
    with OPEN_LOCK:
        session = SESSIONS[token]
        queued_origin = session.pop("openOriginHwnd", None)
        origin = session_foreground(session)
        if session["released"] or session["external"]:
            raise ValueError("请在当前侧栏工作页打开独立窗口")
        if from_hotkey and (not queued_origin or queued_origin != origin or session.get("visible") is False):
            raise ValueError("当前焦点已变化，请在目标工作页按 Alt+W")
        managed = HUB.external(session["target"])
        if managed:
            if managed["source"] != token or managed["closing"] or managed["closed"]:
                raise ValueError("这份文件已有独立编辑窗口，请先将它关闭")
            EDGE.focus(managed["id"])
            return {"ok": True, "reused": True}
        ticket = HUB.begin_external(token, body, expected)
        try:
            EDGE.open(receiver_view.view_url(PORT, session["target"], ticket), ticket, origin or 0)
        except Exception:
            HUB.finish_external_save(session["target"], ticket, "Edge 打开失败，草稿仍保留")
            HUB.window_closed(ticket)
            raise
        threading.Thread(target=commit_handoff,args=(token,ticket,body,expected),daemon=True).start()
        return {"ok": True, "pending": True, "hash": digest(body)}


def write_state(value):
    fd, temporary = tempfile.mkstemp(dir=DATA_DIR, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as output:
            json.dump(value, output, ensure_ascii=False, indent=2)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, STATE_FILE)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def digest(value):
    return sha256(value.encode("utf-8")).hexdigest()


def load_registry():
    """正文哈希 → 原文件绝对路径 的注册表（供内置预览拿不到路径时按正文反查）。"""
    try:
        value = json.loads(PATH_REGISTRY_FILE.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def save_registry(value):
    fd, temporary = tempfile.mkstemp(dir=DATA_DIR, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as output:
            json.dump(value, output, ensure_ascii=False)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, PATH_REGISTRY_FILE)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def register_document(target):
    """把文档路径登记进注册表（按正文哈希索引），任何一次成功打开/会话都会刷新。"""
    try:
        resolved, _, match, key = load_document(str(target))
        target_str = str(resolved)
        path_key = 'path:' + digest(target_str.casefold())
        with REGISTRY_LOCK:
            registry = load_registry()
            # Prune stale/missing entries once so registry stays compact and fast.
            stale = [k for k, v in registry.items() if not isinstance(v, str) or not os.path.isfile(v)]
            dirty = bool(stale)
            for k in stale:
                registry.pop(k, None)
            if registry.get(key) != target_str or registry.get(path_key) != target_str:
                registry[key] = target_str
                registry[path_key] = target_str
                dirty = True
            if not dirty:
                return
            while len(registry) > 1200:
                registry.pop(next(iter(registry)))
            save_registry(registry)
    except (OSError, ValueError):
        pass


def canonical_body(body):
    """Match browser-normalized markup without mistaking different text for the same file."""
    class IdentityParser(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.parts = []

        def handle_starttag(self, tag, attrs):
            # Browsers insert tbody, and the workpage builds temporary outline anchors.
            if tag == "tbody":
                return
            attrs = [(name, value) for name, value in attrs
                     if not (tag in {"h2", "h3"} and name == "id"
                             and re.fullmatch(r"section-\d+", value or ""))]
            self.parts.append(("open", tag, tuple(sorted(attrs))))

        def handle_endtag(self, tag):
            if tag not in {"tbody", "area", "base", "br", "col", "embed", "hr", "img",
                           "input", "link", "meta", "param", "source", "track", "wbr"}:
                self.parts.append(("close", tag))

        def handle_startendtag(self, tag, attrs):
            self.handle_starttag(tag, attrs)
            self.handle_endtag(tag)

        def handle_data(self, data):
            # Ignore indentation, not case or meaningful words/attributes.
            value = re.sub(r"\s+", " ", data).strip()
            if value:
                self.parts.append(("text", value))

    parser = IdentityParser()
    parser.feed(body)
    parser.close()
    return tuple(parser.parts)


def cached_canonical_body(body_hash, body):
    with _DOC_CACHE_LOCK:
        cached = _CANON_CACHE.get(body_hash)
    if cached is not None:
        return cached
    parsed = canonical_body(body)
    with _DOC_CACHE_LOCK:
        if len(_CANON_CACHE) >= _DOC_CACHE_MAX and body_hash not in _CANON_CACHE:
            _CANON_CACHE.pop(next(iter(_CANON_CACHE)), None)
        _CANON_CACHE[body_hash] = parsed
    return parsed


def atomic_write(path, content):
    fd, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as output:
            output.write(content)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    try:
        cache_key = str(Path(path).resolve()).casefold()
        with _DOC_CACHE_LOCK:
            _DOC_CACHE.pop(cache_key, None)
    except OSError:
        pass


def load_document(path_value, document_id=None):
    target = Path(path_value).resolve()
    if target.suffix.lower() not in {".html", ".htm"}:
        raise ValueError("只支持 HTML 网页工作页")
    try:
        st = target.stat()
    except FileNotFoundError:
        raise FileNotFoundError("找不到当前 HTML 原文件")
    if not target.is_file():
        raise FileNotFoundError("找不到当前 HTML 原文件")
    sig = (st.st_mtime_ns, st.st_size)
    cache_key = str(target).casefold()
    with _DOC_CACHE_LOCK:
        entry = _DOC_CACHE.get(cache_key)
    if entry and entry[0] == sig:
        _, source, match, current_hash, doc_id = entry
    else:
        source = target.read_text(encoding="utf-8")
        match = MAIN.search(source)
        if not match:
            raise ValueError("网页不是 工作页格式，或文档标识不一致")
        doc_id = match.group(2)
        current_hash = digest(match.group(5))
        with _DOC_CACHE_LOCK:
            if len(_DOC_CACHE) >= _DOC_CACHE_MAX and cache_key not in _DOC_CACHE:
                _DOC_CACHE.pop(next(iter(_DOC_CACHE)), None)
            _DOC_CACHE[cache_key] = (sig, source, match, current_hash, doc_id)
    if document_id is not None and doc_id != document_id:
        raise ValueError("网页不是 工作页格式，或文档标识不一致")
    return target, source, match, current_hash


class ExclusiveServer(ThreadingHTTPServer):
    """固定工作线程池 + 队列。

    原实现直接在 accept 主循环里 Thread.start()。CPython 的 Thread.start()
    会无限等待新线程写下 _started 事件；一旦系统拒绝创建线程（句柄/内存紧张、
    安全软件拦截），主线程就永久停在 Event.wait()，端口还在 LISTENING 但再也没有
    请求被处理——表现为「页面时好时坏、一旦坏了怎么刷新都打不开」。
    这里让主线程只做 put_nowait，永不阻塞在 Thread.start() 上。
    """

    allow_reuse_address = True
    request_queue_size = 128
    daemon_threads = True
    WORKERS = 24
    MAX_PENDING = 128
    # handle_request() 在这个时间内没有请求就返回一次，主循环才能刷新心跳。
    # 不设的话 select(None) 会永久阻塞，看门狗会误判为停摆把服务杀掉。
    timeout = 0.5

    def __init__(self, *args, **kwargs):
        self._queue = queue.Queue(maxsize=self.MAX_PENDING)
        super().__init__(*args, **kwargs)
        for index in range(self.WORKERS):
            threading.Thread(target=self._worker, daemon=True,
                             name=f'workpage-worker-{index}').start()

    def server_bind(self):
        # 这里故意不再设置 SO_EXCLUSIVEADDRUSE。
        # 服务端用 HTTP/1.0 主动关闭连接，会留下大量 TIME_WAIT；独占绑定会让端口
        # 在 TIME_WAIT 期间无法重新绑定，于是服务一崩就有好几分钟起不来，
        # 表现成「时好时坏、坏了很久才自己好」。单实例保护由 service.lock 文件锁
        # 负责，不依赖端口独占。
        super().server_bind()

    def _worker(self):
        while True:
            request, client_address = self._queue.get()
            try:
                self.process_request_thread(request, client_address)
            except Exception:
                try:
                    self.shutdown_request(request)
                except Exception:
                    pass
            finally:
                self._queue.task_done()

    def process_request(self, request, client_address):
        try:
            self._queue.put_nowait((request, client_address))
        except queue.Full:
            # 工作线程全被占满时快速拒绝，绝不让主循环挂住。
            try:
                self.shutdown_request(request)
            except Exception:
                pass

    def handle_error(self, request, client_address):
        # 忽略客户端断开或刷新导致的静默 socket 异常
        pass


class Handler(BaseHTTPRequestHandler):
    # 客户端连上却不发请求（半开连接/浏览器取消）时，不能让工作线程永久阻塞。
    timeout = 20
    # 显式固定为短连接，避免 keep-alive 长期占住工作线程。
    protocol_version = "HTTP/1.0"

    def log_message(self, *_args):
        pass

    def allowed(self):
        expected = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
        if self.headers.get("Host", "").lower() not in expected:
            return False
        origin = self.headers.get("Origin")
        if not origin or origin == "null":
            return True
        # Different AI tools use different loopback preview ports. Never allow remote origins.
        match = re.fullmatch(r"http://(?:127\.0\.0\.1|localhost|\[::1\])(?::([0-9]{1,5}))?", origin, re.I)
        return bool(match and (match[1] is None or 1 <= int(match[1]) <= 65535))

    def cors_origin(self):
        origin = self.headers.get("Origin")
        return (origin or "null") if self.allowed() else "null"

    def reply(self, code, value):
        try:
            data = json.dumps(value, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Access-Control-Allow-Origin", self.cors_origin())
            self.send_header("Vary", "Origin")
            self.end_headers()
            self.wfile.write(data)
        except (ConnectionError, BrokenPipeError, OSError):
            pass

    def reply_file(self, code, data, mime):
        try:
            self.send_response(code)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Permissions-Policy", "fullscreen=()")
            self.send_header("Access-Control-Allow-Origin", self.cors_origin())
            self.send_header("Vary", "Origin")
            self.end_headers()
            self.wfile.write(data)
        except (ConnectionError, BrokenPipeError, OSError):
            pass

    def do_OPTIONS(self):
        if not self.allowed():
            return self.reply(403, {"error": "Forbidden"})
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", self.cors_origin())
        self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Workbench-Session")
        self.send_header("Access-Control-Max-Age", "600")
        if self.headers.get("Access-Control-Request-Private-Network") == "true":
            self.send_header("Access-Control-Allow-Private-Network", "true")
        self.end_headers()

    def do_GET(self):
        if not self.allowed():
            return self.reply(403, {"error": "Forbidden"})
        path = urlsplit(self.path).path
        if path == "/health":
            return self.reply(200, {"service": SERVICE_NAME, "instanceId": INSTANCE_ID, "packageId": PACKAGE_ID, "ok": True, "port": PORT, "build": BUILD, "hotkeyError": HUB.hotkey_error, "externalWindow": EDGE.status()})
        if path == "/workbench.js":
            return self.reply_file(200, b"\n".join((Path(__file__).parent / name).read_bytes() for name in ("page-script.js","developer-contact.js")), "application/javascript; charset=utf-8")
        if path == "/view" or path.startswith("/view/"):
            return self.serve_view()
        if path == "/open-pending":
            # Older launchers poll this route and launch a native window.
            return self.reply(200, {"path": None})
        if path.startswith("/theme/"):
            name = path[len("/theme/"):]
            if not re.fullmatch(r"[A-Za-z0-9_]+\.jpg", name):
                return self.reply(404, {"error": "Not found"})
            target = (THEMES_DIR / name).resolve()
            try:
                if target.parent != THEMES_DIR or not target.is_file():
                    return self.reply(404, {"error": "Not found"})
                return self.reply_file(200, target.read_bytes(), "image/jpeg")
            except OSError:
                return self.reply(404, {"error": "Not found"})
        return self.reply(404, {"error": "Not found"})

    def serve_view(self):
        """内置浏览器入口：把本地 HTML 网页经本服务渲染，页面内自动保存/朗读/静音全部可用。
        页面不知道自己磁盘路径的问题，通过注入 window.__workbenchPath 解决。
        文件参数两种写法：/view?file=<绝对路径> 或 /view/<绝对路径>（部分面板会丢查询串）。"""
        from urllib.parse import parse_qs, unquote
        parsed = urlsplit(self.path)
        file_arg = None
        try:
            file_arg = parse_qs(parsed.query).get("file", [None])[0]
        except Exception:
            file_arg = None
        if not isinstance(file_arg, str) or not file_arg.strip():
            rest = unquote(parsed.path[len("/view"):])
            if rest.startswith("/"):
                rest = rest[1:]
            if rest.strip():
                file_arg = rest
        if not isinstance(file_arg, str) or not file_arg.strip():
            return self.reply(400, {"error": "缺少文件参数"})
        target = Path(file_arg).resolve()
        if target.suffix.lower() not in {".html", ".htm"} or not target.is_file():
            return self.reply(404, {"error": "文件不存在或不是网页文件"})
        try:
            source = target.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return self.reply(500, {"error": "网页文件读取失败"})
        # Portable prompts are resolved from this installation, never the developer's PC.
        template=(Path(__file__).resolve().parent.parent/'客户工作页-模板.html').resolve()
        for placeholder,value in {
            '__CUSTOMER_TEMPLATE_PATH__':str(template),
            '__CUSTOMER_TEMPLATE_URI__':template.as_uri(),
            '__CUSTOMER_SERVICE_URL__':f'http://127.0.0.1:{PORT}',
        }.items():
            source=source.replace(placeholder,escape(value,quote=False))
        register_document(target)
        params = parse_qs(parsed.query)
        external = params.get("external", [""])[0] == "1"
        ticket = params.get("ticket", [""])[0]
        # A full-screen ticket identifies its source view. A file path alone does not.
        managed = HUB.external(target) if external else None
        source_session = SESSIONS.get(managed["source"],{}) if managed and managed["id"] == ticket else {}
        appearance_client = source_session.get("appearanceClientId") if external else params.get("clientId",[None])[0]
        appearance = document_appearance(target,appearance_client) if appearance_client else None
        if appearance:
            def theme_root(match):
                attrs=re.sub(r'\sdata-theme=(?:"[^"]*"|\x27[^\x27]*\x27)',"",match.group(1),flags=re.I)
                return '<html'+attrs+' data-theme="'+appearance["theme"]+'">'
            source=re.sub(r"<html\b([^>]*)>",theme_root,source,count=1,flags=re.I)
        source = re.sub(r'<span class="workpage-title">[^<]*</span>', '', source, count=1)
        source = re.sub(r'<title>AI\s*\u5bf9\u8bb2\u673a\s*·\s*\u63a5\u6536\u7aef</title>', '<title>工作页</title>', source, count=1)
        # Restore the original green palette on old and new delivered pages.
        green = '<style id="workbench-songshi-palette">html[data-theme="songshi"]{--panel-rgb:255,253,248;--ink:#24332f;--muted:#4f5d57;--line:rgba(80,100,90,.22);--panel-edge:rgba(255,255,255,.5);--accent:#2f6d58;--accent-deep:#245e4b;--gold:#c59c58;--bg-a:#cfe8db;--bg-b:#efe0bd}</style>'
        source = re.sub(r'</head\s*>',lambda match:green+match.group(0),source,count=1,flags=re.I)
        # Existing delivered documents load the same current implementation as new ones.
        def current_script(match):
            block = match.group(0)
            if "saveStatus" in block and ("dataset.workbenchId" in block or "openEdge" in block or "saveState" in block or "workbench" in block):
                return '<script src="/workbench.js?v=' + BUILD + '"></script>'
            return block
        source = re.sub(r"<script\b[^>]*>[\s\S]*?</script\s*>", current_script, source, flags=re.I)
        source = re.sub(r'(<span\b[^>]*\bid="saveStatus"[^>]*>)[\s\S]*?(</span>)',
                        lambda match: match[1] + '正在连接…' + match[2], source, count=1)
        injected = ("<script>window.__workbenchPath="
                    + json.dumps(str(target), ensure_ascii=False)
                    + ";window.__workbenchExternal=" + json.dumps(external)
                    + ";window.__workbenchService=" + json.dumps(f"http://127.0.0.1:{PORT}")
                    + ";window.__workbenchTicket=" + json.dumps(ticket)
                    + ";window.__workbenchAppearance=" + json.dumps(appearance,ensure_ascii=False).replace("<","\\u003c") + ";</script>")
        if external:
            source = re.sub(r"(<title>)(.*?)(</title>)", lambda m: m.group(1) + m.group(2) + " · 编辑窗口 " + ticket[:8] + m.group(3), source, count=1, flags=re.I)
        marker = re.search(r"<script\b", source, re.I) or re.search(r"</body\s*>", source, re.I)
        if marker:
            source = source[:marker.start()] + injected + source[marker.start():]
        else:
            source += injected
        return self.reply_file(200, source.encode("utf-8"), "text/html; charset=utf-8")

    def read_json(self, maximum):
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            raise ValueError("请求内容为空")
        if length > maximum:
            raise RequestTooLarge("请求超过 %d MB 上限；请压缩图片或拆分文档后重试" % (maximum // 1_000_000))
        return json.loads(self.rfile.read(length))

    def do_POST(self):
        if not self.allowed():
            return self.reply(403, {"error": "Forbidden"})
        route = urlsplit(self.path).path
        try:
            if route == "/session":
                payload = self.read_json(MAX_WORKPAGE_REQUEST_BYTES)
                document_id = payload.get("documentId")
                if not isinstance(document_id, str):
                    raise ValueError("文档标识无效")
                # 优先用真实路径；内置预览拿不到路径（srcdoc/\view 等）时按正文哈希反查注册表
                target = source = match = current_hash = None
                path_value = payload.get("path")
                if isinstance(path_value, str) and path_value.strip():
                    normalized = path_value.strip()
                    if not re.match(r"^(srcdoc|about:srcdoc|about:blank|[\\/]view([\\/?]|$))",
                                    normalized, re.I):
                        try:
                            target, source, match, current_hash = load_document(normalized, document_id)
                        except (ValueError, OSError):
                            target = None
                if target is None:
                    body_value = payload.get("body")
                    if not isinstance(body_value, str) or not body_value.strip():
                        raise ValueError("找不到原文件；请在当前 Agent 的侧栏通过 /view?file= 加完整路径打开")
                    body_hash = digest(body_value)
                    registry = load_registry()
                    canon = canonical_body(body_value)
                    matches = {}
                    # A body hash is not a file identity: two task outputs can be
                    # identical. Retain every registered path and reject ambiguity.
                    for entry in set(v for v in registry.values() if isinstance(v, str)):
                        if not os.path.isfile(entry):
                            continue
                        try:
                            maybe, maybe_source, maybe_match, maybe_hash = load_document(entry, document_id)
                        except (ValueError, OSError):
                            continue
                        if maybe_hash == body_hash or cached_canonical_body(maybe_hash, maybe_match.group(5)) == canon:
                            matches[str(maybe)] = (maybe, maybe_source, maybe_match, maybe_hash)
                    if len(matches) > 1:
                        raise ValueError("多份原文件正文相同，无法安全确定保存目标；请用 /view?file= 加完整路径打开当前文件")
                    if matches:
                        target, source, match, current_hash = next(iter(matches.values()))
                    if target is None:
                        raise ValueError("尚未登记原文件；请用当前服务的 /view?file= 加完整路径打开，或执行本地服务 Skill 的 --open 登记路径；无需弹出全屏")
                if payload.get("preview") is True:
                    return self.reply(200, {"ok": True, "path": str(target)})
                register_document(target)
                client_id = str(payload.get("clientId", ""))[:100]
                token = HUB.register(target, document_id, client_id,
                                     bool(payload.get("external")), str(payload.get("ticket", "")),
                                     _client_pid(self.client_address[1]), view_id=str(payload.get('viewId', ''))[:100] or None)
                appearance_id = str(payload.get('appearanceId', ''))
                if not payload.get('external') and re.fullmatch(r'[A-Za-z0-9-]{1,100}', appearance_id):
                    SESSIONS[token]['appearanceClientId'] = 'agent-' + appearance_id
                log(f"会话建立：{target.name}")
                ticket=str(payload.get("ticket", ""))
                if payload.get("external") and ticket:
                    with OPEN_LOCK:
                        if not HUB.external(target) and EDGE.adopt(ticket):
                            HUB.adopt_external(token,ticket,match.group(5),current_hash)
                managed = HUB.external(target)
                if managed and managed["pending"]:
                    current_hash = digest(managed["body"])
                    body = managed["body"]
                else:
                    body = match.group(5)
                return self.reply(200, {"ok": True, "session": token, "hash": current_hash,
                                       "name": target.name, "path": str(target), "body": body,
                                       "appearance":document_appearance(target,SESSIONS[token]["appearanceClientId"]),
                                       **HUB.state(token)})

            if route == "/appearance":
                token=self.headers.get("X-Workbench-Session","")
                session=SESSIONS.get(token)
                if not session:return self.reply(403,{"error":"编辑会话已失效，请重新连接"})
                value=set_document_appearance(session["target"],self.read_json(12_000_000),session["appearanceClientId"])
                return self.reply(200,{"ok":True,"appearance":value})

            if route in {"/activate", "/close-edge", "/request-close", "/handoff-fast"}:
                token = self.headers.get("X-Workbench-Session", "")
                session = SESSIONS.get(token)
                if not session:return self.reply(403, {"error": "编辑会话已失效，请重新连接"})
                payload = self.read_json(MAX_WORKPAGE_REQUEST_BYTES if route == "/handoff-fast" else 2_000_000)
                if route == "/activate":
                    client_pid = _client_pid(self.client_address[1])
                    if client_pid:session["pid"] = client_pid
                    origin = session_foreground(session)
                    if origin:HUB.activate(token, origin)
                    return self.reply(200, {"ok": True})
                managed = HUB.external(session["target"])
                if route == "/request-close":
                    if not managed or token not in (managed["source"], managed["token"]):
                        raise ValueError("当前工作页没有可缩回的独立窗口")
                    close_managed_edge(managed["id"])
                    return self.reply(200, {"ok": True})
                if route == "/close-edge":
                    if not managed or managed["token"] != token:
                        raise ValueError("请在独立工作页窗口完成保存后关闭")
                    EDGE.close(managed["id"])
                    return self.reply(200, {"ok": True})
                body = payload.get("body")
                if not isinstance(body,str) or not body.strip() or UNSAFE.search(body):
                    raise ValueError("交接正文无效或含不支持内容")
                expected = str(payload.get("expected", ""))
                if "appearance" in payload:
                    set_document_appearance(session["target"],payload["appearance"],session["appearanceClientId"])
                return self.reply(202, open_handoff(token, body, expected, payload.get("fromHotkey") is True))

            if route in {"/state", "/handoff", "/release"}:
                token = self.headers.get("X-Workbench-Session", "")
                session = SESSIONS.get(token)
                if not session:
                    return self.reply(403, {"error": "编辑会话已失效，请重新连接"})
                payload = self.read_json(2_000_000)
                if route == "/state":
                    managed = HUB.external(session["target"])
                    if managed and managed["pending"]:
                        state = HUB.state(token, bool(payload.get("focused")), payload.get("visible"))
                        appearance=document_appearance(session["target"],session["appearanceClientId"])
                        if appearance and payload.get("appearanceVersion")!=appearance["version"]:state["appearance"]=appearance
                        pending_hash = digest(managed["body"])
                        state.update({"ok": True, "hash": pending_hash})
                        if payload.get("hash") != pending_hash:state["body"] = managed["body"]
                        return self.reply(200, state)
                with SAVE_LOCK:
                    target, source, match, current_hash = load_document(str(session["target"]), session["documentId"])
                    if route == "/state":
                        state = HUB.state(token, bool(payload.get("focused")), payload.get("visible"))
                        appearance=document_appearance(session["target"],session["appearanceClientId"])
                        if appearance and payload.get("appearanceVersion")!=appearance["version"]:state["appearance"]=appearance
                        state.update({"ok": True, "hash": current_hash})
                        if payload.get("hash") != current_hash:
                            state["body"] = match.group(5)
                        return self.reply(200, state)
                    if route == "/release":
                        body = payload.get("body")
                        if isinstance(body, str):
                            if (not body.strip() or UNSAFE.search(body)):
                                raise ValueError("正文含不支持的内容")
                            if digest(body) != current_hash and (not hmac.compare_digest(str(payload.get("expected", "")), current_hash) or not HUB.may_save(token)):
                                HUB.release(token)
                                return self.reply(409, {"saved": False, "error": "关闭前保存发生冲突，草稿仍保留在本机"})
                            new_hash = digest(body)
                            updated = source[:match.start(3)] + new_hash + source[match.end(3):match.start(5)] + body + source[match.end(5):]
                            atomic_write(target, updated)
                            current_hash = new_hash
                        HUB.release(token)
                        return self.reply(200, {"ok": True, "saved": True, "hash": current_hash})
                    if payload.get("expected") != current_hash:
                        return self.reply(409, {"error": "原文件版本已变化，请先核对保存结果"})
                    return self.reply(200, open_handoff(token, match.group(5), current_hash))

            if route == "/open":
                payload = self.read_json(2_000)
                target_value = payload.get("path")
                if not isinstance(target_value, str):
                    raise ValueError("路径无效")
                target = Path(target_value).resolve()
                if target.suffix.lower() not in {".html", ".htm"} or not target.is_file():
                    raise ValueError("文件不存在或不是网页文件")
                register_document(target)
                url = f"http://127.0.0.1:{PORT}/view?" + urlencode({"file": str(target)})
                log(f"工作页已登记：{target.name}")
                return self.reply(200, {"ok": True, "name": target.name, "mode": "sidebar", "url": url})

            if route == "/duck":
                # Compatibility for already-open old clients. Reading a document
                # must never silently change another application's audio session.
                self.read_json(2_000)
                return self.reply(200, {"ok": True, "changed": False})

            if route == "/tts":
                payload = self.read_json(120_000)
                text = str(payload.get("text") or "").strip()
                voice = str(payload.get("voice") or "zh-CN-XiaoxiaoNeural")
                rate = str(payload.get("rate") or "+0%")
                if not text:
                    return self.reply(400, {"error": "文本为空"})
                if not re.fullmatch(r"[A-Za-z0-9-]{1,64}", voice):
                    return self.reply(400, {"error": "音色无效"})
                if not re.fullmatch(r"[+-]\d{1,3}%", rate):
                    return self.reply(400, {"error": "语速无效"})
                if len(text) > 4000:
                    text = text[:4000]
                log(f"tts: 收到 {len(text)} 字")
                data = synth_mp3(text, voice, rate)
                if data is None:
                    log("tts: 合成失败")
                    return self.reply(503, {"error": getattr(_TTS_FAILURE, 'message', '') or "在线语音合成失败；请检查网络或代理后重试"})
                log(f"tts: 合成成功 {len(data)} 字节")
                return self.reply_file(200, data, "audio/mpeg")

            if route != "/save":
                return self.reply(404, {"error": "Not found"})
            token = self.headers.get("X-Workbench-Session", "")
            session = SESSIONS.get(token)
            if not session:
                return self.reply(403, {"saved": False, "error": "编辑会话已失效，请重新打开网页"})
            payload = self.read_json(MAX_WORKPAGE_REQUEST_BYTES)
            body, expected = payload.get("body"), payload.get("expected")
            if not isinstance(body, str) or not body.strip() or not isinstance(expected, str):
                raise ValueError("保存内容格式错误或正文为空")
            if UNSAFE.search(body):
                raise ValueError("正文含不支持的可执行 HTML")

            with SAVE_LOCK:
                target, source, match, current_hash = load_document(str(session["target"]), session["documentId"])
                if session.get("released") and digest(body) == current_hash:
                    return self.reply(200, {"saved": True, "hash": current_hash, "name": target.name})
                if digest(body) == current_hash:
                    return self.reply(200, {"saved": True, "hash": current_hash, "name": target.name})
                if HUB.external(target) and not HUB.may_save(token):
                    return self.reply(409, {"saved": False, "code": "editing_elsewhere",
                                           "error": "当前独立窗口正在编辑，请在该窗口保存"})
                # Reject stale sessions instead of silently overwriting another editor.
                if not hmac.compare_digest(expected, current_hash):
                    return self.reply(409, {"saved": False, "conflict": True, "code": "version_conflict",
                                           "error": "原文件已变化，请核对最新内容后保存",
                                           "hash": current_hash, "body": match.group(5)})
                new_hash = digest(body)
                updated = source[:match.start(3)] + new_hash + source[match.end(3):match.start(5)] + body + source[match.end(5):]
                atomic_write(target, updated)
                session["lastSavedHash"] = new_hash
                if target.read_text(encoding="utf-8") != updated:
                    raise OSError("保存后核验失败")
                session["touched"] = time.time()
                log(f"保存成功：{target.name}，hash={new_hash[:8]}")
                return self.reply(200, {"saved": True, "hash": new_hash, "name": target.name})
        except RequestTooLarge as error:
            return self.reply(413, {"saved": False, "error": str(error)})
        except (OSError, ValueError, TypeError, json.JSONDecodeError) as error:
            detail = str(error)
            try:
                if isinstance(payload, dict) and payload.get("path"):
                    detail = f"{error}｜path={payload.get('path')!r}"
            except Exception:
                pass
            # 内置窗口刚创建时的空白页没有真实路径，不记日志
            raw_path = None
            try:
                raw_path = payload.get("path") if isinstance(payload, dict) else None
            except Exception:
                pass
            if raw_path not in (None, "srcdoc", "about:blank", "about:srcdoc"):
                log(f"请求失败：{detail}")
            return self.reply(503 if isinstance(error, OSError) else 400, {"saved": False, "error": str(error)})


MAIN_PYTHON = os.environ.get('OUTPUT_TTS_PYTHON', sys.executable)


_TTS_CACHE: dict = {}
_TTS_CACHE_ORDER: list = []
_TTS_FAILURE = threading.local()


def synth_mp3(text, voice, rate):
    """用 edge-tts（主环境 Python 子进程）合成 mp3；失败返回 None。带内存缓存。"""
    _TTS_FAILURE.message = ''
    key = (text, voice, rate)
    cached = _TTS_CACHE.get(key)
    if cached is not None:
        return cached
    workbench = Path(__file__).parent
    worker = workbench / "tts_worker.py"
    if not worker.is_file():
        return None
    console_python = Path(MAIN_PYTHON)
    windowless_python = console_python.with_name("pythonw.exe")
    python = str(windowless_python) if windowless_python.is_file() else str(console_python) if console_python.is_file() else "python"
    # Keep the user's existing network/proxy configuration. Forcing NO_PROXY=*
    # made the online voices unreachable on machines that require that proxy.
    env = dict(os.environ)
    try:
        with tempfile.TemporaryDirectory(prefix="tts-") as td:
            base = Path(td)
            text_file = base / "in.txt"
            out_file = base / "out.mp3"
            text_file.write_text(text, encoding="utf-8")
            result = subprocess.run(
                [python, str(worker), "--text-file", str(text_file), "--out", str(out_file),
                 "--voice", voice, "--rate=" + rate],
                timeout=40, capture_output=True, env=env, creationflags=subprocess.CREATE_NO_WINDOW)
            if result.returncode:
                detail = result.stderr.decode('utf-8', errors='replace').strip().splitlines()
                detail = detail[-1][:240] if detail else '语音进程未正常退出'
                _TTS_FAILURE.message = '在线音色不可用：' + detail
                log('tts: worker错误：' + detail)
                return None
            if out_file.is_file() and out_file.stat().st_size > 300:
                data = out_file.read_bytes()
                _TTS_CACHE[key] = data
                _TTS_CACHE_ORDER.append(key)
                while len(_TTS_CACHE_ORDER) > 96:
                    old = _TTS_CACHE_ORDER.pop(0)
                    _TTS_CACHE.pop(old, None)
                return data
            _TTS_FAILURE.message = '在线音色服务没有返回音频，请检查网络或代理'
    except (OSError, subprocess.SubprocessError) as error:
        _TTS_FAILURE.message = '在线音色请求失败：' + type(error).__name__
        log('tts: 请求异常：' + type(error).__name__)
    return None


def acquire_lock():
    handle = LOCK_FILE.open("a+b")
    handle.seek(0, os.SEEK_END)
    if handle.tell() == 0:
        handle.write(b"0")
        handle.flush()
    handle.seek(0)
    try:
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        handle.close()
        return None
    return handle


_HEARTBEAT = 0.0


def _watchdog(sample_seconds=5.0, stall_samples=12):
    """主循环一旦停摆就主动退出，交给看护进程重启。

    判定依据是「连续多次采样心跳都没有推进」，而不是单次时间差。
    电脑休眠/唤醒会让 time.monotonic() 一次跨过很长区间，单次差值判定会把
    刚唤醒的正常服务当成停摆直接杀掉；改为逐次比对心跳是否推进后，
    休眠期间无论跨多久都不会误判，只有主循环真的停摆才会连续 12 次不推进。
    """
    last = _HEARTBEAT
    stuck = 0
    while True:
        time.sleep(sample_seconds)
        current = _HEARTBEAT
        if current == last:
            stuck += 1
            if stuck >= stall_samples:
                log(f"主循环连续 {stuck} 次采样无心跳，主动退出等待重启")
                os._exit(70)
        else:
            stuck = 0
            last = current


def main():
    global PORT, _HEARTBEAT
    lock = acquire_lock()
    if lock is None:
        return 0
    server = None
    last_error = None
    for candidate in range(ARGS.first_port, ARGS.last_port + 1):
        try:
            server = ExclusiveServer(("127.0.0.1", candidate), Handler)
            PORT = candidate
            break
        except OSError as error:
            last_error = error
    if server is None:
        raise OSError(f"工作台端口不可用：{last_error}")
    write_state({"port": PORT, "service": SERVICE_NAME, "instanceId": INSTANCE_ID})
    log(f"全局服务启动：port={PORT}")
    threading.Thread(target=receiver_hotkeys, daemon=True).start()
    _HEARTBEAT = time.monotonic()
    threading.Thread(target=_watchdog, daemon=True, name='workpage-watchdog').start()
    try:
        # 不用 serve_forever：handle_request 每 0.5 秒返回一次，便于刷新心跳。
        while True:
            server.handle_request()
            _HEARTBEAT = time.monotonic()
    except KeyboardInterrupt:
        log("收到中断，服务退出")
    return 0


def toggle_focused_workpage():
    hwnd = foreground_window()
    ticket = EDGE.foreground_ticket(hwnd)
    if ticket:
        close_managed_edge(ticket)
    elif not HUB.open_command(foreground_pid(hwnd), process_ancestors, hwnd):
        HUB.hotkey_error = "无法确认当前工具的侧栏；请先点击当前工作页正文，再按 Alt+W"
        log(HUB.hotkey_error)
    elif HUB.hotkey_error.startswith("无法确认"):
        HUB.hotkey_error = ""


def receiver_hotkeys():
    """Route the system's Alt+W to the foreground window.

    WH_KEYBOARD_LL global low-level hook was removed: it fires synchronously on
    every keystroke system-wide and was the cause of keyboard input lag. Escape
    handling is done inside the workpage itself (page-script.js keydown listener),
    so no keyboard hook is needed here.
    """
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    hotkey_id = 0xA21
    registered = bool(user32.RegisterHotKey(None, hotkey_id, 0x4001, ord("W")))
    if not registered:
        # Alt+W occupied by another program. Page-level Alt+W/Esc still work inside
        # the workpage; no low-level keyboard hook fallback (it caused input lag).
        HUB.hotkey_error = "Alt+W 全局热键被占用；工作页内 Alt+W / Esc 仍可用，或关闭占用程序后重启本地服务"
        log(HUB.hotkey_error)
    else:
        log("Alt+W 全局热键注册成功")
    message = wintypes.MSG()
    try:
        while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
            if registered and message.message == 0x0312 and message.wParam == hotkey_id:
                toggle_focused_workpage()
    finally:
        if registered:
            user32.UnregisterHotKey(None, hotkey_id)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        log(f"启动失败：{error!r}")
        raise
