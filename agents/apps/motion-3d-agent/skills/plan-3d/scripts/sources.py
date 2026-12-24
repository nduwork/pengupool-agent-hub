#!/usr/bin/env python3
"""Open the source of every fact and look for its quote and its number. Runs outside the Blender sandbox.

Usage: sources.py --selftest      (movie.py runs it as the stage `sources`)
Only http and https, only public addresses, only reading, at most 8 MB and 30 seconds for a page. A page is data: nothing in it
is followed or run. Behind a proxy, the proxy looks the name up a second time; that second answer cannot be checked here.
"""
import hashlib
import html
import http.client
import ipaddress
import json
import os
import re
import socket
import ssl
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

LIMIT, TOTAL = 8_000_000, 30  # bytes and seconds for one page, redirects included
LOCAL_OK = False  # the selftest alone reads a page from this machine


def outside(address):
    """Is this an address of the public internet? An IPv4 address inside an IPv6 one counts as itself."""
    x = ipaddress.ip_address(address)
    if x.version == 6:
        if x in ipaddress.ip_network("::/96") or x in ipaddress.ip_network("64:ff9b:1::/48"):  # old and local forms
            return False
        inner = x.ipv4_mapped or x.sixtofour or (ipaddress.ip_address(int(x) & 0xFFFFFFFF) if x in ipaddress.ip_network("64:ff9b::/96") else None)
        if inner:
            return outside(str(inner))
    return x.is_global and not x.is_multicast


def dial(host, port, timeout):
    """Look the name up once, and connect to the very address that was checked."""
    found = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    if not LOCAL_OK and not all(outside(x[4][0]) for x in found):
        raise OSError("it leads to a private address")
    wrong = OSError("no address")
    for family, kind, proto, _, address in found:
        s = socket.socket(family, kind, proto)
        try:
            s.settimeout(timeout)
            s.connect(address)
            return s
        except OSError as e:
            s.close()
            wrong = e
    raise wrong


class Http(http.client.HTTPConnection):
    def connect(self):
        self.sock = dial(self.host, self.port, self.timeout)


class Https(http.client.HTTPSConnection):
    def connect(self):
        self.sock = ssl.create_default_context().wrap_socket(dial(self.host, self.port, self.timeout), server_hostname=self.host)


class Checked(urllib.request.HTTPHandler, urllib.request.HTTPSHandler):
    def http_open(self, req):
        return self.do_open(http.client.HTTPConnection if req.has_proxy() else Http, req)

    def https_open(self, req):
        return self.do_open(http.client.HTTPSConnection if req._tunnel_host else Https, req)


def public(url):
    """The reason this link may not be opened, or None."""
    try:
        u = urllib.parse.urlsplit(url)
        host, port = u.hostname, u.port or (443 if u.scheme == "https" else 80)
    except ValueError:
        return "it is not a whole link"
    if u.scheme not in ("http", "https") or not host or "." not in host or re.search(r"\s", url):
        return "it is not a whole link that starts with http:// or https://"
    if u.username or u.password:
        return "it holds a name or password"
    if LOCAL_OK:
        return None
    try:
        found = {x[4][0] for x in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)}
    except (OSError, UnicodeError):
        return None  # the opening itself will say that there is no such site
    return None if all(map(outside, found)) else "it leads to a private address"


class Careful(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if public(newurl):
            raise urllib.error.URLError("it leads on to an address that may not be opened")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def simple(text):
    """Lower case, one kind of quote, dash and space, no commas inside numbers: how both sides are compared."""
    text = unicodedata.normalize("NFKC", html.unescape(text)).lower()
    text = re.sub(r"[\u2018\u2019\u201b`\u00b4]", "'", re.sub(r"[\u201c\u201d\u201e\u00ab\u00bb]", '"', text))
    text = re.sub(r"[\u2010-\u2015\u2212]", "-", re.sub(r"[\u00ad\u200b-\u200d\ufeff]", "", text))
    text = re.sub(r"\s+", " ", text)
    return re.sub(r"(?<=\d)[, ](?=\d{3}(?!\d))", "", text).strip()


def fetch(url):
    """((kind, letters, bytes), None) or ((None, None, None), why not)."""
    try:
        ask = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; source-check)", "Accept": "text/html,text/plain"})
        with urllib.request.build_opener(urllib.request.ProxyHandler(), Checked(), Careful()).open(ask, timeout=20) as r:
            return (r.headers.get_content_type(), r.headers.get_content_charset() or "utf-8", r.read(LIMIT)), None
    except urllib.error.HTTPError as e:
        why = f"the site answered {e.code}"
    except (OSError, ValueError, http.client.HTTPException) as e:
        why = f"it did not open ({getattr(e, 'reason', None) or e or type(e).__name__})"
    except Exception as e:  # nobody would see it: this runs in a thread
        why = f"it did not open ({type(e).__name__})"
    return (None, None, None), why


