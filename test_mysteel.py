# -*- coding: utf-8 -*-
"""
mysteel 工业气体频道连通性测试

用途：验证 GitHub Actions（海外 IP）能否正常抓取 mysteel 工业气体页，
并判断价格区块能否解析。仅供测试，不写入 data.json。

退出码：
  0 = 抓取成功且解析成功
  2 = 网络/HTTP 失败（被拦、超时、DNS 等）
  3 = 页面可访问但解析失败（结构变化或内容缺失）
"""

import gzip
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

URL = "https://www.mysteel.com/oilchem/gyqt/"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9",
    "Connection": "close",
}

TARGETS = ["液氧", "液氮", "液氩", "二氧化碳"]


def fetch():
    """返回 dict：status/bytes/encoding/html/elapsed，失败时含 error/body。"""
    req = Request(URL, headers=HEADERS)
    started = time.time()
    try:
        resp = urlopen(req, timeout=25)
        raw = resp.read()
        encoding = resp.headers.get("Content-Encoding", "") or ""
        if "gzip" in encoding.lower():
            raw = gzip.decompress(raw)
        return {
            "status": getattr(resp, "status", 200),
            "bytes": len(raw),
            "encoding": encoding,
            "html": raw.decode("utf-8", errors="replace"),
            "elapsed": round(time.time() - started, 2),
        }
    except HTTPError as e:
        body = e.read()[:400].decode("utf-8", errors="replace")
        return {
            "status": e.code,
            "error": "HTTPError",
            "body": body,
            "elapsed": round(time.time() - started, 2),
        }
    except URLError as e:
        return {
            "status": None,
            "error": "URLError",
            "body": str(e.reason),
            "elapsed": round(time.time() - started, 2),
        }
    except Exception as e:  # 超时、SSL、连接重置等
        return {
            "status": None,
            "error": type(e).__name__,
            "body": str(e),
            "elapsed": round(time.time() - started, 2),
        }


def parse_prices(html):
    """从“工业气体主流产品市场价格”区块解析各品种价格。"""
    idx = html.find("主流产品市场价格")
    if idx < 0:
        return {}
    seg = html[idx: idx + 8000]
    text = re.sub(r"<[^>]+>", " ", seg)
    text = text.replace("&nbsp;", " ")
    text = re.sub(r"\s+", " ", text)

    out = {}
    for name in TARGETS:
        # 形如：液氧-河北 375 0 0.00%
        m = re.search(
            name + r"-([\u4e00-\u9fa5]{1,6})\s+([\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)%",
            text,
        )
        if m:
            out[name] = {
                "region": m.group(1),
                "price": float(m.group(2)),
                "change": float(m.group(3)),
                "pct": float(m.group(4)),
            }
    return out


def main():
    print("=" * 60)
    print("mysteel 工业气体连通性测试")
    print("URL:", URL)
    print("=" * 60)

    r = fetch()
    print("status:", r.get("status"))
    print("elapsed:", r.get("elapsed"), "s")
    if "error" in r:
        print("error:", r["error"])
        print("detail:", (r.get("body") or "")[:400])
        print("RESULT: NETWORK_FAIL")
        sys.exit(2)

    print("bytes:", r["bytes"], "content-encoding:", r["encoding"] or "(none)")
    html = r["html"]
    print("has_block:", "主流产品市场价格" in html)
    print("has_liquid_o2:", "液氧" in html, "has_liquid_n2:", "液氮" in html)

    prices = parse_prices(html)
    if prices:
        for name, v in prices.items():
            print(
                "parsed %s: %s %s 元/吨 (change=%s, pct=%s%%)"
                % (name, v["region"], v["price"], v["change"], v["pct"])
            )
        print("RESULT: OK")
        sys.exit(0)

    print("RESULT: PAGE_OK_BUT_PARSE_FAILED")
    if "主流产品市场价格" in html:
        idx = html.find("主流产品市场价格")
        snippet = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html[idx: idx + 600]))
        print("snippet:", snippet[:400])
    else:
        print("head:", re.sub(r"\s+", " ", html[:300]))
    sys.exit(3)


if __name__ == "__main__":
    main()