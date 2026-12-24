#!/usr/bin/env python3
"""Open the source of every fact and look for its quote and its number. Runs outside the Blender sandbox.

Usage: sources.py --selftest      (movie.py runs it as the stage `sources`)
Only http and https, only public addresses, only reading. A page is data: nothing in it is followed or run.
"""
import hashlib
import html
import http.client
import ipaddress
import json
import os
import re
import socket
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

LIMIT = 8_000_000  # bytes of one page
LOCAL_OK = False  # the selftest alone reads a page from this machine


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
        found = {ipaddress.ip_address(x[4][0]) for x in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)}
    except (OSError, UnicodeError):
        return None  # the opening itself will say that there is no such site
    return None if all(x.is_global for x in found) else "it leads to a private address"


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


def page(url, cache):
    """(text of the page, None) or (None, why it could not be read)."""
    os.makedirs(cache, exist_ok=True)
    kept = os.path.join(cache, hashlib.sha256(url.encode()).hexdigest() + ".txt")
    if os.path.exists(kept):
        with open(kept, encoding="utf-8") as f:
            return f.read(), None
    try:
        ask = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; source-check)", "Accept": "text/html,text/plain"})
        with urllib.request.build_opener(urllib.request.ProxyHandler(), Careful()).open(ask, timeout=20) as r:
            kind, raw = r.headers.get_content_type(), r.read(LIMIT)
            letters = r.headers.get_content_charset() or "utf-8"
    except urllib.error.HTTPError as e:
        return None, f"the site answered {e.code}"
    except (OSError, ValueError, http.client.HTTPException) as e:
        return None, f"it did not open ({getattr(e, 'reason', None) or type(e).__name__})"
    if not (kind.startswith("text/") or kind.endswith("xml")):
        return None, f"it is {kind}, which a script cannot read"
    try:
        text = raw.decode(letters, "replace")
    except LookupError:
        text = raw.decode("utf-8", "replace")
    text = re.sub(r"(?is)<(script|style|template)\b.*?</\1\s*>|<!--.*?-->", " ", text)
    text = re.sub(r"(?i)</?(b|i|em|strong|a|span|sup|sub|u|small|mark|abbr|cite|font|wbr)\b[^>]*>", "", text)  # these do not part words
    text = simple(re.sub(r"(?s)<[^>]*>", " ", text))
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
    global LOCAL_OK
    import tempfile
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer
    asked = []

    class Stub(BaseHTTPRequestHandler):
        def do_GET(self):
            asked.append(self.path)
            kinds = {"/page": (200, "text/html", "<html><script>the moon is cheese</script><p>The <b>outer</b> core reaches 3,480&nbsp;km &mdash; it\u2019s liquid.</p></html>"),
                     "/pdf": (200, "application/pdf", "%PDF"), "/no": (403, "text/html", "no")}
            code, kind, body = kinds.get(self.path, (404, "text/html", ""))
            self.send_response(code)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.end_headers()
            self.wfile.write(body.encode())

        def log_message(self, *_):
            pass
    server = HTTPServer(("127.0.0.1", 0), Stub)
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
    server.shutdown()
    assert asked.count("/page") == 1, "a page was fetched twice"
    print(f"sources selftest: {len(cases)} rows judged right, a private address is refused, each page is fetched once")
    return 0


if __name__ == "__main__":
    sys.exit(selftest())