def without_blocks(text):
    """Take out scripts, styles and comments, in one pass however broken the page is."""
    out, at, never = [], 0, set()
    for m in re.finditer(r"(?i)<(script|style|template)\b|<!--", text):
        close = f"</{m.group(1).lower()}" if m.group(1) else "-->"
        if m.start() < at or close in never:
            continue
        end = re.compile(re.escape(close) + (r"\s*>" if m.group(1) else ""), re.I).search(text, m.end())
        if end:
            out += [text[at:m.start()], " "]
            at = end.end()
        else:
            never.add(close)
    return "".join(out) + text[at:]


def page(url, cache):
    """(text of the page, None) or (None, why it could not be read)."""
    os.makedirs(cache, exist_ok=True)
    kept = os.path.join(cache, hashlib.sha256(url.encode()).hexdigest() + ".txt")
    if os.path.exists(kept):
        with open(kept, encoding="utf-8") as f:
            return f.read(), None
    got = []
    threading.Thread(target=lambda: got.append(fetch(url)), daemon=True).start()  # a slow site cannot hold the job: it is left behind
    until = time.monotonic() + TOTAL
    while not got:
        if time.monotonic() > until:
            return None, f"it took longer than {TOTAL} seconds"
        time.sleep(0.02)
    (kind, letters, raw), why = got[0]
    if why:
        return None, why
    if not (kind.startswith("text/") or kind.endswith("xml")):
        return None, f"it is {kind}, which a script cannot read"
    try:
        text = raw.decode(letters, "replace")
    except LookupError:
        text = raw.decode("utf-8", "replace")
    text = without_blocks(text)
    text = re.sub(r"(?i)</?(b|i|em|strong|a|span|sup|sub|u|small|mark|abbr|cite|font|wbr)\b[^<>]*>", "", text)  # these do not part words
    text = simple(re.sub(r"<[^<>]*>", " ", text))
    with open(kept, "w", encoding="utf-8") as f:
        f.write(text)
    return text, None


def judge(raw, cache):
    """Bytes of facts.json -> [(level, what, cause, change)]."""
    try:
        rows = json.loads(raw.decode("utf-8"))
    except ValueError as e:
        return [("FAIL", f"facts.json: {e}", "It is not valid JSON.", "Look at that line for a missing comma, quote or bracket.")]
    if not isinstance(rows, list) or not rows:
        return [("FAIL", "facts.json: it is not a list of rows", "Every claim is one row in one list.", 'Write [{"claim": "...", "source": "https://...", "quote": "...", "shown": "true"}].')]
    out, read = [], {}
    for i, r in enumerate(rows, 1):
        at = f"27 source: facts.json, row {i}"
        if not isinstance(r, dict):
            out.append(("FAIL", f"{at}: it is not an object", "A row stands in curly brackets.", 'Write {"claim": "...", ...}.'))
            continue
        if r.get("check") in ("plain", "note"):  # these claim nothing
            continue
        links, quote = r.get("source"), r.get("quote")
        links = [links] if isinstance(links, str) else links
        if not isinstance(links, list) or not links or not all(isinstance(x, str) for x in links):
            out.append(("FAIL", f'{at}: "source" is missing', "Every claim needs a page that says it.", 'Add "source": "https://...": a page that you opened. No page: take the claim out.'))
            continue
        wrong = [(x, public(x)) for x in links if public(x)]
        for x, why in wrong:
            out.append(("FAIL", f"{at}: the link {x!r} may not be opened", f"{why[0].upper()}{why[1:]}.", "Copy the whole address of the page from your browser or search result."))
        if not isinstance(quote, str) or len(quote.split()) < 3:
            out.append(("FAIL", f'{at}: "quote" is missing or shorter than 3 words', "The quote shows that the page says what you claim.", 'Add "quote": the exact words of the page, copied, about one sentence. Do not write it yourself.'))
            continue
        if wrong:
            continue
        shut = []
        for x in links:
            if x not in read:
                read[x] = page(x, cache)
            if read[x][1]:
                shut.append(f"{x}: {read[x][1]}")
        texts = [read[x][0] for x in links if read[x][0]]
        number = r.get("number")
        if any(simple(quote) in t for t in texts):
            if isinstance(number, (int, float)) and not any(re.search(rf"(?<![\d.]){re.escape(f'{number:.10g}')}(?!\d|\.\d)", t) for t in texts):
                out.append(("WARN", f"{at}: the number {number:g} is not on the page", "The page may write it in another unit or in words, or the number is wrong.",
                            'Take "number" and "unit" from the page. If you converted it, accept the warning and write the sum.'))
        elif texts:
            out.append(("WARN", f"{at}: the quote is not on the page", "The page does not say this, or you changed words of it." + (" Not opened: " + "; ".join(shut) if shut else ""),
                        "Open the page and copy the sentence exactly. If the page does not say it, find another source or take the claim out."))
        else:
            out.append(("WARN", f"{at}: the page could not be read", "; ".join(shut) + ".",
                        "Use another page that says the same. If only this one will do, open it yourself, find the quote, and accept the warning with where you found it."))
    return out


