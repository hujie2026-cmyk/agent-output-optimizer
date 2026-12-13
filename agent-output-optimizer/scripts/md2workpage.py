#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Convert Markdown, DocxXML or ordinary HTML into an editable local page."""
import argparse
import base64
import html
from html.parser import HTMLParser
import os
import re
import sys
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

DEFAULT_SHELL = str(Path(__file__).resolve().with_name('客户工作页-模板.html'))
VIEW_BASE = "http://127.0.0.1:18790/view?file="
MAIN_RE = re.compile(r"(<main\b[^>]*>)(.*?)(</main>)", re.S)
HASH_RE = re.compile(r'data-body-hash="[^"]*"')
TITLE_RE = re.compile(r"<title>.*?</title>", re.S)
ZERO_HASH = "0" * 64


# ---------- 行内 ----------
def esc(t):
    return (t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def inline(t):
    t = esc(t)
    t = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", r'<img alt="\1" src="\2"/>', t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    codes = []

    def _c(m):
        codes.append(m.group(1))
        return "\x00%d\x00" % (len(codes) - 1)

    t = re.sub(r"`([^`]+)`", _c, t)
    t = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", t)
    t = re.sub("\x00(\\d+)\x00",
               lambda m: "<code>%s</code>" % esc(codes[int(m.group(1))]), t)
    return t


# ---------- Markdown -> HTML ----------
BULLET = re.compile(r"^[-*+]\s+(.*)$")
ORDERED = re.compile(r"^\d+[.)]\s+(.*)$")
BLUE_NUM = re.compile(r"^(0[1-9]\d?、?|[1-9]\d?、)\s*(.+)$")
CIRCLED_NUM = re.compile(r"^([①②③④⑤⑥⑦⑧⑨⑩])\s*(.+)$")
B1_OPEN = re.compile(r"^<!--\s*b1:([a-z0-9-]+)\s*-->$")
B1_CLOSE = re.compile(r"^<!--\s*/b1:([a-z0-9-]+)\s*-->$")
B1_TTS_SKIP_ROLES = {"excerpt", "alt-long-titles", "short-title", "alt-short-titles", "short-body", "short-body-and-tags", "tags", "mv-alt-titles", "mv-short-title", "mv-short-body-and-tags"}
HR = re.compile(r"^(-{3,}|\*{3,}|_{3,})$")
HEAD = re.compile(r"^(#{1,6})\s+(.*)$")
SEPROW = re.compile(r"^\|[\s:|-]+\|$")


def _cells(row):
    row = row.strip()
    if row.startswith("|"):
        row = row[1:]
    if row.endswith("|"):
        row = row[:-1]
    return [c.strip() for c in row.split("|")]


def _is_block_start(s):
    if not s:
        return True
    return bool(HEAD.match(s) or HR.match(s) or BULLET.match(s) or ORDERED.match(s)
                or BLUE_NUM.match(s) or CIRCLED_NUM.match(s) or B1_OPEN.match(s) or B1_CLOSE.match(s)
                or s.startswith("```") or s.startswith("|") or s.startswith(">"))


def md_to_html(md):
    lines = (md or "").replace("\r\n", "\n").split("\n")
    out, i, n, sec = [], 0, len(lines), 0
    while i < n:
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        # B1 结构化区块标记
        mo = B1_OPEN.match(s)
        if mo:
            role = mo.group(1)
            skip = ' data-tts-skip="true"' if role in B1_TTS_SKIP_ROLES else ""
            out.append('<section class="b1-block" data-copy-role="%s"%s>' % (role, skip))
            i += 1
            continue
        mc = B1_CLOSE.match(s)
        if mc:
            out.append("</section>")
            i += 1
            continue
        # 代码块
        if s.startswith("```"):
            lang = s[3:].strip()
            buf = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            cls = ' class="language-%s"' % lang if lang else ""
            out.append("<pre><code%s>%s</code></pre>" % (cls, esc("\n".join(buf))))
            continue
        # 分隔线
        if HR.match(s):
            out.append("<hr/>")
            i += 1
            continue
        # 标题
        m = HEAD.match(s)
        if m:
            lv = len(m.group(1))
            txt = inline(m.group(2).strip())
            if lv >= 2:
                sec += 1
                out.append('<h%d id="section-%d">%s</h%d>' % (lv, sec, txt, lv))
            else:
                out.append("<h%d>%s</h%d>" % (lv, txt, lv))
            i += 1
            continue
        # 圆圈数字序号（正文末端步骤与清单）
        mc = CIRCLED_NUM.match(s)
        if mc:
            out.append(
                '<p style="padding-left:1.8em;text-indent:-1.8em;margin:8px 0;">'
                '<strong style="color:#3AAAD8;display:inline-block;width:1.8em;text-indent:0;">%s</strong>%s</p>'
                % (esc(mc.group(1)), inline(mc.group(2).strip()))
            )
            i += 1
            continue
        # 蓝色纯文字序号（小红书长文导览 01/02）
        mb = BLUE_NUM.match(s)
        if mb:
            out.append(
                '<p class="blue-number" style="padding-left:2.2em;text-indent:-2.2em;margin:8px 0;">'
                '<strong style="color:#3AAAD8;display:inline-block;width:2.2em;text-indent:0;">%s</strong>%s</p>'
                % (esc(mb.group(1)), inline(mb.group(2).strip()))
            )
            i += 1
            continue
        # 表格
        if s.startswith("|") and i + 1 < n and SEPROW.match(lines[i + 1].strip()):
            head = _cells(lines[i])
            i += 2
            body = []
            while i < n and lines[i].strip().startswith("|"):
                body.append(_cells(lines[i]))
                i += 1
            th = "".join("<th>%s</th>" % inline(c) for c in head)
            tb = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in r)
                         for r in body)
            out.append("<table><thead><tr>%s</tr></thead><tbody>%s</tbody></table>" % (th, tb))
            continue
        # 引用
        if s.startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append("<blockquote>%s</blockquote>"
                       % "<br/>".join(inline(b) for b in buf))
            continue
        # 列表
        if BULLET.match(s) or ORDERED.match(s):
            ordered = bool(ORDERED.match(s))
            items = []
            while i < n:
                ss = lines[i].strip()
                hit = ORDERED.match(ss) if ordered else BULLET.match(ss)
                if hit:
                    items.append(hit.group(1))
                    i += 1
                    continue
                if not ss and i + 1 < n and (BULLET.match(lines[i + 1].strip())
                                             or ORDERED.match(lines[i + 1].strip())):
                    i += 1
                    continue
                break
            tag = "ol" if ordered else "ul"
            out.append("<%s>%s</%s>" % (tag, "".join("<li>%s</li>" % inline(t) for t in items), tag))
            continue
        # 段落
        buf = []
        while i < n and not _is_block_start(lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        if buf:
            out.append("<p>%s</p>" % "<br/>".join(inline(b) for b in buf))
    return "\n".join(out)


# ---------- 飞书 DocxXML -> HTML ----------
def xml_to_html(xml):
    x = xml or ""
    # callout -> blockquote（保留 emoji）
    x = re.sub(r'<callout\s+emoji="([^"]*)"\s*>(.*?)</callout>',
               lambda m: '<blockquote>%s %s</blockquote>' % (m.group(1), m.group(2)),
               x, flags=re.S)
    x = re.sub(r"<callout\s*>(.*?)</callout>", r"<blockquote>\1</blockquote>", x, flags=re.S)
    # 层级降级：h4+ 压到 h6 上限内（模板只到 h4 有样式，h5/h6 浏览器默认）
    for lv in (7, 8, 9):
        x = re.sub(r"<h%d>(.*?)</h%d>" % (lv, lv), r"<h6>\1</h6>", x, flags=re.S)
    # 给 h2/h3 补 id，供左侧大纲收集
    sec = [0]

    def _add_id(m):
        sec[0] += 1
        return '<h%s id="section-%d">%s</h%s>' % (m.group(1), sec[0], m.group(2), m.group(1))

    x = re.sub(r"<h([23])>(.*?)</h\1>", _add_id, x, flags=re.S)
    return x


# ---------- Existing HTML -> safe workpage body ----------
SAFE_TAGS = {
    "h1", "h2", "h3", "h4", "h5", "h6", "p", "ul", "ol", "li",
    "table", "thead", "tbody", "tfoot", "tr", "th", "td", "blockquote",
    "pre", "code", "strong", "em", "b", "i", "u", "s", "br", "hr",
    "a", "img",
}
VOID_TAGS = {"br", "hr", "img"}
SKIP_TAGS = {"head", "script", "style", "noscript", "template", "iframe",
             "object", "embed", "svg", "canvas", "audio", "video"}
IMAGE_MIMES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
               ".webp": "image/webp", ".gif": "image/gif", ".bmp": "image/bmp"}