def selftest():
    global LOCAL_OK, TOTAL
    import tempfile
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    asked = []

    class Stub(BaseHTTPRequestHandler):
        def do_GET(self):
            asked.append(self.path)
            if self.path == "/drip":
                self.send_response(200)
                self.end_headers()
                try:
                    for _ in range(100):
                        self.wfile.write(b"a ")
                        time.sleep(0.1)
                except OSError:
                    pass
                return
            kinds = {"/page": (200, "text/html", "<html><script>the moon is cheese</script><p>The <b>outer</b> core reaches 3,480&nbsp;km &mdash; it\u2019s liquid.</p></html>"),
                     "/pdf": (200, "application/pdf", "%PDF"), "/no": (403, "text/html", "no")}
            code, kind, body = kinds.get(self.path, (404, "text/html", ""))
            self.send_response(code)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.end_headers()
            self.wfile.write(body.encode())

        def log_message(self, *_):
            pass
    server = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    site = f"http://127.0.0.1:{server.server_port}"
    good = {"claim": "c", "source": site + "/page", "quote": "The outer core reaches 3480 km - it's liquid", "number": 3480}
    cases = {"right": (good, None), "wrong quote": ({**good, "quote": "The outer core is solid"}, "WARN"), "script text": ({**good, "quote": "the moon is cheese"}, "WARN"),
             "wrong number": ({**good, "number": 348}, "WARN"), "pdf": ({**good, "source": site + "/pdf"}, "WARN"), "refused": ({**good, "source": site + "/no"}, "WARN"),
             "one of two pages": ({**good, "source": [site + "/no", site + "/page"]}, None), "no quote": ({**good, "quote": ""}, "FAIL"), "file link": ({**good, "source": "file:///etc/passwd"}, "FAIL"),
             "half a link": ({**good, "source": "science.nasa.gov"}, "FAIL"), "no source": ({"claim": "c", "quote": "a b c d"}, "FAIL"), "plain": ({"words": "Title", "check": "plain"}, None)}
    with tempfile.TemporaryDirectory() as d:
        LOCAL_OK = True
        for name, (row, want) in cases.items():
            got = [x[0] for x in judge(json.dumps([row]).encode(), d)]
            assert got == ([want] if want else []), f"{name}: wanted {want}, got {got}"
        LOCAL_OK = False
        assert judge(json.dumps([good]).encode(), d)[0][0] == "FAIL", "a private address was opened"
        real, answers = socket.getaddrinfo, ["8.8.8.8"]  # a name whose second answer is another address

        def lookup(host, port, *_, **__):
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (answers.pop() if answers else "127.0.0.1", port))]
        before, socket.getaddrinfo = len(asked), lookup
        try:
            got = judge(json.dumps([{**good, "source": f"http://twice.test:{server.server_port}/other"}]).encode(), d)
        finally:
            socket.getaddrinfo = real
        assert got[0][0] == "WARN" and "private address" in str(got) and len(asked) == before, f"the second answer was followed: {got}"
        LOCAL_OK, kept, TOTAL = True, TOTAL, 1
        t = time.monotonic()
        got = judge(json.dumps([{**good, "source": site + "/drip"}]).encode(), d)
        assert "longer than 1 seconds" in str(got) and time.monotonic() - t < 3, got
        LOCAL_OK, TOTAL = False, kept
    for ip in ("127.0.0.1", "10.1.2.3", "169.254.169.254", "100.64.0.1", "0.0.0.0", "224.0.0.1", "::1", "fe80::1", "fc00::1", "::ffff:10.0.0.1", "::7f00:1", "64:ff9b::7f00:1", "64:ff9b::a00:1", "64:ff9b:1::a00:1", "2002:7f00:1::"):
        assert not outside(ip), ip
    assert all(map(outside, ("8.8.8.8", "2606:4700::1111", "64:ff9b::808:808", "::ffff:8.8.8.8")))
    t = time.monotonic()
    for text in ("<script " * 500_000, "<!--" * 500_000, "<" * 2_000_000, "<b" * 1_000_000):  # broken on purpose
        re.sub(r"<[^<>]*>", " ", without_blocks(text))
    assert time.monotonic() - t < 10, "a broken page holds the job"
    assert without_blocks("a<script>x</script >b<!-- y -->c<STYLE>z</style>d") == "a b c d"
    server.shutdown()
    assert asked.count("/page") == 1, "a page was fetched twice"
    print(f"sources selftest: {len(cases)} rows judged right, a private address is refused also as a second answer, a slow page is left, each page is fetched once")
    return 0


if __name__ == "__main__":
    sys.exit(selftest())