MAX_LOCAL_IMAGE_BYTES = 8 * 1024 * 1024


class WorkpageHTMLParser(HTMLParser):
    """Keep readable semantic content, remove active markup and shell styling."""
    def __init__(self, source_path):
        super().__init__(convert_charrefs=True)
        self.source_path = Path(source_path).resolve() if source_path else None
        self.in_body = False
        self.body_seen = False
        self.skip_depth = 0
        self.skip_stack = []
        self.parts = []
        self.image_count = 0
        self.embedded_image_chars = 0

    def _image(self, attrs):
        values = dict(attrs)
        src = (values.get("src") or "").strip()
        if not src:
            return
        if src.startswith("data:image/"):
            if not re.fullmatch(r"data:image/(?:png|jpeg|webp|gif|bmp);base64,[A-Za-z0-9+/=\s]+", src):
                raise ValueError("HTML 含不支持的内嵌图片格式")
            safe_src = src
        elif re.match(r"^[A-Za-z]:[\\/]", src):
            safe_src = self._local_image(Path(src))
        elif urlparse(src).scheme in {"http", "https"}:
            safe_src = src
        elif src.startswith("//"):
            safe_src = "https:" + src
        else:
            if self.source_path is None:
                raise ValueError("HTML 含相对图片，必须提供原 HTML 文件路径")
            parsed = urlparse(src)
            if parsed.scheme == "file":
                if parsed.netloc:
                    local = Path("\\\\" + parsed.netloc + unquote(parsed.path).replace("/", "\\"))
                else:
                    local_path = unquote(parsed.path)
                    if re.match(r"^/[A-Za-z]:/", local_path):
                        local_path = local_path[1:]
                    local = Path(local_path)
            elif parsed.scheme:
                raise ValueError("HTML 含不支持的图片地址：" + parsed.scheme)
            else:
                local = (self.source_path.parent / unquote(parsed.path)).resolve()
            safe_src = self._local_image(local)

        self.embedded_image_chars += len(safe_src) if safe_src.startswith("data:image/") else 0
        if self.embedded_image_chars > 24 * 1024 * 1024:
            raise ValueError("页面内嵌图片总量超过 24 MB；请压缩图片后重试")
        self.image_count += 1
        alt = html.escape(values.get("alt", ""), quote=True)
        self.parts.append('<img src="%s" alt="%s">' % (html.escape(safe_src, quote=True), alt))

    def _local_image(self, local):
        local = local.resolve()
        if self.source_path is not None:
            try:
                local.relative_to(self.source_path.parent)
            except ValueError as error:
                raise ValueError("HTML 图片引用了原文件目录之外的文件，未自动打包：" + str(local)) from error
        if not local.is_file():
            raise ValueError("找不到 HTML 引用的图片：" + str(local))
        mime = IMAGE_MIMES.get(local.suffix.lower())
        if not mime:
            raise ValueError("不支持的图片格式：" + local.suffix)
        if local.stat().st_size > MAX_LOCAL_IMAGE_BYTES:
            raise ValueError("单张本地图片超过 8 MB，未转换：" + local.name)
        encoded = base64.b64encode(local.read_bytes()).decode("ascii")
        return "data:%s;base64,%s" % (mime, encoded)

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in SKIP_TAGS:
            self.skip_stack.append(tag)
            self.skip_depth += 1
            return
        if self.skip_depth:
            return
        if tag == "body":
            self.in_body = True
            self.body_seen = True
            return
        if self.body_seen and not self.in_body:
            return
        if tag == "img":
            self._image(attrs)
        elif tag in SAFE_TAGS:
            if tag == "a":
                href = dict(attrs).get("href", "").strip()
                scheme = urlparse(href).scheme.lower()
                if href and scheme not in {"javascript", "data", "vbscript"}:
                    self.parts.append('<a href="%s">' % html.escape(href, quote=True))
                else:
                    self.parts.append("<a>")
            else:
                self.parts.append("<%s>" % tag)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in SKIP_TAGS and self.skip_stack:
            if tag in self.skip_stack:
                self.skip_stack.pop()
                self.skip_depth = len(self.skip_stack)
            return
        if self.skip_depth:
            return
        if tag == "body":
            self.in_body = False
            return
        if self.body_seen and not self.in_body:
            return
        if tag in SAFE_TAGS and tag not in VOID_TAGS:
            self.parts.append("</%s>" % tag)

    def handle_data(self, data):
        if self.skip_depth or (self.body_seen and not self.in_body):
            return
        self.parts.append(html.escape(data, quote=False))

    def handle_entityref(self, name):
        if not self.skip_depth and not (self.body_seen and not self.in_body):
            self.parts.append("&%s;" % name)

    def handle_charref(self, name):
        if not self.skip_depth and not (self.body_seen and not self.in_body):
            self.parts.append("&#%s;" % name)


def html_to_workpage_body(source, source_path):
    parser = WorkpageHTMLParser(source_path)
    parser.feed(source)
    parser.close()
    body = "\n".join(parser.parts).strip()
    if not body:
        raise ValueError("普通 HTML 没有可转换的正文")
    return body, parser.image_count


# ---------- 套壳 ----------
def inject(shell_path, body_html, title=None, keep_title=False):
    with open(shell_path, "r", encoding="utf-8") as f:
        shell = f.read()
    if not MAIN_RE.search(shell):
        raise SystemExit("壳里找不到 <main ...>...</main>，请检查 --shell 路径：%s" % shell_path)

    def repl(m):
        open_tag = m.group(1)
        if HASH_RE.search(open_tag):
            open_tag = HASH_RE.sub('data-body-hash="%s"' % ZERO_HASH, open_tag)
        else:
            open_tag = open_tag[:-1] + ' data-body-hash="%s">' % ZERO_HASH
        return open_tag + body_html + m.group(3)

    out = MAIN_RE.sub(repl, shell, count=1)

    if title and not keep_title:
        out = TITLE_RE.sub(lambda _: "<title>%s</title>" % esc(title), out, count=1)
    return out


def main():
    ap = argparse.ArgumentParser(description="Markdown/飞书XML/普通HTML -> 可编辑工作页")
    ap.add_argument("src", help="输入的 Markdown、飞书 XML 或已有普通 HTML 文件")
    ap.add_argument("-o", "--out", help="输出 HTML 路径（HTML 转换默认另存为 -工作页.html）")
    ap.add_argument("--from-xml", action="store_true", help="输入是飞书 DocxXML 而非 markdown")
    ap.add_argument("--from-html", action="store_true", help="输入是已有普通 HTML；提取安全正文并套工作页模板")
    ap.add_argument("--title", help="覆盖 <title> 与浏览器标签标题")
    ap.add_argument("--keep-title", action="store_true", help="保留壳自带的 <title>")
    ap.add_argument("--no-open", action="store_true", help="仅生成文件，跳过侧栏地址登记")
    ap.add_argument("--shell", default=DEFAULT_SHELL, help="壳模板路径")
    args = ap.parse_args()

    src = args.src
    if not os.path.isfile(src):
        raise SystemExit("找不到输入文件：%s" % src)
    with open(src, "r", encoding="utf-8") as f:
        raw = f.read()

    if args.from_xml and args.from_html:
        raise SystemExit("--from-xml 与 --from-html 不能同时使用")
    image_count = 0
    if args.from_html:
        if not src.lower().endswith((".html", ".htm")):
            raise SystemExit("--from-html 的输入必须是 .html 或 .htm 文件")
        body, image_count = html_to_workpage_body(raw, src)
    elif args.from_xml:
        body = xml_to_html(raw)
    else:
        body = md_to_html(raw)

    if not args.title:
        m = re.search(r"<h1[^>]*>(.*?)</h1>", body, re.S)
        if m:
            args.title = re.sub(r"<[^>]+>", "", m.group(1)).strip()

    default_out = (os.path.splitext(src)[0] + "-工作页.html") if args.from_html else os.path.splitext(src)[0] + ".html"
    out_path = args.out or default_out
    if os.path.normcase(os.path.abspath(out_path)) == os.path.normcase(os.path.abspath(src)):
        raise SystemExit("输出不能覆盖原文件；请指定另一个输出路径")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    html = inject(args.shell, body, args.title, args.keep_title)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)

    print("已生成：%s" % out_path)
    encoded_url = "%s%s" % (VIEW_BASE, quote(os.path.abspath(out_path), safe=""))
    doc_title = args.title or os.path.splitext(os.path.basename(out_path))[0]
    
    # Register silently. Only the invoking Agent can open its own sidebar.
    side_status = "已跳过登记（--no-open）" if args.no_open else "未连接"
    if not args.no_open:
        try:
            import urllib.request, json
            _req = urllib.request.Request(
                "http://127.0.0.1:18790/open",
                data=json.dumps({"path": os.path.abspath(out_path)}).encode("utf-8"),
                headers={"Content-Type": "application/json"}
            )
            local_http = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with local_http.open(_req, timeout=4) as _r:
                result = json.load(_r)
            if result.get("ok") and result.get("mode") == "sidebar":
                encoded_url = result["url"]
                side_status = "已登记；请由当前 Agent 在右侧浏览器打开下方地址"
            else:
                side_status = "登记失败：工作页未返回工作页地址"
        except (OSError, ValueError, KeyError) as error:
            side_status = f"工作页登记失败：{error}"

    print("  工作页：%s" % side_status)
    print("  可点击交付超链接：👉 [点击在右侧/浏览器打开工作页：%s](%s)" % (doc_title, encoded_url))
    print("  工作页地址：%s" % encoded_url)
    print("  标题：%s" % (args.title or "(沿用壳默认)"))
    print("  体积：%d 字符" % len(html))
    print("  章节：%d 个（h2/h3，左侧大纲自动收集）"
          % len(re.findall(r"<h[23]\b", body)))
    if args.from_html:
        print("  图片：%d 个；脚本、内联事件和原页面样式不会带入工作页" % image_count)


if __name__ == "__main__":
    main()
