# -*- coding: utf-8 -*-
"""
Taihua New Materials Price Board - Price Fetcher
Data source: 100ppi.com (vane + subsite)
Output: data.json (consumed by index.html)

Auto-fetched products (13/13):
  Vane:       benzene(120), cyclohexanone(742), nitric-acid(723), adipic-acid(837),
              hydrogen-peroxide(758), ammonium-sulfate(741), sulfuric-acid(236),
              sulfur(427), ammonia(965), cyclohexane(1364)
  Subsite:    CPL(cpl.100ppi.com), PA6(pa6.100ppi.com)

Removed (no data source on 100ppi.com):
  nicotine, raw-coal, fuel-coal, cyclohexanol, hydrogen, natural-gas
"""

import hashlib
import hmac
import json
import os
import re
import signal
import sys
import time
from datetime import datetime, timedelta, timezone
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError


# ==================== Global Timeout ====================
def _timeout_handler(signum, frame):
    print("\n[FATAL] Script exceeded 8 minutes, force exiting")
    sys.exit(1)


try:
    signal.signal(signal.SIGALRM, _timeout_handler)
    signal.alarm(480)  # 8 minutes max
except (AttributeError, ValueError):
    pass  # Windows does not support SIGALRM

# ==================== AI Analysis (Qianfan v2 API) ====================


def generate_ai_analysis(prices, existing_data):
    """Call Qianfan v2 LLM API via OpenAI-compatible endpoint using API Key (Bearer token).
    Falls back to local rule-based analysis if API is unavailable."""
    try:
        api_key = os.environ.get("QIANFAN_API_KEY", "")

        if not api_key:
            print("  [AI] No QIANFAN_API_KEY found, using local fallback")
            return generate_local_ai_analysis(prices, existing_data)

        # Build prompt from price data
        prompt = build_ai_prompt(prices, existing_data)

        # Call Qianfan v2 OpenAI-compatible chat completions endpoint
        chat_url = "https://qianfan.baidubce.com/v2/chat/completions"
        payload = json.dumps(
            {
                "model": "ernie-4.0-8k-latest",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.7,
                "max_tokens": 2000,
            }
        )
        chat_req = Request(chat_url, data=payload.encode("utf-8"), method="POST")
        chat_req.add_header("Content-Type", "application/json")
        chat_req.add_header("Authorization", "Bearer " + api_key)

        with urlopen(chat_req, timeout=30) as resp:
            result = json.loads(resp.read().decode("utf-8"))

        ai_text = ""
        if "choices" in result and len(result["choices"]) > 0:
            ai_text = result["choices"][0].get("message", {}).get("content", "")
        elif "result" in result:
            ai_text = result["result"]

        if not ai_text:
            print("  [AI] Empty response, using local fallback")
            return generate_local_ai_analysis(prices, existing_data)

        # Parse AI text into structured sections
        analysis = parse_ai_response(ai_text, prices)
        analysis["generatedAt"] = datetime.now().strftime("%Y-%m-%d %H:%M")
        analysis["source"] = "qianfan-v2-ernie-4.0"
        print("  [AI] Cloud analysis generated successfully")
        return analysis

    except Exception as e:
        print("  [AI] API call failed: %s, using local fallback" % str(e))
        return generate_local_ai_analysis(prices, existing_data)


def build_ai_prompt(prices, existing_data):
    """Build a detailed prompt for the LLM based on current price data."""
    lines = []
    lines.append("你是化工行业市场分析师，请根据以下化工产品价格数据进行专业分析。")
    lines.append("\n=== 当日价格数据 ===")
    for name, info in sorted(prices.items()):
        price = info.get("price", "?")
        change = info.get("change", 0)
        change_pct = info.get("changePct", 0)
        week_pct = info.get("weekPct", 0)
        trend = info.get("trend", "flat")
        unit = info.get("unit", "")
        lines.append(
            "- %s: %s%s (日涨跌%s, %s%%, 周涨跌%s%%, 趋势%s)"
            % (name, price, unit, change, change_pct, week_pct, trend)
        )

    # Add profit line info
    profit_lines = existing_data.get("profitLines", [])
    if profit_lines:
        lines.append("\n=== 产品线利润情况 ===")
        for pl in profit_lines:
            product_price = pl.get("productPrice", "?")
            threshold = pl.get("threshold", "?")
            raws = pl.get("rawMaterials", [])
            raw_str = ", ".join(
                ["%s(%s)" % (r.get("label", ""), r.get("price", "?")) for r in raws]
            )
            lines.append(
                "- %s: 售价%s, 预警阈值%s, 原料[%s]"
                % (pl["name"], product_price, threshold, raw_str)
            )

    lines.append("\n=== 请按以下格式输出分析（每节用【】标记标题）===")
    lines.append("【市场总览】概括当日市场整体涨跌情况，指出领涨领跌品种")
    lines.append("【原料成本预警】分析原料价格变动对下游成本的影响，指出需要关注的风险")
    lines.append("【产品行情预警】分析产品价格走势，指出机会和风险品种")
    lines.append("【利润分析】基于售价和原料成本，分析各产品线盈利状况，指出亏损风险")
    lines.append("【采购建议】给出原料采购策略建议")
    lines.append("【排产建议】给出生产优先级和排产建议")
    lines.append("\n注意：每节内容控制在3-5句话，专业简洁，数据要引用具体数值。")

    return "\n".join(lines)


def parse_ai_response(text, prices):
    """Parse LLM text response into structured sections for frontend."""
    section_map = {
        "市场总览": "market",
        "原料成本": "raw",
        "产品行情": "prod",
        "利润分析": "profit",
        "采购": "buy",
        "排产": "advice",
    }
    sections = []
    # Split by 【】 markers
    parts = re.split(r"【(.+?)】", text)
    # parts[0] is preamble, then alternating title/content
    for i in range(1, len(parts) - 1, 2):
        title = parts[i].strip()
        body = parts[i + 1].strip() if i + 1 < len(parts) else ""
        # Match to section class
        cls = "market"
        for key, val in section_map.items():
            if key in title:
                cls = val
                break
        # Convert paragraphs to <p> tags
        body_html = "".join(
            ["<p>" + para.strip() + "</p>" for para in body.split("\n") if para.strip()]
        )
        sections.append({"cls": cls, "title": title, "body": body_html})

    # If parsing failed, put entire text in one section
    if not sections:
        body_html = "".join(
            ["<p>" + para.strip() + "</p>" for para in text.split("\n") if para.strip()]
        )
        sections.append({"cls": "market", "title": "AI市场分析", "body": body_html})

    # Build metrics from price data
    metrics = build_ai_metrics(prices)
    if metrics:
        last_section = sections[-1]
        last_section["metrics"] = metrics

    return {"sections": sections}


def build_ai_metrics(prices):
    """Build core metric cards from price data."""
    metrics = []
    # Find highest and lowest change
    sorted_by_pct = sorted(prices.items(), key=lambda x: x[1].get("changePct", 0))
    if sorted_by_pct:
        highest = sorted_by_pct[-1]
        metrics.append(
            {
                "value": "+" + str(highest[1].get("changePct", 0)) + "%",
                "label": "涨幅最高(" + highest[0] + ")",
                "cls": "profit-text",
                "color": "var(--c-up)",
            }
        )
        lowest = sorted_by_pct[0]
        metrics.append(
            {
                "value": str(lowest[1].get("changePct", 0)) + "%",
                "label": "跌幅最大(" + lowest[0] + ")",
                "cls": "loss-text",
                "color": "var(--c-down)",
            }
        )
    # Count up/down/flat
    up_cnt = sum(1 for p in prices.values() if p.get("changePct", 0) > 0)
    down_cnt = sum(1 for p in prices.values() if p.get("changePct", 0) < 0)
    flat_cnt = len(prices) - up_cnt - down_cnt
    metrics.append(
        {
            "value": str(up_cnt) + "/" + str(down_cnt) + "/" + str(flat_cnt),
            "label": "涨/跌/平",
            "cls": "",
            "color": "var(--c-primary)",
        }
    )
    return metrics


def generate_local_ai_analysis(prices, existing_data):
    """Generate analysis using local rules (fallback when API unavailable)."""
    # This is the existing local logic - return a minimal structure
    # The frontend already has full local rule-based rendering as fallback
    # So we return None to signal "use frontend local rendering"
    return None


# ==================== Config ====================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_FILE = os.path.join(SCRIPT_DIR, "data.json")
HISTORY_FILE = os.path.join(SCRIPT_DIR, "price_history.json")
HISTORY_MAX_DAYS = 90  # 保留最近 90 天历史

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9",
}

MOBILE_HEADERS = {
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) "
    "Version/16.0 Mobile/15E148 Safari/604.1",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9",
}

MOBILE_VANE_NAMES = {
    120: "\u7eaf\u82ef",
    742: "\u73af\u5df1\u916e",
    723: "\u785d\u9178",
    837: "\u5df1\u4e8c\u9178",
    758: "\u53cc\u6c27\u6c34",
    741: "\u786b\u94f5",
    236: "\u786b\u9178",
    427: "\u786b\u78fa",
    965: "\u6db2\u6c28",
    1364: "\u73af\u5df1\u70f7",
}

# Vane sources (stable URL)
VANE_SOURCES = {
    "\u7eaf\u82ef": {"url": "https://www.100ppi.com/vane/detail-120.html", "vid": 120},
    "\u73af\u5df1\u916e": {
        "url": "https://www.100ppi.com/vane/detail-742.html",
        "vid": 742,
    },
    "\u785d\u9178": {"url": "https://www.100ppi.com/vane/detail-723.html", "vid": 723},
    "\u5df1\u4e8c\u9178": {
        "url": "https://www.100ppi.com/vane/detail-837.html",
        "vid": 837,
    },
    "\u53cc\u6c27\u6c34": {
        "url": "https://www.100ppi.com/vane/detail-758.html",
        "vid": 758,
    },
    "\u786b\u94f5": {"url": "https://www.100ppi.com/vane/detail-741.html", "vid": 741},
    "\u785d\u9178\u94f5": {"url": "https://www.100ppi.com/vane/detail-967.html", "vid": 967},
    "\u786b\u9178": {"url": "https://www.100ppi.com/vane/detail-236.html", "vid": 236},
    "\u786b\u78fa": {"url": "https://www.100ppi.com/vane/detail-427.html", "vid": 427},
    "\u52a8\u529b\u7164": {
        "url": "https://www.100ppi.com/vane/detail-369.html",
        "vid": 369,
    },
    # 60% 稀硝酸：100ppi 仅有浓硝酸基准价（vid=723），按浓度折算 60/98
    "60%\u785d\u9178": {
        "url": "https://www.100ppi.com/vane/detail-723.html",
        "vid": 723,
        "scale": 60.0 / 98.0,
        "proxy_for": "\u785d\u9178",
    },
    "\u6db2\u6c28": {"url": "https://www.100ppi.com/vane/detail-965.html", "vid": 965},
    "\u73af\u5df1\u70f7": {
        "url": "https://www.100ppi.com/vane/detail-1364.html",
        "vid": 1364,
    },
    # proxy: synthetic ammonia uses liquid ammonia data
    "\u5408\u6210\u6c28": {
        "url": "https://www.100ppi.com/vane/detail-965.html",
        "vid": 965,
        "proxy_for": "\u6db2\u6c28",
    },
}

# Subsite sources (stable URL)
SUBSITE_SOURCES = {
    "\u5df1\u5185\u9170\u80fa": {
        "url": "https://cpl.100ppi.com/",
        "keyword": "\u5df1\u5185\u9170\u80fa",
        "ppid": 1249,
    },
    "\u5c3c\u9f996\u5207\u7247": {
        "url": "https://pa6.100ppi.com/",
        "keyword": "PA6",
        "ppid": 102,
    },
}

# Product metadata
PRODUCT_META = {
    "\u5df1\u5185\u9170\u80fa": {
        "formula": "C6H11NO",
        "unit": "\u5143/\u5428",
        "tag": "product",
    },
    "\u5df1\u4e8c\u9178": {
        "formula": "C6H10O4",
        "unit": "\u5143/\u5428",
        "tag": "product",
    },
    "\u5c3c\u9f996\u5207\u7247": {
        "formula": "(C6H11NO)n",
        "unit": "\u5143/\u5428",
        "tag": "product",
    },
    "\u5408\u6210\u6c28": {"formula": "NH3", "unit": "\u5143/\u5428", "tag": "product"},
    "\u785d\u9178": {"formula": "HNO3", "unit": "\u5143/\u5428", "tag": "product"},
    "\u785d\u9178\u94f5": {"formula": "NH4NO3", "unit": "\u5143/\u5428", "tag": "product"},
    "60%\u785d\u9178": {
        "formula": "HNO3 60%\u00b7\u6298\u7b97",
        "unit": "\u5143/\u5428",
        "tag": "product",
    },
    "\u53cc\u6c27\u6c34": {
        "formula": "H2O2",
        "unit": "\u5143/\u5428",
        "tag": "product",
    },
    "\u786b\u9178": {"formula": "H2SO4", "unit": "\u5143/\u5428", "tag": "product"},
    "\u6db2\u6c28": {"formula": "NH3(l)", "unit": "\u5143/\u5428", "tag": "product"},
    "\u786b\u94f5": {"formula": "(NH4)2SO4", "unit": "\u5143/\u5428", "tag": "product"},
    "\u7eaf\u82ef": {"formula": "C6H6", "unit": "\u5143/\u5428", "tag": "raw"},
    "\u786b\u78fa": {"formula": "S", "unit": "\u5143/\u5428", "tag": "raw"},
    "\u52a8\u529b\u7164": {"formula": "Coal", "unit": "\u5143/\u5428", "tag": "raw"},
    "\u73af\u5df1\u916e": {"formula": "C6H10O", "unit": "\u5143/\u5428", "tag": "mid"},
    "\u73af\u5df1\u70f7": {"formula": "C6H12", "unit": "\u5143/\u5428", "tag": "mid"},
    # 液氧/液氮：来自 mysteel 工业气体频道区域报价
    "\u6db2\u6c27": {"formula": "O2(l)", "unit": "\u5143/\u5428", "tag": "product"},
    "\u6db2\u6c2e": {"formula": "N2(l)", "unit": "\u5143/\u5428", "tag": "product"},
}

PRODUCTS_ORDER = [
    "\u5df1\u5185\u9170\u80fa",
    "\u5df1\u4e8c\u9178",
    "\u5c3c\u9f996\u5207\u7247",
    "\u5408\u6210\u6c28",
"\u785d\u9178",
    "\u785d\u9178\u94f5",
    "60%\u785d\u9178",
    "\u53cc\u6c27\u6c34",
    "\u786b\u9178",
    "\u6db2\u6c28",
    "\u786b\u94f5",
    "\u6db2\u6c27",
    "\u6db2\u6c2e",
]
RAW_MATERIALS_ORDER = ["\u7eaf\u82ef", "\u786b\u78fa", "\u52a8\u529b\u7164"]
INTERMEDIATES_ORDER = ["\u73af\u5df1\u916e", "\u73af\u5df1\u70f7"]

# Profit line: product price key -> price name in fetched data
PROFIT_LINE_PRICE_MAP = {
    "\u5df1\u5185\u9170\u80fa": "\u5df1\u5185\u9170\u80fa",
    "\u5df1\u4e8c\u9178": "\u5df1\u4e8c\u9178",
    "\u5c3c\u9f996\u5207\u7247": "\u5c3c\u9f996\u5207\u7247",
    "\u73af\u5df1\u916e(\u5916\u552e)": "\u73af\u5df1\u916e",
    "\u5408\u6210\u6c28": "\u5408\u6210\u6c28",
    "\u53cc\u6c27\u6c34": "\u53cc\u6c27\u6c34",
    "\u785d\u9178": "\u785d\u9178",
}

# Profit line: raw material label -> price name (None = keep static)
PROFIT_LINE_RAW_MAP = {
    "\u5df1\u5185\u9170\u80fa": [("\u7eaf\u82ef", "\u7eaf\u82ef")],
    "\u5df1\u4e8c\u9178": [
        ("\u7eaf\u82ef", "\u7eaf\u82ef"),
        ("\u785d\u9178", "\u785d\u9178"),
    ],
    "\u5c3c\u9f996\u5207\u7247": [
        ("\u5df1\u5185\u9170\u80fa", "\u5df1\u5185\u9170\u80fa")
    ],
    "\u73af\u5df1\u916e(\u5916\u552e)": [("\u7eaf\u82ef", "\u7eaf\u82ef")],
    "\u5408\u6210\u6c28": [("\u539f\u6599\u7164", None)],
    "\u53cc\u6c27\u6c34": [],
    "\u785d\u9178": [("\u6db2\u6c28", "\u6db2\u6c28")],
}

# Static profit line data (plant info, consumption, etc.)
PROFIT_LINES = [
    {
        "name": "\u5df1\u5185\u9170\u80fa",
        "productPrice": 12013,
        "threshold": 2000,
        "rawMaterials": [
            {"label": "\u7eaf\u82ef", "qty": 1.0, "unit": "\u5428", "price": 7434}
        ],
        "h2Qty": 250,
        "steamQty": 5,
        "powerQty": 400,
        "otherCost": 800,
        "byproduct": 880,
        "byproductLabel": "\u526f\u4ea7\u786b\u94f5\u56de\u6536",
        "spreadLabel": "\u5df1\u5185\u9170\u80fa-\u7eaf\u82ef",
        "plant": {
            "capacity": "30\u4e07\u5428/\u5e74",
            "unitName": "\u9170\u80fa\u88c5\u7f6e\uff08A\u7ebf20\u4e07+C\u7ebf10\u4e07\uff09",
            "status": "A\u7ebf2026\u5e743\u6708\u6280\u6539\u8fbe\u4ea7\u8fbe\u6548\uff0c\u84b8\u6c7d\u5355\u8017\u964d50%\uff0c\u65e5\u4ea7\u91cf670\u5428/\u5929",
            "advantage": "\u5355\u7ebf\u4ea7\u80fd\u56fd\u5185\u9886\u5148\uff0c\u6280\u6539\u540e\u80fd\u8037\u8fbe\u56fd\u5185\u5148\u8fdb\u6c34\u5e73\uff0c\u526f\u4ea7\u786b\u94f5\u56de\u6536\u964d\u672c",
        },
    },
    {
        "name": "\u5df1\u4e8c\u9178",
        "productPrice": 8250,
        "threshold": 500,
        "rawMaterials": [
            {"label": "\u7eaf\u82ef", "qty": 0.70, "unit": "\u5428", "price": 7434},
            {"label": "\u785d\u9178", "qty": 0.65, "unit": "\u5428", "price": 1327},
        ],
        "h2Qty": 60,
        "steamQty": 6,
        "powerQty": 500,
        "otherCost": 400,
        "byproduct": 0,
        "spreadLabel": "\u5df1\u4e8c\u9178-\u7eaf\u82ef",
        "plant": {
            "capacity": "14\u4e07\u5428/\u5e74",
            "unitName": "\u5df1\u4e8c\u9178\u88c5\u7f6e",
            "status": "2024\u5e74\u4ea7\u91cf\u521b\u6295\u4ea7\u65b0\u9ad8\uff0c\u4e00\u5b63\u5ea6\u6ee1\u8d1f\u8377\u8fd0\u884c",
            "advantage": "\u4f59\u70ed\u53d1\u7535\u9879\u76ee\u914d\u5957\u5df1\u4e8c\u9178\u88c5\u7f6e\u533a\uff0c\u84b8\u6c7d\u51b7\u51dd\u6db2\u4f59\u70ed\u56de\u6536\u964d\u672c\u589e\u6548",
        },
    },
    {
        "name": "\u5c3c\u9f996\u5207\u7247",
        "productPrice": 13300,
        "threshold": 500,
        "rawMaterials": [
            {
                "label": "\u5df1\u5185\u9170\u80fa",
                "qty": 1.01,
                "unit": "\u5428",
                "price": 12013,
            }
        ],
        "h2Qty": 0,
        "steamQty": 1.5,
        "powerQty": 350,
        "otherCost": 200,
        "byproduct": 0,
        "spreadLabel": "\u5c3c\u9f996-\u5df1\u5185\u9170\u80fa",
        "plant": {
            "capacity": "10\u4e07\u5428/\u5e74\uff08\u9884\u8ba1\u53ef\u8fbe11\u4e07\u5428\uff09",
            "unitName": "\u5c3c\u9f99\u88c5\u7f6e\uff08A\u7ebf7\u4e07+C\u7ebf3\u4e07\uff09",
            "status": "\u65e5\u4ea7\u80fd310\u5428\uff0c\u81ea\u63a7\u56de\u8def\u548c\u8fde\u9501\u6295\u7528\u7387100%\uff0c\u4e00\u952e\u505c\u8f66\u7cfb\u7edf\u6295\u8fd0",
            "advantage": "\u4e2d\u7c98\u6709\u5149\u5e38\u89c4\u7eba\u5207\u7247\uff0c\u7528\u4e8e\u5de5\u7a0b\u5851\u6599\u548c\u6c11\u7528\u77ed\u7ea4\uff0c\u8fb9\u9645\u8d21\u732e\u6700\u5927\u7684\u4ea7\u54c1",
        },
    },
    {
        "name": "\u73af\u5df1\u916e(\u5916\u552e)",
        "productPrice": 8700,
        "threshold": 500,
        "rawMaterials": [
            {"label": "\u7eaf\u82ef", "qty": 0.95, "unit": "\u5428", "price": 7434}
        ],
        "h2Qty": 350,
        "steamQty": 4,
        "powerQty": 300,
        "otherCost": 300,
        "byproduct": 0,
        "spreadLabel": "\u73af\u5df1\u916e-\u7eaf\u82ef",
        "plant": {
            "capacity": "\u9187\u916e\u88c5\u7f6e\uff08C\u7ebf\u6539\u9020\u540e\u65e5\u5747\u73af\u5df1\u9187307\u5428\uff09",
            "unitName": "\u73af\u5df1\u9187\u916e\u88c5\u7f6e\uff08A\u7ebf/E\u7ebf/C\u7ebf\uff09",
            "status": "C\u7ebf\u5b8c\u6210\u5206\u79bb\u5854\u5185\u4ef6\u6539\u9020\uff0c\u6ee1\u8d1f\u8377\u8fd0\u884c\uff0c2024\u5e74\u73af\u5df1\u916e\u4ea7\u91cf\u540c\u6bd4\u589e10.93%",
            "advantage": "\u5428\u73af\u5df1\u916e\u82ef\u8017\u964d0.1\u5428\uff0c\u84b8\u6c7d\u964d0.5\u5428\uff0c\u6c22\u6c14\u964d50Nm\u00b3\uff0c\u8fd4\u82ef\u7eaf\u5ea699.9%",
        },
    },
    {
        "name": "\u5408\u6210\u6c28",
        "productPrice": 2180,
        "threshold": 400,
        "rawMaterials": [
            {"label": "\u539f\u6599\u7164", "qty": 1.3, "unit": "\u5428", "price": 920}
        ],
        "h2Qty": 0,
        "steamQty": -1.5,
        "powerQty": 1000,
        "otherCost": 200,
        "byproduct": 0,
        "byproductLabel": "\u526f\u4ea7\u84b8\u6c7d",
        "spreadLabel": "\u5408\u6210\u6c28-\u7164",
        "plant": {
            "capacity": "40\u4e07\u5428/\u5e74",
            "unitName": "\u5408\u6210\u6c28\u6c14\u5316\u88c5\u7f6e\uff08A/B/C\u4e09\u53f0\u6c14\u5316\u7089\uff09",
            "status": "A\u7089\u8fde\u8fd0205\u5929\u3001B\u7089268\u5929\u3001C\u7089180\u5929\u521b\u5386\u53f2\u6700\u4f73\uff0c\u4e00\u5b63\u5ea6\u6db2\u6c28\u4ea7\u91cf11.56\u4e07\u5428\u540c\u6bd4\u589e3.9%",
            "advantage": "\u56ed\u533a\u9f99\u5934\u88c5\u7f6e\uff0c\u4e3a\u4e0b\u6e38\u5df1\u5185\u9170\u80fa/\u5df1\u4e8c\u9178/\u53cc\u6c27\u6c34\u63d0\u4f9b\u539f\u6599\uff0c\u526f\u4ea7\u84b8\u6c7d\u964d\u4f4e\u516c\u7528\u5de5\u7a0b\u6210\u672c",
        },
    },
    {
        "name": "\u53cc\u6c27\u6c34",
        "productPrice": 597,
        "threshold": 100,
        "rawMaterials": [],
        "h2Qty": 70,
        "steamQty": 0.5,
        "powerQty": 150,
        "otherCost": 100,
        "byproduct": 0,
        "spreadLabel": "\u53cc\u6c27\u6c34-\u6c22\u6c14",
        "plant": {
            "capacity": "24\u4e07\u5428/\u5e74",
            "unitName": "\u53cc\u6c27\u6c34\u88c5\u7f6e\uff08\u5c3c\u9f99\u8f66\u95f4\u7ba1\u8f96\uff09",
            "status": "\u65e5\u4ea7\u80fd730\u5428/\u5929\uff0c\u8fbe\u884c\u4e1a\u540c\u7b49\u89c4\u6a21\u504f\u4e0a\u6c34\u5e73\uff0c\u4e00\u952e\u505c\u8f66\u7cfb\u7edf\u6295\u8fd0",
            "advantage": "\u4ea7\u80fd\u4ece650\u5428/\u5929\u63d0\u5347\u81f3730\u5428/\u5929\uff0c\u7a33\u4ea7\u5373\u9ad8\u4ea7\uff0c\u5b89\u5168\u81ea\u52a8\u5316\u7a0b\u5ea6\u9ad8",
        },
    },
    {
        "name": "\u785d\u9178",
        "productPrice": 1310,
        "threshold": 150,
        "rawMaterials": [
            {"label": "\u6db2\u6c28", "qty": 0.29, "unit": "\u5428", "price": 2293}
        ],
        "h2Qty": 0,
        "steamQty": -0.8,
        "powerQty": 60,
        "otherCost": 120,
        "byproduct": 0,
        "byproductLabel": "\u526f\u4ea7\u84b8\u6c7d",
        "spreadLabel": "\u785d\u9178-\u6db2\u6c28",
        "plant": {
            "capacity": "27\u4e07\u5428/\u5e74",
            "unitName": "\u785d\u9178\u88c5\u7f6e\uff08A/B\u53cc\u7ebf\uff09",
            "status": "\u53cc\u52a0\u538b\u6cd5\u5de5\u827a\uff0cA\u7ebf\u6ee1\u8d1f\u8377\u8fd0\u884c\uff0cB\u7ebf2024\u5e74\u5b8c\u6210\u50ac\u5316\u5242\u66f4\u6362\uff0c\u5c3e\u6c14\u5904\u7406\u8fbe\u6807",
            "advantage": "\u53cc\u52a0\u538b\u6cd5\u80fd\u6548\u9ad8\uff0c\u526f\u4ea7\u84b8\u6c7d\u56de\u6536\u5229\u7528\uff0c\u6c28\u8017\u63a7\u5236\u57200.29\u5428/\u5428\u4ee5\u4e0b\u884c\u4e1a\u9886\u5148",
        },
    },
]

# Static peer plants data
PEER_PLANTS = [
    {
        "name": "\u4e2d\u56fd\u5e73\u7164\u795e\u9a6c\u96c6\u56e2",
        "location": "\u6cb3\u5357\u5e73\u9876\u5c71",
        "products": [
            "\u5df1\u5185\u9170\u80fa",
            "\u5df1\u4e8c\u9178",
            "\u5c3c\u9f996",
            "\u73af\u5df1\u916e",
            "\u5df1\u4e8c\u8148",
        ],
        "capacity": "\u5df1\u5185\u9170\u80fa40\u4e07\u5428/\u5e74 + \u73af\u5df1\u918725\u4e07\u5428/\u5e74 + \u5df1\u4e8c\u814820\u4e07\u5428/\u5e74(\u4e00\u671f)",
        "status": "2026\u5e744\u6708\u5df1\u4e8c\u8148\u4e00\u671f\u6295\u4ea7\uff0c\u4ea7\u54c1\u7eaf\u5ea699.9%\u3002\u6c22\u6c28\u9879\u76ee(\u5408\u6210\u6c2840\u4e07\u5428+\u6c22\u6c144\u4ebf\u6807\u65b9)2023\u5e74\u6295\u8fd0\uff0c\u4e3a\u56ed\u533a\u964d\u672c8.74\u4ebf\u5143\u3002\u5c3c\u9f99\u4ea7\u4e1a\u94fe\u5b8c\u6574\u5e03\u5c40\uff0c\u5343\u4ebf\u7ea7\u5c3c\u9f99\u57ce\u52a0\u901f\u6210\u578b\u3002",
        "note": "\u56fd\u5185\u552f\u4e00\u540c\u65f6\u638c\u63e1\u5df1\u5185\u9170\u80fa\u6cd5\u548c\u4e01\u4e8c\u70ef\u6cd5\u4e24\u6761\u5df1\u4e8c\u8148\u8def\u7ebf\u7684\u4f01\u4e1a\uff0c\u4ea7\u4e1a\u94fe\u4e00\u4f53\u5316\u7a0b\u5ea6\u6700\u9ad8\uff0c\u662f\u592a\u5316\u6700\u5f3a\u52b2\u7684\u534e\u5317\u5468\u8fb9\u7ade\u4e89\u5bf9\u624b",
        "price": [
            {"product": "\u5df1\u5185\u9170\u80fa", "price": None},
            {"product": "\u5df1\u4e8c\u9178", "price": None},
            {"product": "\u5c3c\u9f996", "price": None},
        ],
    },
    {
        "name": "\u534e\u9c81\u6052\u5347",
        "location": "\u5c71\u4e1c\u5fb7\u5dde/\u8346\u5dde",
        "products": [
            "\u5df1\u5185\u9170\u80fa",
            "\u5df1\u4e8c\u9178",
            "\u5c3c\u9f996",
            "\u73af\u5df1\u916e",
            "\u5408\u6210\u6c28",
        ],
        "capacity": "\u5df1\u5185\u9170\u80fa30\u4e07\u5428/\u5e74 + \u5df1\u4e8c\u917820\u4e07\u5428/\u5e74(\u5c3c\u9f6666\u914d\u5957) + \u5c3c\u9f996 30\u4e07\u5428/\u5e74 + \u73af\u5df1\u916e40\u4e07\u5428/\u5e74",
        "status": "2024\u5e7411\u6708\u5c3c\u9f996\u88c5\u7f6e\u6295\u4ea7\uff0c12\u6708\u5df1\u4e8c\u9178\u88c5\u7f6e\u8bd5\u751f\u4ea7\u3002\u4e00\u5934\u591a\u7ebf\u7164\u6c14\u5316\u5e73\u53f0\uff0c\u5408\u6210\u6c28/\u5c3f\u7d20/\u5df1\u5185\u9170\u80fa/\u5df1\u4e8c\u9178\u4e00\u4f53\u5316\u30022026Q1\u51c0\u5229\u6da611.17\u4ebf\u5143\u540c\u6bd4\u589e58%\uff0c\u6210\u672c\u63a7\u5236\u80fd\u529b\u884c\u4e1a\u6807\u6746\u3002",
        "note": "\u7164\u5934\u4e00\u4f53\u5316\u6210\u672c\u4f18\u52bf\u7a81\u51fa\uff0c\u7efc\u5408\u6210\u672c\u6bd4\u884c\u4e1a\u5e73\u5747\u4f4e\u7ea620%\uff0c\u8346\u5dde\u57fa\u5730\u65b0\u589e\u4ea7\u80fd\u6301\u7eed\u91ca\u653e\uff0c\u5bf9\u592a\u5316\u534e\u5317\u5e02\u573a\u4efd\u989d\u6784\u6210\u76f4\u63a5\u6324\u538b",
        "price": [
            {"product": "\u5df1\u5185\u9170\u80fa", "price": None},
            {"product": "\u5df1\u4e8c\u9178", "price": None},
            {"product": "\u5c3c\u9f996", "price": None},
        ],
    },
    {
        "name": "\u5170\u82b1\u79d1\u521b",
        "location": "\u5c71\u897f\u664b\u57ce",
        "products": ["\u5df1\u5185\u9170\u80fa", "\u5408\u6210\u6c28", "\u5c3f\u7d20"],
        "capacity": "\u5df1\u5185\u9170\u80fa20\u4e07\u5428/\u5e74 + \u5408\u6210\u6c28\u914d\u5957",
        "status": "\u7164\u70ad-\u5408\u6210\u6c14-\u5408\u6210\u6c28-\u5df1\u5185\u9170\u80fa\u4e00\u4f53\u5316\u4ea7\u4e1a\u94fe\uff0c\u81ea\u6709\u4f18\u8d28\u65e0\u70df\u7164\u539f\u6599\u4f18\u52bf\u30022025\u5e74\u7164\u5236\u82b3\u70f9\u6218\u7565\u5e03\u5c40\u63a8\u8fdb\u4e2d\u3002",
        "note": "\u540c\u5904\u5c71\u897f\uff0c\u539f\u6599\u7164\u81ea\u7ed9\u6210\u672c\u4f18\u52bf\u660e\u663e\uff0c\u4e0e\u592a\u5316\u5728\u5df1\u5185\u9170\u80fa\u5e02\u573a\u76f4\u63a5\u7ade\u4e89\uff0c\u7701\u5185\u540c\u8d5b\u9053\u5bf9\u624b",
        "price": [
            {"product": "\u5df1\u5185\u9170\u80fa", "price": None},
        ],
    },
    {
        "name": "\u6052\u7533\u96c6\u56e2(\u7533\u8fdc)",
        "location": "\u798f\u5efa\u8fde\u6c5f",
        "products": ["\u5df1\u5185\u9170\u80fa", "\u5c3c\u9f996"],
        "capacity": "\u5df1\u5185\u9170\u80fa100\u4e07\u5428/\u5e74(\u5168\u7403\u6700\u5927)",
        "status": "2023\u5e74\u56db\u7ebf\u5efa\u6210\u6295\u4ea7\uff0c\u5b9e\u73b0\u5e74\u4ea7100\u4e07\u5428\u5df1\u5185\u9170\u80fa\u4e00\u4f53\u5316\u6218\u7565\uff0c\u5efa\u6210\u5168\u7403\u552f\u4e00\u5b8c\u6574\u5e03\u5c40\u9526\u7eb6-6\u516b\u9053\u4ea7\u4e1a\u94fe\u7684\u4ea7\u4e1a\u56ed\u533a\u3002",
        "note": "\u5168\u7403\u5df1\u5185\u9170\u80fa\u4ea7\u80fd\u7b2c\u4e00\uff0c\u89c4\u6a21\u6548\u5e94\u788e\u538b\uff0c\u5bf9\u5168\u56fd\u5df1\u5185\u9170\u80fa\u5b9a\u4ef7\u6743\u5f71\u54cd\u6781\u5927\uff0c\u592a\u5316\u552e\u4ef7\u88ab\u52a8\u8ddf\u968f\u5176\u8c03\u4ef7\u8282\u594f",
        "price": [
            {"product": "\u5df1\u5185\u9170\u80fa", "price": None},
        ],
    },
    {
        "name": "\u534e\u5cf0\u5316\u5b66",
        "location": "\u91cd\u5e86",
        "products": ["\u5df1\u4e8c\u9178", "\u5c3c\u9f6666"],
        "capacity": "\u5df1\u4e8c\u9178115\u4e07\u5428/\u5e74(\u516d\u671f\u5df2\u6295\u4ea7)",
        "status": "2024\u5e7412\u6708\u5df1\u4e8c\u9178\u516d\u671f115\u4e07\u5428/\u5e74\u6269\u5efa\u9879\u76ee\u6b63\u5f0f\u6295\u4ea7\uff0c\u5df1\u4e8c\u9178\u4ea7\u80fd\u548c\u4ea7\u91cf\u5747\u5c45\u884c\u4e1a\u9886\u5148\u3002\u91cd\u5e86\u57fa\u573030\u4e07\u5428/\u5e74\u5df1\u4e8c\u8148\u4e09\u671f+\u5c3c\u9f6666\u4e00\u4f53\u5316\u9879\u76ee\u6301\u7eed\u63a8\u8fdb\u3002",
        "note": "\u56fd\u5185\u5df1\u4e8c\u9178\u7edd\u5bf9\u9f99\u5934\uff0c\u4ea7\u80fd\u5360\u6bd4\u8d8540%\uff0c\u65b0\u589e\u4ea7\u80fd\u6295\u653e\u76f4\u63a5\u538b\u5236\u5df1\u4e8c\u9178\u4ef7\u683c\uff0c\u592a\u5316\u5df1\u4e8c\u9178\u552e\u4ef7\u53d7\u5176\u5f00\u5de5\u7387\u76f4\u63a5\u5f71\u54cd",
        "price": [
            {"product": "\u5df1\u4e8c\u9178", "price": None},
        ],
    },
    {
        "name": "\u9c81\u897f\u5316\u5de5",
        "location": "\u5c71\u4e1c\u804a\u57ce",
        "products": ["\u5df1\u5185\u9170\u80fa", "\u5c3c\u9f996"],
        "capacity": "\u5df1\u5185\u9170\u80fa60\u4e07\u5428/\u5e74 + \u5c3c\u9f996 60\u4e07\u5428/\u5e74(\u4e00\u671f30\u4e07\u5df2\u6295\u4ea7)",
        "status": "60\u4e07\u5428/\u5e74\u5df1\u5185\u9170\u80fa\u00b7\u5c3c\u9f996\u9879\u76ee\u4e00\u671f(30\u4e07CPL+30\u4e07PA6)\u5df2\u5f00\u5de5\uff0c\u4e0e\u4e2d\u5316\u96c6\u56e2\u878d\u5408\u5f00\u542f\u65b0\u4e00\u8f6e\u6210\u957f\u3002",
        "note": "\u5c71\u4e1c\u5730\u533aCPL+PA6\u4e00\u4f53\u5316\u4ea7\u80fd\u5feb\u901f\u6269\u5f20\uff0c\u4e0e\u592a\u5316\u5728\u5c3c\u9f996\u5207\u7247\u5e02\u573a\u76f4\u63a5\u7ade\u4e89\uff0c\u4e2d\u5316\u7cfb\u8d44\u6e90\u52a0\u6301\u540e\u7ade\u4e89\u529b\u589e\u5f3a",
        "price": [
            {"product": "\u5df1\u5185\u9170\u80fa", "price": None},
            {"product": "\u5c3c\u9f996", "price": None},
        ],
    },
    {
        "name": "\u4e2d\u56fd\u77f3\u5316(\u6e56\u5357\u77f3\u5316)",
        "location": "\u6e56\u5357\u5cb3\u9633",
        "products": ["\u5df1\u5185\u9170\u80fa"],
        "capacity": "\u5df1\u5185\u9170\u80fa60\u4e07\u5428/\u5e74(\u5168\u7403\u5355\u5957\u6700\u5927)",
        "status": "\u5e74\u4ea760\u4e07\u5428\u5df1\u5185\u9170\u80fa\u4ea7\u4e1a\u94fe\u642c\u8fc1\u4e0e\u5347\u7ea7\u8f6c\u578b\u53d1\u5c55\u9879\u76ee\u5df2\u5168\u7ebf\u5f00\u8f66\uff0c\u6280\u672f\u9886\u5148\u3002",
        "note": "\u5168\u7403\u5355\u5957\u4ea7\u80fd\u6700\u5927\u3001\u6280\u672f\u6700\u5148\u8fdb\u7684\u5df1\u5185\u9170\u80fa\u57fa\u5730\uff0c\u5bf9\u5168\u56fdCPL\u4f9b\u5e94\u683c\u5c40\u548c\u5b9a\u4ef7\u6709\u51b3\u5b9a\u6027\u5f71\u54cd",
        "price": [
            {"product": "\u5df1\u5185\u9170\u80fa", "price": None},
        ],
    },
]

DEFAULT_COSTS = {"h2": 1.50, "steam": 220, "power": 0.55}


# ==================== Fetch Functions ====================


def fetch_url(url, timeout=12, retries=1, headers=None):
    """Fetch URL with retries (urllib, no external dependency)"""
    use_headers = headers or HEADERS
    for attempt in range(retries + 1):
        try:
            req = Request(url, headers=use_headers)
            with urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
                html = raw.decode("utf-8", errors="replace")
                if "HW_CHECK" not in html:
                    return html
                else:
                    print(f"  [WARN] anti-crawl blocked: {url}")
                    return None
        except Exception as e:
            if attempt < retries:
                time.sleep(1)
                continue
            print(f"  [ERROR] request failed: {url} -> {e}")
            return None
    return None


def parse_vane_price(html):
    """Extract benchmark price from vane page"""
# 优先要求紧跟“元”，避免把“1,4-丁二醇基准价”里的 1 误判成价格
    m = re.search(
        r"\u57fa\u51c6\u4ef7[\u4e3a\uff1a:\s]*([\d,]+\.?\d*)\s*\u5143",
        html,
    )
    if m:
        return float(m.group(1).replace(",", ""))
    m = re.search(r"\u53c2\u8003\u4ef7[\u4e3a\uff1a:\s]*([\d,]+\.?\d*)\s*\u5143", html)
    if m:
        return float(m.group(1).replace(",", ""))
    # 兜底：无“元”字样时取数字，但低于 100 的视为误匹配
    m = re.search(r"\u57fa\u51c6\u4ef7[\u4e3a\uff1a:\s]*([\d,]+\.?\d*)", html)
    if m:
        v = float(m.group(1).replace(",", ""))
        if v >= 100:
            return v
    return None


def fetch_week_pct(vid):
    """Fetch weekly change % from 100ppi graph API"""
    url = f"https://www.100ppi.com/graph/cindex.php?f=graph_per_week&ppid={vid}"
    html = fetch_url(url, timeout=12, headers=HEADERS)
    if not html or len(html) < 100:
        return None

    dates = re.findall(r"'(\d{4}-\d{2}-\d{2})'", html)
    if not dates:
        return None

    bar_arrays = re.findall(r"data:\s*\[([^\]]+)\]", html)
    up_series = None
    down_series = None

    for arr_str in bar_arrays:
        parts = [p.strip().strip("'") for p in arr_str.split(",")]
        values = []
        has_dash = False
        has_num = False
        for p in parts:
            if p == "-":
                values.append(None)
                has_dash = True
            else:
                try:
                    v = float(p)
                    values.append(v)
                    has_num = True
                except ValueError:
                    values.append(None)

        if has_dash and has_num and len(values) >= 10:
            nums = [v for v in values if v is not None]
            if nums and all(v >= 0 for v in nums):
                up_series = values
            elif nums and all(v <= 0 for v in nums):
                down_series = values

    if up_series or down_series:
        for i in range(len(dates) - 1, -1, -1):
            up_val = up_series[i] if up_series and i < len(up_series) else None
            down_val = down_series[i] if down_series and i < len(down_series) else None
            if up_val is not None:
                return up_val
            if down_val is not None:
                return down_val
    return None


def fetch_daily_change(vid, vane_name):
    """Fetch daily price + change from mobile vane page"""
    import urllib.parse

    encoded = urllib.parse.quote(vane_name)
    url = f"https://m1.100ppi.com/vane/{vid}-{encoded}.html"
    html = fetch_url(url, timeout=12, retries=1, headers=MOBILE_HEADERS)
    if not html or "HW_CHECK" in html:
        return None, None

    idx = html.find("\u65e5\u6da8\u8dcc")
    if idx < 0:
        return None, None

    table_text = html[idx : idx + 1000]
    clean = re.sub(r"<[^>]+>", "|", table_text)
    clean = re.sub(r"\|+", "|", clean)
    clean = re.sub(r"\s+", " ", clean).strip()
    parts = [p.strip() for p in clean.split("|") if p.strip()]

    for i in range(len(parts) - 2):
        if (
            re.match(r"\d{2}-\d{2}$", parts[i])
            and re.match(r"[\d.]+$", parts[i + 1])
            and re.match(r"-?[\d.]+%$", parts[i + 2])
        ):
            price = float(parts[i + 1])
            day_pct = float(parts[i + 2].rstrip("%"))
            return price, day_pct
    return None, None


def fetch_subsite_daily_change(url):
    """Fetch daily change from subsite (compare today vs yesterday benchmark)"""
    html = fetch_url(url, timeout=12, retries=1, headers=HEADERS)
    if not html:
        return None, None

    idx = html.find("\u57fa\u51c6\u4ef7")
    if idx < 0:
        return None, None

    table_text = html[idx : idx + 1500]
    clean = re.sub(r"<[^>]+>", "|", table_text)
    clean = re.sub(r"\|+", "|", clean)
    clean = re.sub(r"\s+", " ", clean).strip()
    parts = [p.strip() for p in clean.split("|") if p.strip()]

    prices = []
    for part in parts:
        m = re.search(r"\u57fa\u51c6\u4ef7\u4e3a([\d.]+)\u5143/\u5428", part)
        if m:
            prices.append(float(m.group(1)))

    if len(prices) >= 2:
        today_price = prices[0]
        yesterday_price = prices[1]
        change = round(today_price - yesterday_price, 2)
        change_pct = (
            round(change / yesterday_price * 100, 2) if yesterday_price > 0 else 0
        )
        return change, change_pct
    return None, None


def parse_subsite_price(html):
    """Extract benchmark price from subsite"""
    m = re.search(r"\u57fa\u51c6\u4ef7[\u4e3a\uff1a:\s]*(\d+\.?\d*)", html)
    if m:
        return float(m.group(1))
    m = re.search(r"\u53c2\u8003\u4ef7[\u4e3a\uff1a:\s]*(\d+\.?\d*)", html)
    if m:
        return float(m.group(1))
    return None


# ==================== Main Fetch Logic ====================


def fetch_all_prices():
    """Fetch all prices, returns dict: name -> {price, change, changePct, weekPct, trend}"""
    results = {}
    failed = []

    # 1. Vane sources
    print("\n--- Vane sources ---")
    for name, config in VANE_SOURCES.items():
        try:
            html = fetch_url(config["url"], timeout=15, retries=1)
            price = parse_vane_price(html) if html else None
            vid = config["vid"]

            if price is not None:
                # 规格折算（如 60% 稀硝酸按 60/98 折算自浓硝酸基准价）
                scale = config.get("scale", 1.0)
                if scale != 1.0:
                    price = round(price * scale, 2)

                week_pct = fetch_week_pct(vid)
                time.sleep(0.2)

                vane_name = MOBILE_VANE_NAMES.get(vid, name)
                day_price, day_pct = fetch_daily_change(vid, vane_name)
                time.sleep(0.2)

                if day_pct is not None and day_pct != 0:
                    yesterday = price / (1 + day_pct / 100)
                    change = round(price - yesterday, 2)
                else:
                    change = 0.0
                    day_pct = 0.0

                if week_pct is not None:
                    if week_pct > 0.01:
                        trend = "up"
                    elif week_pct < -0.01:
                        trend = "down"
                    else:
                        trend = "flat"
                elif day_pct > 0.01:
                    trend = "up"
                elif day_pct < -0.01:
                    trend = "down"
                else:
                    trend = "flat"

                results[name] = {
                    "price": price,
                    "change": change,
                    "changePct": day_pct if day_pct is not None else 0.0,
                    "weekPct": week_pct if week_pct is not None else 0.0,
                    "trend": trend,
                }
                proxy = (
                    f" [proxy: {config['proxy_for']}]" if "proxy_for" in config else ""
                )
                wp = f", weekPct={week_pct}%" if week_pct is not None else ""
                print(f"  [OK] {name}: {price}{proxy}{wp}")
            else:
                print(f"  [FAIL] {name}: no price")
                failed.append(name)
        except Exception as e:
            print(f"  [FAIL] {name}: {e}")
            failed.append(name)
        time.sleep(0.3)

    # 2. Subsite sources
    print("\n--- Subsite sources ---")
    for name, config in SUBSITE_SOURCES.items():
        try:
            html = fetch_url(config["url"], timeout=15, retries=1)
            price = parse_subsite_price(html) if html else None

            if price is not None:
                sub_change, sub_pct = fetch_subsite_daily_change(config["url"])
                week_pct = fetch_week_pct(config["ppid"])
                time.sleep(0.2)

                if sub_change is not None:
                    change = sub_change
                    day_pct = sub_pct
                else:
                    change = 0.0
                    day_pct = 0.0

                if week_pct is not None:
                    if week_pct > 0.01:
                        trend = "up"
                    elif week_pct < -0.01:
                        trend = "down"
                    else:
                        trend = "flat"
                elif day_pct is not None and day_pct > 0.01:
                    trend = "up"
                elif day_pct is not None and day_pct < -0.01:
                    trend = "down"
                else:
                    trend = "flat"

                results[name] = {
                    "price": price,
                    "change": change,
                    "changePct": day_pct,
                    "weekPct": week_pct if week_pct is not None else 0.0,
                    "trend": trend,
                }
                wp = f", weekPct={week_pct}%" if week_pct is not None else ""
                print(f"  [OK] {name}: {price}{wp}")
            else:
                print(f"  [FAIL] {name}: no price")
                failed.append(name)
        except Exception as e:
            print(f"  [FAIL] {name}: {e}")
            failed.append(name)
        time.sleep(0.3)

    # 3. Liquid ammonia = synthetic ammonia (same data)
    if "\u5408\u6210\u6c28" in results and "\u6db2\u6c28" not in results:
        results["\u6db2\u6c28"] = dict(results["\u5408\u6210\u6c28"])
        print(
            "  [OK] \u6db2\u6c28: %s (same as \u5408\u6210\u6c28)"
            % results["\u6db2\u6c28"]["price"]
        )

    return results, failed


# ==================== Build data.json ====================


def load_existing_data():
    """Load existing data.json for fallback prices"""
    if os.path.exists(OUTPUT_FILE):
        try:
            with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return None


def load_history():
    """Load existing price_history.json"""
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"history": []}


def save_history(history_data):
    """Save price_history.json"""
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history_data, f, ensure_ascii=False, indent=2)


def append_history(data, history_data):
    """Append today's prices to history, keep last HISTORY_MAX_DAYS entries"""
    today = datetime.now().strftime("%Y-%m-%d")
    all_items = (
        data.get("products", [])
        + data.get("rawMaterials", [])
        + data.get("intermediates", [])
    )
    # Also record profit line prices for multi-period analysis
    profit_snapshot = []
    for line in data.get("profitLines", []):
        profit_snapshot.append(
            {
                "name": line["name"],
                "productPrice": line.get("productPrice", 0),
                "rawMaterials": [
                    {"label": rm["label"], "price": rm["price"]}
                    for rm in line.get("rawMaterials", [])
                ],
            }
        )

    entry = {
        "date": today,
        "prices": {item["name"]: item["price"] for item in all_items},
        "profitLines": profit_snapshot,
    }

    # Remove duplicate for today (in case of re-run)
    history_data["history"] = [
        h for h in history_data.get("history", []) if h.get("date") != today
    ]
    history_data["history"].append(entry)

    # Trim to last N days
    if len(history_data["history"]) > HISTORY_MAX_DAYS:
        history_data["history"] = history_data["history"][-HISTORY_MAX_DAYS:]

    return history_data


# ==================== News Fetcher ====================

# Commodity news pages on 100ppi.com (Taihua's own product line first)
NEWS_COMMODITY_PAGES = {
    "\u5df1\u5185\u9170\u80fa": "https://www.100ppi.com/news/list-14--594-1.html",
    "\u5df1\u4e8c\u9178": "https://www.100ppi.com/news/list-14--922-1.html",
    "\u786b\u9178": "https://www.100ppi.com/news/list-14--515-1.html",
    "\u6db2\u6c28": "https://www.100ppi.com/news/list-14--524-1.html",
    "\u785d\u9178": "https://www.100ppi.com/news/list-14--928-1.html",
    "\u53cc\u6c27\u6c34": "https://www.100ppi.com/news/list-14--1239-1.html",
    "\u7eaf\u82ef": "https://www.100ppi.com/news/list-14--48-1.html",
    "\u786b\u78fa": "https://www.100ppi.com/news/list-14--404-1.html",
    "\u73af\u5df1\u916e": "https://www.100ppi.com/news/list-14--929-1.html",
    "\u73af\u5df1\u70f7": "https://www.100ppi.com/news/list-14--376-1.html",
    "\u786b\u94f5": "https://www.100ppi.com/news/list-14--567-1.html",
}

# 化工频道全量动态（按时间倒序，覆盖全部品类，含装置检修/安全事故类快讯）
NEWS_CHANNEL_PAGES = [
    "https://www.100ppi.com/news/list-14---1.html",
    "https://www.100ppi.com/news/list-14---2.html",
    "https://www.100ppi.com/news/list-14---3.html",
    "https://www.100ppi.com/news/list-14---4.html",
]

# 优先保留的新闻关键词：装置检修、安全事故、开工投产、环保政策
NEWS_PRIORITY_KEYWORDS = [
    "\u68c0\u4fee",
    "\u505c\u8f66",
    "\u505c\u5de5",
    "\u505c\u4ea7",
    "\u77ed\u505c",
    "\u91cd\u542f",
    "\u590d\u4ea7",
    "\u5f00\u5de5",
    "\u6295\u4ea7",
    "\u7206\u70b8",
    "\u4e8b\u6545",
    "\u6cc4\u6f0f",
    "\u706b\u707e",
    "\u4e2d\u6bd2",
    "\u8d77\u706b",
    "\u9650\u4ea7",
    "\u73af\u4fdd",
    "\u7763\u5bdf",
    "\u5b89\u5168\u68c0\u67e5",
    "\u5b89\u5168\u9690\u60a3",
    "\u6269\u4ea7",
    "\u65b0\u589e\u4ea7\u80fd",
    "\u88c5\u7f6e",
]

# 新闻保留天数（超过则丢弃，避免旧闻堆积刷屏）
NEWS_MAX_AGE_DAYS = 120
# 自动抓取新闻总条数上限
NEWS_MAX_ITEMS = 60
# 优先类新闻保留上限
NEWS_MAX_PRIORITY = 30

# 品种关键词别名表（用于新闻相关性过滤：标题命中本单位品种才保留）
PRODUCT_NEWS_ALIASES = {
    "己内酰胺": ["己内酰胺", "CPL"],
    "己二酸": ["己二酸"],
    "尼龙6切片": ["尼龙6", "尼龙-6", "PA6"],
    "尼龙6": ["尼龙6", "尼龙-6", "PA6"],
    "合成氨": ["合成氨", "液氨"],
    "液氨": ["液氨", "合成氨"],
    "硝酸": ["硝酸"],
    "60%硝酸": ["硝酸"],
    "双氧水": ["双氧水", "过氧化氢"],
    "硫酸": ["硫酸"],
    "硫铵": ["硫铵", "硫酸铵"],
    "硫酸铵": ["硫酸铵", "硫铵"],
    "液氧": ["液氧"],
    "液氮": ["液氮"],
    "乙二醇": ["乙二醇", "MEG", "EG"],
    "甲醇": ["甲醇"],
    "32%氢氧化钠": ["氢氧化钠", "烧碱", "液碱"],
    "氢氧化钠": ["氢氧化钠", "烧碱", "液碱"],
    "硫磺": ["硫磺"],
    "动力煤": ["动力煤", "煤炭", "煤价", "煤市"],
    "尿素": ["尿素"],
    # —— 2026-12-14 补齐：按 22 家单位实际监测品种补充 ——
    "三聚氰胺": ["三聚氰胺"],
    "复合肥": ["复合肥"],
    "苯胺": ["苯胺"],
    "三氯化磷": ["三氯化磷"],
    "PVC树脂SG5": ["PVC", "聚氯乙烯"],
    "聚氯乙烯": ["PVC", "聚氯乙烯"],
    "烧碱": ["烧碱", "液碱", "氢氧化钠"],
    "1,4-丁二醇": ["1,4-丁二醇", "BDO", "丁二醇"],
    "BDO": ["1,4-丁二醇", "BDO"],
    "PTMEG": ["PTMEG", "聚四氢呋喃"],
    "辛醇": ["辛醇", "异辛醇", "2-乙基己醇"],
    "异丁醛": ["异丁醛"],
    "正丁醇": ["正丁醇"],
    "焦炭": ["焦炭", "冶金焦", "焦煤"],
    "炼焦煤": ["炼焦煤", "焦煤"],
    "煤焦油": ["煤焦油"],
    "环己酮": ["环己酮"],
    "环己烷": ["环己烷"],
    "环己醇": ["环己醇"],
    "纯苯": ["纯苯"],
    "石脑油": ["石脑油"],
    "柴油": ["柴油"],
    "液化气": ["液化气", "LPG"],
    "液化天然气": ["液化天然气", "LNG"],
    "磷酸一铵": ["磷酸一铵", "MAP"],
    "硝酸铵": ["硝酸铵", "硝铵"],
    "液氧": ["液氧"],
    "液氮": ["液氮"],
    "硫磺": ["硫磺"],
    "氢气": ["氢气", "氢能"],
}

# 明确不属于本单位品种的其它化工品（标题只提这些、且未提本单位品种时丢弃）
OTHER_COMMODITIES = [
    "醋酸丁酯", "醋酸乙烯", "醋酸", "丙烯酸", "丙烯腈", "苯乙烯", "丁二烯",
    "环氧丙烷", "丙酮", "苯酚", "甲苯", "二甲苯", "MTBE", "燃料油", "沥青",
    "天然橡胶", "钛白粉", "纯碱", "磷酸", "氯化钾", "复合肥", "草甘膦",
    "三聚氰胺", "DMF", "苯胺", "TDI", "MDI", "聚丙烯", "聚乙烯", "PVC",
    "石油焦", "丙烷", "乙烷", "甘油", "环氧树脂", "双酚A", "丙烯",
]

# Keywords for news classification
NEWS_SKIP_KEYWORDS = [
    "\u57fa\u51c6\u4ef7",
    "\u5546\u54c1\u62a5\u4ef7\u52a8\u6001",
    "\u5747\u5dee",
    "\u51fa\u5e93\u4e00\u89c8",
    "\u51fa\u5e93\u60c5\u51b5",
    "\u62a5\u4ef7\u4e00\u89c8",
    "\u8d77\u62cd\u4ef7",
    "\u62cd\u5356\u516c\u793a",
    "\u62cd\u5356\u4fe1\u606f",
    "\u6536\u76d8\u60c5\u51b5",
    "\u51fa\u5382\u4ef7\u683c",
    "\u6536\u76d8",
]

NEWS_CATEGORY_KEYWORDS = {
    "\u88c5\u7f6e\u68c0\u4fee": [
        "\u68c0\u4fee",
        "\u505c\u8f66",
        "\u505c\u5de5",
        "\u77ed\u505c",
        "\u91cd\u542f",
        "\u5f00\u5de5",
    ],
    "\u5b89\u5168\u4e8b\u6545": [
        "\u4e8b\u6545",
        "\u7206\u70b8",
        "\u6cc4\u6f0f",
        "\u706b\u707e",
    ],
    "\u5e02\u573a\u52a8\u6001": [
        "\u6da8",
        "\u8dcc",
        "\u4e0a\u5347",
        "\u4e0b\u964d",
        "\u4e0a\u884c",
        "\u4e0b\u884c",
        "\u9707\u8361",
        "\u504f\u5f3a",
        "\u504f\u5f31",
        "\u5927\u5e45",
    ],
    "\u4ef7\u683c\u9884\u8b66": ["\u9884\u8b66", "\u98ce\u9669", "\u8b66\u544a"],
    "\u653f\u7b56\u6cd5\u89c4": [
        "\u653f\u7b56",
        "\u6cd5\u89c4",
        "\u7a0e",
        "\u73af\u4fdd",
        "\u9650\u4ea7",
    ],
}


def _fetch_page_with_cookie(url):
    """Fetch a page from 100ppi.com, handling the HW_CHECK cookie protection."""
    try:
        import gzip

        req = Request(url, headers=HEADERS)
        resp = urlopen(req, timeout=12)
        raw = resp.read()
        if resp.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        html = raw.decode("utf-8", errors="replace")

        # 100ppi.com uses JS-based cookie check; bypass it
        if "HW_CHECK" in html and len(html) < 1000:
            value_match = re.search(r'_0x2\s*=\s*"([a-f0-9]+)"', html)
            if value_match:
                cookie_val = value_match.group(1)
                req2 = Request(
                    url, headers={**HEADERS, "Cookie": f"HW_CHECK={cookie_val}"}
                )
                resp2 = urlopen(req2, timeout=12)
                raw2 = resp2.read()
                if resp2.headers.get("Content-Encoding") == "gzip":
                    raw2 = gzip.decompress(raw2)
                html = raw2.decode("utf-8", errors="replace")
        return html
    except Exception as e:
        print(f"    [ERROR] fetch page {url}: {e}")
        return ""


def parse_mprice_list(html):
    """解析报价中心(plist)页面：取最新交易日全部厂家报价的中位数作为参考价。"""
    import statistics as _st

    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", html, re.S)
    samples = []
    for r in rows:
        m = re.search(r"([\d,]+(?:\.\d+)?)\s*元/吨", r)
        d = re.search(r"(20\d{2}-\d{2}-\d{2})", r)
        if m and d:
            samples.append((d.group(1), float(m.group(1).replace(",", ""))))
    if not samples:
        return None
    latest = max(x[0] for x in samples)
    vals = [v for dd, v in samples if dd == latest]
    return {
        "date": latest,
        "samples": len(vals),
        "median": round(_st.median(vals), 2),
        "min": min(vals),
        "max": max(vals),
    }


def fetch_mprice_prices(cfg_map, existing=None):
    """按报价中心(plist)抓厂家挂牌价，取当日中位价。

    参数 cfg_map: {品种名: plist 品类 id}
    返回 {品种名: price dict}，与 vane 抓取结果同结构。
    """
    existing_map = {}
    if existing:
        for it in (
            existing.get("products", [])
            + existing.get("rawMaterials", [])
            + existing.get("intermediates", [])
        ):
            if it.get("name"):
                existing_map[it["name"]] = it.get("price")

    out = {}
    for name, pid in (cfg_map or {}).items():
        try:
            url = "https://www.100ppi.com/mprice/plist-1-%s-1.html" % pid
            html = _fetch_page_with_cookie(url)
            if not html:
                print("    [SKIP] %s (mprice): empty page" % name)
                continue
            r = parse_mprice_list(html)
            if not r:
                print("    [SKIP] %s (mprice): no quote rows" % name)
                continue
            price = r["median"]
            prev = existing_map.get(name)
            change = round(price - prev, 2) if prev else 0.0
            pct = round(change / prev * 100, 2) if prev else 0.0
            out[name] = {
                "price": price,
                "change": change,
                "changePct": pct,
                "weekPct": 0.0,
                "trend": "up" if change > 0 else ("down" if change < 0 else "flat"),
            }
            print(
                "    [OK] %s(mprice): %s 中位价 / %d 条报价 %s / 区间 %s-%s"
                % (name, price, r["samples"], r["date"], r["min"], r["max"])
            )
        except Exception as e:
            print("    %s (mprice): ERROR %s" % (name, e))
        time.sleep(0.2)
    return out


def _classify_news(title):
    """Classify a news title into a category."""
    for category, keywords in NEWS_CATEGORY_KEYWORDS.items():
        if any(kw in title for kw in keywords):
            return category
    return "\u884c\u4e1a\u5feb\u8baf"


def _match_commodity(title):
    """Match a news title to one of Taihua's tracked commodities."""
    for name in PRODUCT_META.keys():
        if name in title:
            return name
    return ""


def _parse_news_items(html, commodity_hint, today_str):
    """Parse news <li> blocks from a 100ppi list page.

    Each item looks like:
      <li>[<a ...>分类</a>] <a href=".../news/detail-20261211-6626271.html" ...>标题</a>
          ↑ <span>2026-12-11 17:12</span></li>
    """
    items = []
    # Split by <li> to keep title / tag / time together
    for block in re.split(r"<li[^>]*>", html):
        m = re.search(
            r'href="((?:https?://www\.100ppi\.com)?/news/detail-\d{8}-\d+\.html)"[^>]*>(.*?)</a>',
            block,
            re.S,
        )
        if not m:
            continue
        link, title_raw = m.group(1), m.group(2)
        title = re.sub(r"<[^>]+>", "", title_raw)
        title = title.replace("&nbsp;", " ").replace("&amp;", "&").strip()
        if len(title) < 8:
            continue

        date_match = re.search(r"detail-(\d{8})-", link)
        if not date_match:
            continue
        ds = date_match.group(1)
        date_formatted = f"{ds[:4]}-{ds[4:6]}-{ds[6:8]}"

        # 丢弃过旧新闻
        if date_formatted < today_str:
            days_old = (
                datetime.strptime(today_str, "%Y-%m-%d")
                - datetime.strptime(date_formatted, "%Y-%m-%d")
            ).days
            if days_old > NEWS_MAX_AGE_DAYS:
                continue

        if any(kw in title for kw in NEWS_SKIP_KEYWORDS):
            continue

        tm = re.search(r"<span[^>]*>\s*(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2})\s*</span>", block)
        time_str = tm.group(1)[11:16] if tm else ""

        tag_m = re.search(r">([\u4e00-\u9fa5]{2,6})</a>\]", block)
        source_tag = tag_m.group(1) if tag_m else ""

        full_url = link if link.startswith("http") else "https://www.100ppi.com" + link
        commodity = commodity_hint or _match_commodity(title)
        priority = any(kw in title for kw in NEWS_PRIORITY_KEYWORDS)

        items.append(
            {
                "date": date_formatted,
                "time": time_str,
                "category": _classify_news(title),
                "title": title,
                "url": full_url,
                "commodity": commodity,
                "sourceTag": source_tag,
                "priority": priority,
                "autoFetched": True,
            }
        )
    return items


# ==================== Mysteel Gas Prices (液氧 / 液氮) ====================

MYSTEEL_GAS_URL = "https://www.mysteel.com/oilchem/gyqt/"

MYSTEEL_GAS_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9",
}


def fetch_mysteel_gases():
    """抓取 mysteel 工业气体频道的液氧/液氮区域报价。

    返回 {name: {price, change, changePct, weekPct, trend, region}}，失败返回 {}。
    该源为区域代表价（液氧-河北、液氮-山东），失败不影响其他品种。
    """
    import gzip

    try:
        req = Request(MYSTEEL_GAS_URL, headers=MYSTEEL_GAS_HEADERS)
        with urlopen(req, timeout=20) as resp:
            raw = resp.read()
            if "gzip" in (resp.headers.get("Content-Encoding") or "").lower():
                raw = gzip.decompress(raw)
            html = raw.decode("utf-8", errors="replace")
    except Exception as e:
        print(f"  [WARN] mysteel gases unavailable: {e}")
        return {}

    idx = html.find("主流产品市场价格")
    if idx < 0:
        print("  [WARN] mysteel price block not found")
        return {}

    seg = html[idx: idx + 8000]
    text = re.sub(r"<[^>]+>", " ", seg).replace("&nbsp;", " ")
    text = re.sub(r"\s+", " ", text)

    out = {}
    for name in ("液氧", "液氮"):
        m = re.search(
            name + r"-([\u4e00-\u9fa5]{1,6})\s+([\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)%",
            text,
        )
        if not m:
            print(f"  [WARN] mysteel {name}: not parsed")
            continue
        region = m.group(1)
        price = float(m.group(2))
        change = float(m.group(3))
        pct = float(m.group(4))
        trend = "up" if pct > 0.01 else "down" if pct < -0.01 else "flat"
        out[name] = {
            "price": price,
            "change": change,
            "changePct": pct,
            "weekPct": 0.0,
            "trend": trend,
            "region": region,
        }
        print(f"  [OK] {name}({region}): {price} ({pct:+.2f}%)")
    return out


def fetch_news(existing_news, max_items=NEWS_MAX_ITEMS):
    """
    Fetch chemical industry news from 100ppi.com.

    Sources:
      1) 化工频道全量动态（多页，时间倒序，含装置检修/安全事故快讯）
      2) 太化产品专属新闻页

    Keeps priority news (检修/事故/开停工) in addition to latest headlines.
    Merges auto-fetched news with existing manually-added news.
    """
    print("  Fetching chemical industry news from 100ppi.com...")

    today_str = datetime.now().strftime("%Y-%m-%d")
    all_news = []

    sources = [("", u) for u in NEWS_CHANNEL_PAGES]
    sources += [(name, u) for name, u in NEWS_COMMODITY_PAGES.items()]

    for commodity, url in sources:
        label = commodity or u"\u5316\u5de5\u9891\u9053"
        try:
            html = _fetch_page_with_cookie(url)
            if not html:
                print(f"    [SKIP] {label}")
                continue
            items = _parse_news_items(html, commodity, today_str)
            all_news.extend(items)
            print(f"    {label}: {len(items)} items")
        except Exception as e:
            print(f"    {label}: ERROR - {e}")
        time.sleep(0.2)

    # Deduplicate by title (later sources may repeat channel items)
    seen = set()
    unique_auto = []
    for n in all_news:
        if n["title"] in seen:
            continue
        seen.add(n["title"])
        unique_auto.append(n)

    # Date descending
    unique_auto.sort(key=lambda x: (x["date"], x.get("time", "")), reverse=True)

    # 相关性过滤：只保留与本单位品种相关的新闻；
    # 未点名品种的行业级检修/事故/政策类快讯仍保留，点名其它品种的直接丢弃
    tracked = list(PRODUCTS_ORDER) + list(RAW_MATERIALS_ORDER) + list(INTERMEDIATES_ORDER)
    our_kw = set()
    for _p in tracked:
        for _kw in PRODUCT_NEWS_ALIASES.get(_p, [_p]):
            our_kw.add(_kw)

    # 本单位在产/在用的品种名，即便出现在「其它化工品」清单里也不应被误杀
    other_kw = [k for k in OTHER_COMMODITIES if k not in our_kw]

    def _relevant(item):
        _t = item["title"]
        if any(k in _t for k in our_kw):
            return True
        if any(k in _t for k in other_kw):
            return False
        return bool(item.get("priority"))

    _before = len(unique_auto)
    unique_auto = [n for n in unique_auto if _relevant(n)]
    print(f"    Relevance filter: {_before} -> {len(unique_auto)} items")

    # Priority items (装置检修 / 安全事故 / 开停工) are always kept
    priority_items = [n for n in unique_auto if n.get("priority")][:NEWS_MAX_PRIORITY]
    priority_titles = {n["title"] for n in priority_items}

    # Fill the rest with latest headlines
    rest = [n for n in unique_auto if n["title"] not in priority_titles]
    rest = rest[: max(0, max_items - len(priority_items))]

    picked = priority_items + rest
    picked.sort(key=lambda x: (x["date"], x.get("time", "")), reverse=True)

    # Separate manual news (no autoFetched flag) from existing
    manual_news = [n for n in (existing_news or []) if not n.get("autoFetched")]

    manual_titles = {n.get("title", "") for n in manual_news}
    auto_filtered = [n for n in picked if n["title"] not in manual_titles]

    merged = manual_news + auto_filtered
    print(
        f"  News: {len(manual_news)} manual + {len(auto_filtered)} auto-fetched "
        f"({len(priority_items)} priority) = {len(merged)} total"
    )
    return merged


def build_data(prices, existing, news_items=None):
    """Build the final data structure"""
    existing_prices = {}
    if existing:
        for item in (
            existing.get("products", [])
            + existing.get("rawMaterials", [])
            + existing.get("intermediates", [])
        ):
            existing_prices[item["name"]] = item
        for line in existing.get("profitLines", []):
            for rm in line.get("rawMaterials", []):
                if rm["label"] not in existing_prices:
                    existing_prices[rm["label"]] = {"price": rm["price"]}

    def build_item(name):
        meta = PRODUCT_META.get(name)
        if not meta:
            return None
        p = prices.get(name)
        if not p:
            if name in existing_prices:
                p = existing_prices[name]
                print(f"  [FALLBACK] {name}: using last={p.get('price', '?')}")
            else:
                print(f"  [SKIP] {name}: no data")
                return None
        return {
            "name": name,
            "formula": meta["formula"],
            "price": p["price"],
            "unit": meta["unit"],
            "change": p.get("change", 0),
            "changePct": p.get("changePct", 0),
            "weekPct": p.get("weekPct", 0),
            "trend": p.get("trend", "flat"),
            "tag": meta["tag"],
        }

    products = [item for item in (build_item(n) for n in PRODUCTS_ORDER) if item]
    rawMaterials = [
        item for item in (build_item(n) for n in RAW_MATERIALS_ORDER) if item
    ]
    intermediates = [
        item for item in (build_item(n) for n in INTERMEDIATES_ORDER) if item
    ]

    # Update profit lines with fetched prices
    profit_lines = []
    for line in PROFIT_LINES:
        line_copy = dict(line)

        price_key = PROFIT_LINE_PRICE_MAP.get(line_copy["name"])
        if price_key and price_key in prices:
            line_copy["productPrice"] = prices[price_key]["price"]

        raw_map = PROFIT_LINE_RAW_MAP.get(line_copy["name"], [])
        new_raws = []
        for rm in line_copy["rawMaterials"]:
            rm_copy = dict(rm)
            for label, pkey in raw_map:
                if rm_copy["label"] == label:
                    if pkey and pkey in prices:
                        rm_copy["price"] = prices[pkey]["price"]
                    elif label in existing_prices:
                        rm_copy["price"] = existing_prices[label].get(
                            "price", rm_copy["price"]
                        )
                    break
            new_raws.append(rm_copy)
        line_copy["rawMaterials"] = new_raws
        profit_lines.append(line_copy)

    # Generate AI analysis
    print("  [AI] Generating analysis...")
    data_for_ai = dict(existing or {})
    data_for_ai["profitLines"] = profit_lines
    ai_analysis = generate_ai_analysis(prices, data_for_ai)

    return {
        "lastUpdate": datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S"),
        "products": products,
        "rawMaterials": rawMaterials,
        "intermediates": intermediates,
        "defaultCosts": DEFAULT_COSTS,
        "profitLines": profit_lines,
        "peerPlants": PEER_PLANTS,
        "news": news_items,
        "aiAnalysis": ai_analysis,
    }


# ==================== Main ====================


# ==================== 多单位支持 ====================

UNIT_CONFIGS = {
    "syhg": {
        "meta": {
            "乙二醇": {"formula": "C2H6O2", "unit": "元/吨", "tag": "product"},
            "甲醇": {"formula": "CH4O", "unit": "元/吨", "tag": "raw"},
            "液氨": {"formula": "NH3(l)", "unit": "元/吨", "tag": "raw"},
            "液氮": {"formula": "N2(l)", "unit": "元/吨", "tag": "raw"},
            "32%氢氧化钠": {"formula": "NaOH 32%·近似", "unit": "元/吨", "tag": "raw"},
            "动力煤": {"formula": "Coal", "unit": "元/吨", "tag": "raw"},
            "硫酸铵": {"formula": "(NH4)2SO4", "unit": "元/吨", "tag": "mid"},
            "硫磺": {"formula": "S", "unit": "元/吨", "tag": "mid"},
            "液氧": {"formula": "O2(l)", "unit": "元/吨", "tag": "mid"},
        },
        "products": ["乙二醇"],
        "raw": ["甲醇", "液氨", "液氮", "32%氢氧化钠", "动力煤"],
        "mid": ["硫酸铵", "硫磺", "液氧"],
        "vane": {
            "乙二醇": {
                "url": "https://www.100ppi.com/vane/detail-222.html",
                "vid": 222,
            },
            "甲醇": {"url": "https://www.100ppi.com/vane/detail-817.html", "vid": 817},
            "液氨": {"url": "https://www.100ppi.com/vane/detail-965.html", "vid": 965},
            "32%氢氧化钠": {
                "url": "https://www.100ppi.com/vane/detail-368.html",
                "vid": 368,
            },
            "动力煤": {"url": "https://www.100ppi.com/vane/detail-369.html", "vid": 369},
            "硫酸铵": {"url": "https://www.100ppi.com/vane/detail-741.html", "vid": 741},
            "硫磺": {"url": "https://www.100ppi.com/vane/detail-427.html", "vid": 427},
        },
        "subsite": {},
        "news": {
            "乙二醇": "https://www.100ppi.com/news/list-14--448-1.html",
            "甲醇": "https://www.100ppi.com/news/list-14--397-1.html",
            "液氨": "https://www.100ppi.com/news/list-14--524-1.html",
            "硫酸铵": "https://www.100ppi.com/news/list-14--567-1.html",
            "硫磺": "https://www.100ppi.com/news/list-14--404-1.html",
        },
        "peer_plants": [
            {"name": "阳煤平定化工", "location": "山西阳泉", "products": ["乙二醇", "甲醇"], "capacity": "煤制乙二醇装置", "status": "与寿阳同属阳煤体系，煤制乙二醇路线一致。", "note": "同集团兄弟单位，乙二醇外销区域重叠，价格协同为主。"},
            {"name": "内蒙古易高煤化", "location": "内蒙古鄂尔多斯", "products": ["乙二醇", "甲醇"], "capacity": "煤制乙二醇规模化装置", "status": "成本受煤价影响大，负荷随乙二醇加工差调整。", "note": "西北货源经铁路进入华北，压制山西乙二醇出厂价。"},
            {"name": "山西焦化（甲醇）", "location": "山西临汾", "products": ["甲醇", "焦炭"], "capacity": "焦炉煤气制甲醇", "status": "甲醇随焦炉负荷联动，外销量波动明显。", "note": "同省甲醇主要供应方，寿阳甲醇采购比价对象。"}
        ,
            {"name": "新疆天业（集团）", "location": "新疆石河子", "products": ["煤制乙二醇", "PVC", "烧碱"], "capacity": "乙二醇 60 万吨/年级，PVC 与烧碱一体化", "status": "煤制乙二醇主力产能，装置长周期运行，成本受当地煤价影响大。", "note": "西北货源经铁路进入华北，是压制山西乙二醇出厂价的外埠变量。"},
            {"name": "河南能源化工集团（义马）", "location": "河南义马", "products": ["乙二醇", "甲醇", "醋酸"], "capacity": "煤制乙二醇与甲醇联产", "status": "煤化工一体化园区，乙二醇负荷随加工差调整。", "note": "华中最近的外埠供应方，寿阳乙二醇外销半径与其重叠。"},
            {"name": "山西潞宝集团", "location": "山西潞城", "products": ["焦炭", "甲醇", "乙二醇"], "capacity": "焦化-化产-乙二醇一体化", "status": "焦炉煤气制甲醇与乙二醇联产，负荷跟焦炉联动。", "note": "同省同业，甲醇与乙二醇现货报价是寿阳比价对象。"}],
        "data_file": "data-syhg.json",
        "history_file": "price_history_syhg.json",
    },
    # ===== 潞安化工集团 · 煤基清洁能源（180 万吨/年煤制油）=====
    "mjqj": {
        "meta": {
            "石脑油": {"formula": "Naphtha", "unit": "元/吨", "tag": "product"},
            "柴油": {"formula": "0# Diesel", "unit": "元/吨", "tag": "product"},
            "液化气": {"formula": "LPG", "unit": "元/吨", "tag": "product"},
            "动力煤": {"formula": "Coal", "unit": "元/吨", "tag": "raw"},
            "硫磺": {"formula": "S", "unit": "元/吨", "tag": "mid"},
            "硫酸铵": {"formula": "(NH4)2SO4", "unit": "元/吨", "tag": "mid"},
        },
        "products": ["石脑油", "柴油", "液化气"],
        "raw": ["动力煤"],
        "mid": ["硫磺", "硫酸铵"],
        "vane": {
            "石脑油": {"url": "https://www.100ppi.com/vane/detail-882.html", "vid": 882},
            "柴油": {"url": "https://www.100ppi.com/vane/detail-490.html", "vid": 490},
            "液化气": {"url": "https://www.100ppi.com/vane/detail-158.html", "vid": 158},
            "动力煤": {"url": "https://www.100ppi.com/vane/detail-369.html", "vid": 369},
            "硫磺": {"url": "https://www.100ppi.com/vane/detail-427.html", "vid": 427},
            "硫酸铵": {"url": "https://www.100ppi.com/vane/detail-741.html", "vid": 741},
        },
        "subsite": {},
        "news": {
            "硫磺": "https://www.100ppi.com/news/list-14--404-1.html",
            "硫酸铵": "https://www.100ppi.com/news/list-14--567-1.html",
        },
        "peer_plants": [
            {"name": "神华宁煤煤制油分公司", "location": "宁夏银川", "products": ["煤基柴油", "石脑油", "液化气", "费托蜡"], "capacity": "400 万吨/年煤制油（全球单套最大）", "status": "多系列装置满负荷运行，产品以西北与华北为主。", "note": "国内煤制油龙头，石脑油与煤基柴油的定价基准主要参照其出厂价。"},
            {"name": "兖矿榆林未来能源", "location": "陕西榆林", "products": ["煤基柴油", "石脑油", "费托蜡"], "capacity": "100 万吨/年煤间接液化", "status": "装置稳定运行，石脑油多供周边乙烯装置。", "note": "陕北煤制油基地，与潞安在石脑油外销半径上有重叠。"},
            {"name": "内蒙古伊泰煤制油", "location": "内蒙古鄂尔多斯", "products": ["煤基柴油", "石脑油", "液化气"], "capacity": "16 万吨/年示范装置稳定扩产", "status": "示范线运行多年，产品主销蒙陕。", "note": "同路线竞争者，柴油与石脑油价差是主要比较口径。"}
        ,
            {"name": "潞安煤基合成油公司", "location": "山西长治", "products": ["煤基柴油", "石脑油", "费托蜡", "液化气"], "capacity": "16 万吨/年煤基合成油示范装置", "status": "与本单位同园区，产品结构与煤基清洁能源高度重叠。", "note": "同集团内部单位，石脑油与柴油外销口径需与本单位统一。"},
            {"name": "大唐多伦煤化工", "location": "内蒙古锡林郭勒", "products": ["聚丙烯", "石脑油", "液化气"], "capacity": "煤制烯烃一体化", "status": "装置负荷稳定，石脑油主要自用与外销结合。", "note": "蒙东同业，液化气与石脑油外销价格常被用作区域参考。"},
            {"name": "新疆广汇新能源", "location": "新疆哈密", "products": ["煤制油", "LNG", "石脑油"], "capacity": "煤制油与 LNG 联产", "status": "煤制油装置长周期运行，产品外运以铁路为主。", "note": "西北煤制油主力，柴油与石脑油报价影响全国比价。"}],
        "data_file": "data-mjqj.json",
        "history_file": "price_history_mjqj.json",
    },
    # ===== 潞安化工集团 · 特种溶剂化学品（NMP 产业链）=====
    "tcrj": {
        "meta": {
            "N-甲基吡咯烷酮": {"formula": "C5H9NO", "unit": "元/吨", "tag": "product"},
            "甲醇": {"formula": "CH4O", "unit": "元/吨", "tag": "raw"},
        },
        "products": ["N-甲基吡咯烷酮"],
        "raw": ["甲醇"],
        "mid": [],
        "vane": {
            "N-甲基吡咯烷酮": {
                "url": "https://www.100ppi.com/vane/detail-1365.html",
                "vid": 1365,
            },
            "甲醇": {"url": "https://www.100ppi.com/vane/detail-817.html", "vid": 817},
        },
        "subsite": {},
        "news": {"甲醇": "https://www.100ppi.com/news/list-14--397-1.html"},
        "peer_plants": [
            {"name": "迈奇化学", "location": "山东菏泽", "products": ["N-甲基吡咯烷酮", "γ-丁内酯"], "capacity": "NMP 产能居国内前列", "status": "电子级与工业级并行，配套锂电客户。", "note": "国内 NMP 主要供应方，其出厂价是行业报价基准。"},
            {"name": "安徽海兴化工", "location": "安徽安庆", "products": ["N-甲基吡咯烷酮", "GBL"], "capacity": "GBL-NMP 一体化", "status": "装置负荷随锂电排产波动。", "note": "华东 NMP 主要竞争者，价格战时期率先降价。"},
            {"name": "山东长信化学科技", "location": "山东滨州", "products": ["N-甲基吡咯烷酮", "2-吡咯烷酮"], "capacity": "多套 NMP 装置", "status": "医药级与工业级双线。", "note": "与特种溶剂公司在医药中间体客户上正面竞争。"}
        ,
            {"name": "巴斯夫（中国）", "location": "上海 / 南京", "products": ["N-甲基吡咯烷酮", "γ-丁内酯"], "capacity": "电子级 NMP 进口与本地化生产并行", "status": "高端电子级市场主导，价格显著高于国产工业级。", "note": "特种溶剂公司电子级产品的主要对标与替代对象。"},
            {"name": "山东明化新材料", "location": "山东济南", "products": ["N-甲基吡咯烷酮", "2-吡咯烷酮"], "capacity": "医药级 NMP 多套装置", "status": "医药中间体客户为主，产品质量稳定性要求高。", "note": "医药级客户与本单位重叠，报价常被客户用来压价。"},
            {"name": "江苏钟山化工", "location": "江苏南京", "products": ["γ-丁内酯", "2-吡咯烷酮", "NMP"], "capacity": "GBL 与吡咯烷酮一体化", "status": "GBL 自用与外销并行，NMP 由 GBL 延伸。", "note": "华东 GBL-NMP 一体化代表，原料自给使其抗价格战能力更强。"}],
        "data_file": "data-tcrj.json",
        "history_file": "price_history_tcrj.json",
    },
    # ===== 潞安化工集团 · 潞安焦化（焦化 + 化产回收）=====
    "lajh": {
        "meta": {
            "焦炭": {"formula": "Coke", "unit": "元/吨", "tag": "product"},
            "炼焦煤": {"formula": "Coking coal", "unit": "元/吨", "tag": "raw"},
            "煤焦油": {"formula": "Coal tar", "unit": "元/吨", "tag": "mid"},
            "硫酸铵": {"formula": "(NH4)2SO4", "unit": "元/吨", "tag": "mid"},
            "硫磺": {"formula": "S", "unit": "元/吨", "tag": "mid"},
            "甲醇": {"formula": "CH4O", "unit": "元/吨", "tag": "mid"},
        },
        "products": ["焦炭"],
        "raw": ["炼焦煤"],
        "mid": ["煤焦油", "硫酸铵", "硫磺", "甲醇"],
        "vane": {
            "焦炭": {"url": "https://www.100ppi.com/vane/detail-346.html", "vid": 346},
            "炼焦煤": {"url": "https://www.100ppi.com/vane/detail-1121.html", "vid": 1121},
            "煤焦油": {"url": "https://www.100ppi.com/vane/detail-1154.html", "vid": 1154},
            "硫酸铵": {"url": "https://www.100ppi.com/vane/detail-741.html", "vid": 741},
            "硫磺": {"url": "https://www.100ppi.com/vane/detail-427.html", "vid": 427},
            "甲醇": {"url": "https://www.100ppi.com/vane/detail-817.html", "vid": 817},
        },
        "subsite": {},
        "news": {
            "硫酸铵": "https://www.100ppi.com/news/list-14--567-1.html",
            "硫磺": "https://www.100ppi.com/news/list-14--404-1.html",
        },
        "peer_plants": [
            {"name": "山西焦化", "location": "山西临汾", "products": ["焦炭", "煤焦油", "粗苯", "硫酸铵"], "capacity": "焦炭产能 300 万吨/年级", "status": "化产回收配套完整，焦炭主供华北钢厂。", "note": "山西焦化龙头，焦炭与煤焦油报价是省内风向标。"},
            {"name": "美锦能源", "location": "山西太原", "products": ["焦炭", "煤焦油", "焦炉煤气"], "capacity": "焦炭产能千万吨级", "status": "焦炉煤气制氢与 LNG 延伸，化产深加工比例高。", "note": "太原周边最大焦化集团，与潞安焦化在焦炭外销半径上重叠。"},
            {"name": "山西阳光焦化", "location": "山西河津", "products": ["焦炭", "煤焦油", "粗苯"], "capacity": "焦炭产能 500 万吨/年级", "status": "环保限产执行严格，开工率随秋冬季政策波动。", "note": "晋南焦化主力，煤焦油与硫酸铵价格联动明显。"}
        ,
            {"name": "山西潞宝集团", "location": "山西潞城", "products": ["焦炭", "煤焦油", "粗苯", "甲醇"], "capacity": "焦炭千万吨级、化产深加工配套", "status": "焦化与化产一体化，甲醇与乙二醇向下游延伸。", "note": "同省最大焦化集团之一，焦炭与煤焦油报价对潞安焦化影响直接。"},
            {"name": "孝义鹏飞集团", "location": "山西孝义", "products": ["焦炭", "焦炉煤气", "氢气"], "capacity": "焦炭产能千万吨级", "status": "焦炉煤气制氢与 LNG 延伸，环保限产执行严格。", "note": "晋中焦化主力，秋冬季限产时焦炭价格弹性最大。"},
            {"name": "河北旭阳集团", "location": "河北邢台", "products": ["焦炭", "煤焦油", "苯加氢"], "capacity": "焦炭产能千万吨级、化产回收完整", "status": "化产深加工比例高，粗苯自用制纯苯。", "note": "华北焦化龙头，跨省货源直接影响山西焦炭外销价。"}],
        "data_file": "data-lajh.json",
        "history_file": "price_history_lajh.json",
    },
    # ===== 潞安化工集团 · 天脊集团（复肥厂 / 应化公司）=====
    "tj": {
        "meta": {
            "硝酸": {"formula": "HNO3", "unit": "元/吨", "tag": "product"},
            "硝酸铵": {"formula": "NH4NO3", "unit": "元/吨", "tag": "product"},
            "尿素": {"formula": "CH4N2O", "unit": "元/吨", "tag": "product"},
            "液氨": {"formula": "NH3(l)", "unit": "元/吨", "tag": "raw"},
            "硫酸": {"formula": "H2SO4", "unit": "元/吨", "tag": "raw"},
            "磷酸": {"formula": "H3PO4", "unit": "元/吨", "tag": "raw"},
            "磷酸一铵": {"formula": "NH4H2PO4", "unit": "元/吨", "tag": "mid"},
        },
        "products": ["硝酸", "硝酸铵", "尿素"],
        "raw": ["液氨", "硫酸", "磷酸"],
        "mid": ["磷酸一铵"],
        "vane": {
            "硝酸": {"url": "https://www.100ppi.com/vane/detail-723.html", "vid": 723},
            "硝酸铵": {"url": "https://www.100ppi.com/vane/detail-967.html", "vid": 967},
            "尿素": {"url": "https://www.100ppi.com/vane/detail-89.html", "vid": 89},
            "液氨": {"url": "https://www.100ppi.com/vane/detail-965.html", "vid": 965},
            "硫酸": {"url": "https://www.100ppi.com/vane/detail-236.html", "vid": 236},
            "磷酸": {"url": "https://www.100ppi.com/vane/detail-709.html", "vid": 709},
            "磷酸一铵": {"url": "https://www.100ppi.com/vane/detail-785.html", "vid": 785},
        },
        "subsite": {},
        "news": {
            "液氨": "https://www.100ppi.com/news/list-14--524-1.html",
            "硝酸": "https://www.100ppi.com/news/list-14--928-1.html",
            "硫酸": "https://www.100ppi.com/news/list-14--515-1.html",
        },
        "peer_plants": [
            {"name": "四川金象赛瑞化工", "location": "四川眉山", "products": ["硝酸铵", "硝酸", "三聚氰胺"], "capacity": "硝基化工与三聚氰胺一体化", "status": "硝酸铵主供民爆与硝基肥客户。", "note": "国内硝酸铵主要供应方，天脊硝铵外销价与其高度联动。"},
            {"name": "陕西兴化集团", "location": "陕西兴平", "products": ["硝酸铵", "合成氨", "硝酸"], "capacity": "硝铵产能北方前列", "status": "装置稳定，主供西北民爆市场。", "note": "北方硝铵同业，与天脊在民爆客户上直接竞争。"},
            {"name": "河南晋开化工", "location": "河南开封", "products": ["硝酸", "硝酸铵", "尿素", "复合肥"], "capacity": "硝基复合肥配套", "status": "硝酸与硝基肥联产，负荷随农需调整。", "note": "中原硝基肥同业，与天脊复肥在中原市场重叠。"}
        ,
            {"name": "云天化集团", "location": "云南昆明", "products": ["硝酸铵", "复合肥", "尿素", "磷酸一铵"], "capacity": "磷复肥与硝基肥全国前列", "status": "磷矿-磷酸-磷肥一体化，成本优势明显。", "note": "全国磷复肥龙头，天脊复肥与硝基肥在南方市场与其正面竞争。"},
            {"name": "湖北宜化集团", "location": "湖北宜昌", "products": ["尿素", "硝酸铵", "PVC"], "capacity": "煤化工与磷化工并行", "status": "装置分布湖北、新疆、内蒙，硝铵主供华中民爆。", "note": "华中硝铵与尿素同业，天脊硝铵南下时与其价格直接冲突。"},
            {"name": "鲁西化工集团", "location": "山东聊城", "products": ["硝酸", "硝基复合肥", "尿素", "己内酰胺"], "capacity": "化工新材料园区一体化", "status": "硝酸与硝基肥联产，配套热电与自备码头。", "note": "华东硝基肥主力，天脊复肥在华北与其价差收敛较快。"}],
        "data_file": "data-tj.json",
        "history_file": "price_history_tj.json",
    },
    # ===== 丰喜泉稷（焦炉煤气制尿素 / LNG）=====
    "fxqj": {
        "meta": {
            "尿素": {"formula": "CH4N2O", "unit": "元/吨", "tag": "product"},
            "液化天然气": {"formula": "LNG", "unit": "元/吨", "tag": "product"},
            "液氨": {"formula": "NH3(l)", "unit": "元/吨", "tag": "product"},
            "动力煤": {"formula": "Coal", "unit": "元/吨", "tag": "raw"},
            "硫酸铵": {"formula": "(NH4)2SO4", "unit": "元/吨", "tag": "mid"},
        },
        "products": ["尿素", "液化天然气", "液氨"],
        "raw": ["动力煤"],
        "mid": ["硫酸铵"],
        "vane": {
            "尿素": {"url": "https://www.100ppi.com/vane/detail-89.html", "vid": 89},
            "液化天然气": {"url": "https://www.100ppi.com/vane/detail-897.html", "vid": 897},
            "液氨": {"url": "https://www.100ppi.com/vane/detail-965.html", "vid": 965},
            "动力煤": {"url": "https://www.100ppi.com/vane/detail-369.html", "vid": 369},
            "硫酸铵": {"url": "https://www.100ppi.com/vane/detail-741.html", "vid": 741},
        },
        "subsite": {},
        "news": {"液氨": "https://www.100ppi.com/news/list-14--524-1.html"},
        "peer_plants": [
            {"name": "河南心连心化学工业集团", "location": "河南新乡", "products": ["尿素", "合成氨", "二甲醚"], "capacity": "尿素产能居行业前列（公开资料约 300 万吨/年）", "status": "持续技改扩产，煤头成本控制能力行业领先。", "note": "晋东南尿素外销的主要竞争来源，对泉稷尿素出厂价形成直接压制。"},
            {"name": "阳煤丰喜肥业（集团）", "location": "山西运城", "products": ["尿素", "三聚氰胺", "甲醇"], "capacity": "多套尿素装置分布平陆、临猗等地", "status": "与泉稷同属丰喜体系，园区内煤气化平台共用。", "note": "同集团兄弟单位，价格策略通常协同，避免内部杀价。"},
            {"name": "晋能控股装备制造集团（天源化工）", "location": "山西晋城", "products": ["尿素", "合成氨", "甲醇"], "capacity": "无烟煤制尿素为主", "status": "晋城无烟煤基地配套，开工率随煤价与农需波动。", "note": "同处晋东南，尿素与液氨调价节奏与泉稷高度相关。"}
        ,
            {"name": "山西兰花科技创业", "location": "山西晋城", "products": ["尿素", "甲醇", "己内酰胺"], "capacity": "无烟煤制尿素多套装置", "status": "尿素为主、甲醇随行情调节，晋城煤化工代表。", "note": "晋东南尿素同业，与泉稷在河南、河北外销市场竞争。"},
            {"name": "中煤鄂尔多斯能源化工", "location": "内蒙古鄂尔多斯", "products": ["尿素", "LNG", "甲醇"], "capacity": "煤制尿素与 LNG 联产", "status": "装置规模大，外运以铁路与港口下水为主。", "note": "西北尿素主力，港口下水价影响华北出厂价天花板。"},
            {"name": "河南晋开化工", "location": "河南开封", "products": ["尿素", "复合肥", "硝酸铵"], "capacity": "煤头尿素联产复合肥", "status": "复合肥内耗尿素，外销比例随农需季节变化。", "note": "中原同业，泉稷尿素南下时与其价差是关键判断指标。"}],
        "data_file": "data-fxqj.json",
        "history_file": "price_history_fxqj.json",
    },
    # ===== 丰喜平陆（三聚氰胺 / 尿素）=====
    "fxpl": {
        "meta": {
            "三聚氰胺": {"formula": "C3H6N6", "unit": "元/吨", "tag": "product"},
            "尿素": {"formula": "CH4N2O", "unit": "元/吨", "tag": "product"},
            "动力煤": {"formula": "Coal", "unit": "元/吨", "tag": "raw"},
        },
        "products": ["三聚氰胺", "尿素"],
        "raw": ["动力煤"],
        "mid": [],
        "vane": {
            "三聚氰胺": {"url": "https://www.100ppi.com/vane/detail-559.html", "vid": 559},
            "尿素": {"url": "https://www.100ppi.com/vane/detail-89.html", "vid": 89},
            "动力煤": {"url": "https://www.100ppi.com/vane/detail-369.html", "vid": 369},
        },
        "subsite": {},
        "news": {},
        "peer_plants": [
            {"name": "四川金象赛瑞化工", "location": "四川眉山", "products": ["三聚氰胺", "尿素", "硝酸铵"], "capacity": "三聚氰胺产能居国内前列", "status": "常压法工艺，出口占比高，价格跟随出口订单波动。", "note": "国内三聚氰胺价格风向标之一，平陆报价通常参考其出厂价。"},
            {"name": "山东合力泰化工", "location": "山东淄博", "products": ["三聚氰胺", "尿素"], "capacity": "多套三聚氰胺装置", "status": "装置运行稳定，主要供应华东板材与浸渍纸客户。", "note": "华东市场主要供应方，与山西货源在华东形成价差竞争。"},
            {"name": "河南中原大化", "location": "河南濮阳", "products": ["尿素", "三聚氰胺"], "capacity": "煤头尿素联产三聚氰胺", "status": "装置负荷随天然气与煤价调整。", "note": "中原地区同业，运输半径与平陆部分重叠。"}
        ,
            {"name": "河南骏化发展", "location": "河南驻马店", "products": ["三聚氰胺", "尿素", "DMF"], "capacity": "三聚氰胺多套装置", "status": "三聚氰胺负荷随板材与出口订单波动。", "note": "中原三聚氰胺同业，与平陆在华东客户上有交叉。"},
            {"name": "山东舜天化工", "location": "山东临沂", "products": ["三聚氰胺", "尿素"], "capacity": "三聚氰胺规模化装置", "status": "装置运行稳定，主供华东板材与胶黏剂客户。", "note": "山东主力供应方，平陆货源进入华东需让出运费价差。"},
            {"name": "山西丰荷科技", "location": "山西运城", "products": ["三聚氰胺", "尿素"], "capacity": "三聚氰胺与尿素联产", "status": "与丰喜体系同区域，销售半径重叠明显。", "note": "同城同业，价格策略通常与平陆协同避免内部竞争。"}],
        "data_file": "data-fxpl.json",
        "history_file": "price_history_fxpl.json",
    },
    # ===== 丰喜临猗（尿素 / 甲醇 / 三聚氰胺）=====
    "fxly": {
        "meta": {
            "尿素": {"formula": "CH4N2O", "unit": "元/吨", "tag": "product"},
            "甲醇": {"formula": "CH4O", "unit": "元/吨", "tag": "product"},
            "三聚氰胺": {"formula": "C3H6N6", "unit": "元/吨", "tag": "product"},
            "动力煤": {"formula": "Coal", "unit": "元/吨", "tag": "raw"},
        },
        "products": ["尿素", "甲醇", "三聚氰胺"],
        "raw": ["动力煤"],
        "mid": [],
        "vane": {
            "尿素": {"url": "https://www.100ppi.com/vane/detail-89.html", "vid": 89},
            "甲醇": {"url": "https://www.100ppi.com/vane/detail-817.html", "vid": 817},
            "三聚氰胺": {"url": "https://www.100ppi.com/vane/detail-559.html", "vid": 559},
            "动力煤": {"url": "https://www.100ppi.com/vane/detail-369.html", "vid": 369},
        },
        "subsite": {},
        "news": {"甲醇": "https://www.100ppi.com/news/list-14--397-1.html"},
        "peer_plants": [
            {"name": "山西晋丰煤化工", "location": "山西晋城", "products": ["尿素", "甲醇"], "capacity": "无烟煤制尿素", "status": "以尿素为主，甲醇随行情调节负荷。", "note": "同省尿素同业，山西南部农需季调价互相观望。"},
            {"name": "陕西渭河煤化工", "location": "陕西渭南", "products": ["尿素", "甲醇", "二甲醚"], "capacity": "大型煤化工基地", "status": "装置规模大，外销半径覆盖晋南部分地区。", "note": "跨省货源进入山西南部，影响临猗尿素与甲醇的区域价差。"},
            {"name": "河南晋开化工", "location": "河南开封", "products": ["尿素", "甲醇", "复合肥"], "capacity": "煤头尿素联产", "status": "复合肥装置配套，尿素自用与外销并行。", "note": "中原同业，与临猗在甲醇现货上有交集。"}
        ,
            {"name": "山西兰花科技创业", "location": "山西晋城", "products": ["尿素", "甲醇", "己内酰胺"], "capacity": "无烟煤制尿素与甲醇", "status": "甲醇外销比例较高，随华东甲醇行情调价。", "note": "同省甲醇与尿素主要供应方，临猗报价常以其为参考。"},
            {"name": "阳煤平原化工", "location": "山东德州", "products": ["尿素", "甲醇"], "capacity": "煤头尿素联产甲醇", "status": "装置稳定，主供鲁西北与冀东南。", "note": "山东同业，尿素跨省流动时与山西货源形成价差。"},
            {"name": "河南心连心化学工业", "location": "河南新乡", "products": ["尿素", "甲醇", "二甲醚"], "capacity": "尿素产能行业前列", "status": "一头多线柔性联产，成本控制标杆。", "note": "中原同业，其出厂价是临猗尿素定价的重要外部锚点。"}],
        "data_file": "data-fxly.json",
        "history_file": "price_history_fxly.json",
    },
    # ===== 正元氢能（合成氨 / 尿素 / 氢气）=====
    "zyqn": {
        "meta": {
            "液氨": {"formula": "NH3(l)", "unit": "元/吨", "tag": "product"},
            "尿素": {"formula": "CH4N2O", "unit": "元/吨", "tag": "product"},
            "动力煤": {"formula": "Coal", "unit": "元/吨", "tag": "raw"},
            "硫磺": {"formula": "S", "unit": "元/吨", "tag": "mid"},
        },
        "products": ["液氨", "尿素"],
        "raw": ["动力煤"],
        "mid": ["硫磺"],
        "vane": {
            "液氨": {"url": "https://www.100ppi.com/vane/detail-965.html", "vid": 965},
            "尿素": {"url": "https://www.100ppi.com/vane/detail-89.html", "vid": 89},
            "动力煤": {"url": "https://www.100ppi.com/vane/detail-369.html", "vid": 369},
            "硫磺": {"url": "https://www.100ppi.com/vane/detail-427.html", "vid": 427},
        },
        "subsite": {},
        "news": {"液氨": "https://www.100ppi.com/news/list-14--524-1.html"},
        "peer_plants": [
            {"name": "河北正元化肥（沧州正元）", "location": "河北沧州", "products": ["合成氨", "尿素"], "capacity": "园区配套合成氨装置", "status": "与正元氢能同体系，氢氨一体化布局。", "note": "同集团兄弟单位，合成氨外销与氢气供应协同。"},
            {"name": "河北东光化工", "location": "河北沧州", "products": ["尿素", "合成氨"], "capacity": "煤头尿素", "status": "冀东南主要尿素供应方。", "note": "正元氢能在冀中南液氨市场的直接竞争对手。"},
            {"name": "山西天泽煤化工", "location": "山西晋城", "products": ["尿素", "甲醇", "合成氨"], "capacity": "无烟煤制合成氨", "status": "液氨外销量较大，主要供应周边化工与脱硝客户。", "note": "液氨调价与河北货源形成跨省联动。"}
        ,
            {"name": "河北阳煤正元化工", "location": "河北石家庄", "products": ["合成氨", "尿素", "氢气"], "capacity": "合成氨与尿素一体化", "status": "与正元氢能同体系，氢气供应园区企业。", "note": "同集团兄弟单位，合成氨与液氨外销需内部协同。"},
            {"name": "山西金象煤化工", "location": "山西晋城", "products": ["合成氨", "尿素", "硝酸铵"], "capacity": "无烟煤制合成氨", "status": "液氨外销占比较高，主供化工与脱硝客户。", "note": "液氨调价与冀中南货源联动，是正元氢能的外埠比价对象。"},
            {"name": "鲁西化工集团", "location": "山东聊城", "products": ["合成氨", "尿素", "硝酸", "己内酰胺"], "capacity": "化工园区一体化", "status": "合成氨自用为主，少量外销调节区域供需。", "note": "鲁西液氨外销量虽小，但其报价影响华北液氨现货情绪。"}],
        "data_file": "data-zyqn.json",
        "history_file": "price_history_zyqn.json",
    },
    # ===== 恒通化工（烧碱 / PVC / 双氧水）=====
    "hthg": {
        "meta": {
            "烧碱": {"formula": "NaOH", "unit": "元/吨", "tag": "product"},
            "PVC树脂SG5": {"formula": "(C2H3Cl)n", "unit": "元/吨", "tag": "product"},
            "双氧水": {"formula": "H2O2", "unit": "元/吨", "tag": "product"},
            "甲醇": {"formula": "CH4O", "unit": "元/吨", "tag": "raw"},
            "动力煤": {"formula": "Coal", "unit": "元/吨", "tag": "raw"},
        },
        "products": ["烧碱", "PVC树脂SG5", "双氧水"],
        "raw": ["甲醇", "动力煤"],
        "mid": [],
        "vane": {
            "烧碱": {"url": "https://www.100ppi.com/vane/detail-368.html", "vid": 368},
            "PVC树脂SG5": {"url": "https://www.100ppi.com/vane/detail-107.html", "vid": 107},
            "双氧水": {"url": "https://www.100ppi.com/vane/detail-758.html", "vid": 758},
            "甲醇": {"url": "https://www.100ppi.com/vane/detail-817.html", "vid": 817},
            "动力煤": {"url": "https://www.100ppi.com/vane/detail-369.html", "vid": 369},
        },
        "subsite": {},
        "news": {"双氧水": "https://www.100ppi.com/news/list-14--1239-1.html"},
        "peer_plants": [
            {"name": "山东信发化工", "location": "山东聊城", "products": ["烧碱", "PVC", "氧化铝"], "capacity": "氯碱一体化超大规模", "status": "自备电厂+氧化铝消化碱氯，成本优势显著。", "note": "山东氯碱成本标杆，恒通烧碱出厂价难以明显高于其到货价。"},
            {"name": "山东滨化集团", "location": "山东滨州", "products": ["烧碱", "环氧丙烷"], "capacity": "氯碱与 PO 一体化", "status": "装置运行平稳，出口与内销并行。", "note": "鲁北烧碱主要供应方，与恒通在省内有价格竞争。"},
            {"name": "江苏华昌化工", "location": "江苏张家港", "products": ["烧碱", "复合肥", "氢气"], "capacity": "氯碱+化肥联产", "status": "氯碱负荷随 PVC 与液氯行情调整。", "note": "华东市场价格联动来源，PVC 与烧碱价差影响恒通氯碱利润。"}
        ,
            {"name": "山东海化集团", "location": "山东潍坊", "products": ["纯碱", "烧碱", "PVC"], "capacity": "盐化工一体化", "status": "原盐自给，氯碱负荷随 PVC 与液氯行情调整。", "note": "山东盐化工代表，烧碱成本优势明显，恒通难以明显溢价。"},
            {"name": "中泰化学", "location": "新疆乌鲁木齐", "products": ["PVC", "烧碱", "粘胶纤维"], "capacity": "PVC 产能全国前列", "status": "煤电一体化配套，成本处于行业低位。", "note": "西北 PVC 龙头，其到华东价格决定恒通 PVC 的价格上限。"},
            {"name": "新疆天业（集团）", "location": "新疆石河子", "products": ["PVC", "烧碱", "煤制乙二醇"], "capacity": "PVC 与烧碱大规模一体化", "status": "装置长周期运行，产品经铁路外运。", "note": "PVC 与烧碱双料竞争者，华东市场价差常由其到货成本决定。"}],
        "data_file": "data-hthg.json",
        "history_file": "price_history_hthg.json",
    },
    # ===== 齐鲁一化（尿素）=====
    "qlyh": {
        "meta": {
            "尿素": {"formula": "CH4N2O", "unit": "元/吨", "tag": "product"},
            "动力煤": {"formula": "Coal", "unit": "元/吨", "tag": "raw"},
        },
        "products": ["尿素"],
        "raw": ["动力煤"],
        "mid": [],
        "vane": {
            "尿素": {"url": "https://www.100ppi.com/vane/detail-89.html", "vid": 89},
            "动力煤": {"url": "https://www.100ppi.com/vane/detail-369.html", "vid": 369},
        },
        "subsite": {},
        "news": {},
        "peer_plants": [
            {"name": "山东华鲁恒升", "location": "山东德州", "products": ["尿素", "醋酸", "己二酸", "DMF"], "capacity": "尿素产能 200 万吨/年级", "status": "一头多线柔性联产，成本控制行业标杆。", "note": "鲁西北尿素与化工品的主要竞争者，齐鲁一化尿素价格长期跟随其调整。"},
            {"name": "山东联盟化工", "location": "山东寿光", "products": ["尿素", "复合肥", "三聚氰胺"], "capacity": "尿素与复合肥配套", "status": "复合肥内耗尿素，外销比例随季节变化。", "note": "鲁中地区同业，复合肥原料采购与齐鲁一化有交叉。"},
            {"name": "江苏灵谷化工", "location": "江苏宜兴", "products": ["尿素", "合成氨"], "capacity": "煤头尿素", "status": "装置负荷稳定，主供苏南农资。", "note": "华东尿素价格联动来源。"}
        ,
            {"name": "山东瑞星集团", "location": "山东泰安", "products": ["尿素", "复合肥", "三聚氰胺"], "capacity": "尿素与复合肥配套", "status": "复合肥装置消化部分尿素，外销随季节变化。", "note": "鲁中同业，与齐鲁一化在省内农资渠道直接竞争。"},
            {"name": "河南心连心化学工业", "location": "河南新乡", "products": ["尿素", "甲醇", "二甲醚"], "capacity": "尿素产能行业前列", "status": "成本控制行业标杆，外销半径覆盖鲁西南。", "note": "外埠主力，其出厂价决定齐鲁一化的跟价节奏。"},
            {"name": "江苏华昌化工", "location": "江苏张家港", "products": ["尿素", "复合肥", "烧碱"], "capacity": "化肥与氯碱联产", "status": "装置稳定，主供苏南与沿江农资市场。", "note": "华东同业，港口下水价与山东出厂价的价差是其竞争力来源。"}],
"data_file": "data-qlyh.json",
        "history_file": "price_history_qlyh.json",
    },
    "ys": {
        "meta": {
            "焦炭": {"formula": "Coke", "unit": "元/吨", "tag": "product"},
            "炼焦煤": {"formula": "Coking Coal", "unit": "元/吨", "tag": "raw"},
            "动力煤": {"formula": "Coal", "unit": "元/吨", "tag": "raw"},
            "煤焦油": {"formula": "Coal Tar", "unit": "元/吨", "tag": "mid"},
            "硫酸铵": {"formula": "(NH4)2SO4", "unit": "元/吨", "tag": "mid"},
        },
        "products": ["焦炭"],
        "raw": ["炼焦煤", "动力煤"],
        "mid": ["煤焦油", "硫酸铵"],
        "vane": {
            "焦炭": {"url": "https://www.100ppi.com/vane/detail-346.html", "vid": 346},
            "炼焦煤": {"url": "https://www.100ppi.com/vane/detail-1121.html", "vid": 1121},
            "动力煤": {"url": "https://www.100ppi.com/vane/detail-369.html", "vid": 369},
            "煤焦油": {"url": "https://www.100ppi.com/vane/detail-1154.html", "vid": 1154},
            "硫酸铵": {"url": "https://www.100ppi.com/vane/detail-741.html", "vid": 741},
        },
        "subsite": {},
        "news": {
            "硫酸铵": "https://www.100ppi.com/news/list-14--567-1.html",
        },
        "peer_plants": [
            {"name": "山西阳光焦化", "location": "山西河津", "products": ["焦炭", "煤焦油", "硫酸铵"], "capacity": "焦炭产能 500 万吨/年级", "status": "捣固焦炉为主，化产回收配套完整。", "note": "山西焦炭主要供应方，出厂价是区域比价基准。"},
            {"name": "山西美锦能源", "location": "山西清徐", "products": ["焦炭", "煤焦油", "焦炉煤气"], "capacity": "多座焦炉", "status": "焦化与氢能并行，负荷随焦炭利润调整。", "note": "同省同业，焦炭外销半径与羿神重叠。"},
            {"name": "河北旭阳化工", "location": "河北邢台", "products": ["焦炭", "煤焦油", "硫酸铵"], "capacity": "焦化一体化园区", "status": "化产深加工配套，外销以华北钢厂为主。", "note": "华北钢厂焦炭主要供应方，与山西货源竞争。"}
        ],
        "data_file": "data-ys.json",
        "history_file": "price_history_ys.json",
    },
    "mjjx": {
        "meta": {
            "合成氨": {"formula": "NH3", "unit": "元/吨", "tag": "product"},
            "动力煤": {"formula": "Coal", "unit": "元/吨", "tag": "raw"},
        },
        "products": ["合成氨"],
        "raw": ["动力煤"],
        "mid": [],
        "vane": {
            "合成氨": {"url": "https://www.100ppi.com/vane/detail-965.html", "vid": 965, "proxy_for": "液氨"},
            "动力煤": {"url": "https://www.100ppi.com/vane/detail-369.html", "vid": 369},
        },
        "subsite": {},
        "news": {
            "液氨": "https://www.100ppi.com/news/list-14--524-1.html",
        },
        "peer_plants": [
            {"name": "山西焦化（合成氨）", "location": "山西洪洞", "products": ["合成氨", "焦炭", "甲醇"], "capacity": "焦炉气制合成氨", "status": "焦炉气自用为主，合成氨外销随焦炉负荷波动。", "note": "同路线企业，焦炉气制氨成本是主要比较口径。"},
            {"name": "河北正元化工", "location": "河北石家庄", "products": ["合成氨", "尿素"], "capacity": "煤制合成氨大装置", "status": "成本控制较好，外销覆盖冀中南。", "note": "华北合成氨主要供应方，价格影响本地液氨。"},
            {"name": "潞安焦化", "location": "山西长治", "products": ["焦炭", "焦炉煤气"], "capacity": "焦化与化产回收", "status": "同集团焦炉气潜在供应方。", "note": "同集团内部单位，焦炉气互供关系紧密。"}
        ],
        "data_file": "data-mjjx.json",
        "history_file": "price_history_mjjx.json",
    },
    "mjhy": {
        "meta": {
            "合成氨": {"formula": "NH3", "unit": "元/吨", "tag": "product"},
            "尿素": {"formula": "CH4N2O", "unit": "元/吨", "tag": "product"},
            "动力煤": {"formula": "Coal", "unit": "元/吨", "tag": "raw"},
        },
        "products": ["合成氨", "尿素"],
        "raw": ["动力煤"],
        "mid": [],
        "vane": {
            "合成氨": {"url": "https://www.100ppi.com/vane/detail-965.html", "vid": 965, "proxy_for": "液氨"},
            "尿素": {"url": "https://www.100ppi.com/vane/detail-89.html", "vid": 89},
            "动力煤": {"url": "https://www.100ppi.com/vane/detail-369.html", "vid": 369},
        },
        "subsite": {},
        "news": {
            "液氨": "https://www.100ppi.com/news/list-14--524-1.html",
        },
        "peer_plants": [
            {"name": "正元氢能", "location": "河北石家庄", "products": ["合成氨", "尿素"], "capacity": "合成氨 60 / 尿素 80 万吨", "status": "煤头大装置稳定运行。", "note": "同集团兄弟单位，尿素外销区域相邻。"},
            {"name": "丰喜泉稷", "location": "山西运城", "products": ["合成氨", "尿素"], "capacity": "合成氨 30 / 尿素 52 万吨", "status": "焦炉煤气制氨联产尿素。", "note": "同集团内部单位，尿素定价口径需统一。"},
            {"name": "天脊集团", "location": "山西长治", "products": ["合成氨", "硝酸磷肥", "硝铵"], "capacity": "合成氨 45 / 硝酸 108 万吨", "status": "硝基肥为主，合成氨自用为主。", "note": "同集团内部单位，合成氨互供与外销协调。"}
        ],
        "data_file": "data-mjhy.json",
        "history_file": "price_history_mjhy.json",
    },
    "fxhg": {
        "meta": {
            "环己酮": {"formula": "C6H10O", "unit": "元/吨", "tag": "product"},
            "己二酸": {"formula": "C6H10O4", "unit": "元/吨", "tag": "product"},
            "硝酸": {"formula": "HNO3", "unit": "元/吨", "tag": "product"},
            "纯苯": {"formula": "C6H6", "unit": "元/吨", "tag": "raw"},
            "液氨": {"formula": "NH3(l)", "unit": "元/吨", "tag": "raw"},
        },
        "products": ["环己酮", "己二酸", "硝酸"],
        "raw": ["纯苯", "液氨"],
        "mid": [],
        "vane": {
            "环己酮": {"url": "https://www.100ppi.com/vane/detail-742.html", "vid": 742},
            "己二酸": {"url": "https://www.100ppi.com/vane/detail-837.html", "vid": 837},
            "硝酸": {"url": "https://www.100ppi.com/vane/detail-723.html", "vid": 723},
            "纯苯": {"url": "https://www.100ppi.com/vane/detail-120.html", "vid": 120},
            "液氨": {"url": "https://www.100ppi.com/vane/detail-965.html", "vid": 965},
        },
        "subsite": {},
        "news": {
            "环己酮": "https://www.100ppi.com/news/list-14--929-1.html",
            "己二酸": "https://www.100ppi.com/news/list-14--922-1.html",
            "硝酸": "https://www.100ppi.com/news/list-14--928-1.html",
        },
        "peer_plants": [
            {"name": "太化新材料", "location": "山西太原", "products": ["己内酰胺", "己二酸", "双氧水"], "capacity": "己二酸 14 万吨", "status": "己二酸与己内酰胺一体化运行。", "note": "同集团内部单位，己二酸外销口径需协调。"},
            {"name": "山东海力化工", "location": "山东淄博", "products": ["己二酸", "环己酮"], "capacity": "己二酸主力产能", "status": "环己烷氧化路线，负荷随尼龙需求调整。", "note": "国内己二酸主要供应方，出厂价是行业基准。"},
            {"name": "河南神马尼龙", "location": "河南平顶山", "products": ["己二酸", "尼龙66盐"], "capacity": "己二酸与尼龙一体化", "status": "自用为主，外销量有限。", "note": "华中己二酸主力，与丰喜化工在尼龙链客户上竞争。"}
        ],
        "data_file": "data-fxhg.json",
        "history_file": "price_history_fxhg.json",
    },
    "jl": {
        "meta": {
            "氯化石蜡": {"formula": "C15H26Cl6·近似", "unit": "元/吨", "tag": "product"},
        },
        "products": ["氯化石蜡"],
        "raw": [],
        "mid": [],
        "vane": {},
        "mprice": {"氯化石蜡": 1273},
        "subsite": {},
        "news": {},
        "peer_plants": [
            {"name": "山东隆汇化工", "location": "山东济南", "products": ["氯化石蜡", "石蜡"], "capacity": "氯化石蜡常规产能", "status": "行业报价中心常驻报价商，价格随液氯波动。", "note": "华东氯化石蜡主要供应方之一，出厂价是区域参考。"},
            {"name": "济宁铭优化工", "location": "山东济宁", "products": ["氯化石蜡", "全精炼石蜡"], "capacity": "蜡类深加工", "status": "以蜡类深加工为主，氯化石蜡随行就市。", "note": "与精蜡公司在华北蜡类客户上重叠。"}
        ],
        "data_file": "data-jl.json",
        "history_file": "price_history_jl.json",
    },
    "td": {
        "meta": {
            "航空煤油": {"formula": "Jet A-1 / 3号喷气燃料", "unit": "元/吨", "tag": "product"},
        },
        "products": ["航空煤油"],
        "raw": [],
        "mid": [],
        "vane": {},
        "mprice": {"航空煤油": 10151},
        "subsite": {},
        "news": {},
        "peer_plants": [
            {"name": "中石化镇海炼化", "location": "浙江宁波", "products": ["航空煤油", "柴油"], "capacity": "大型炼化一体化", "status": "喷气燃料主力生产商，出口与内销并行。", "note": "华东航空煤油主要供应方，出厂价影响全国基准。"},
            {"name": "中石油兰州石化", "location": "甘肃兰州", "products": ["航空煤油", "润滑油"], "capacity": "西北炼化基地", "status": "西北喷气燃料主力，配套机场供油。", "note": "西北区域航空煤油价格参照之一。"}
        ],
        "data_file": "data-td.json",
        "history_file": "price_history_td.json",
    },
    "thl": {
        "meta": {
            "基础油": {"formula": "Base Oil", "unit": "元/吨", "tag": "raw"},
        },
        "products": [],
        "raw": ["基础油"],
        "mid": [],
        "vane": {},
        "mprice": {"基础油": 1781},
        "subsite": {},
        "news": {},
        "peer_plants": [
            {"name": "中国石化长城润滑油", "location": "北京", "products": ["润滑油", "基础油"], "capacity": "国内头部调和产能", "status": "车用与工业油全覆盖，基础油外采比例高。", "note": "国产润滑油价格标杆，调价带动行业跟涨跟跌。"},
            {"name": "中国石油昆仑润滑油", "location": "辽宁大连", "products": ["润滑油", "基础油"], "capacity": "大型调和基地", "status": "依托炼厂基础油自供，成本优势明显。", "note": "与太行润滑油在工业油渠道上竞争。"}
        ],
        "data_file": "data-thl.json",
        "history_file": "price_history_thl.json",
    },
    "fxff": {
        "meta": {
            "尿素": {"formula": "CO(NH2)2", "unit": "元/吨", "tag": "raw"},
            "磷酸一铵": {"formula": "NH4H2PO4", "unit": "元/吨", "tag": "raw"},
        },
        "products": [],
        "raw": ["尿素", "磷酸一铵"],
        "mid": [],
        "vane": {
            "尿素": {"url": "https://www.100ppi.com/vane/detail-89.html", "vid": 89},
            "磷酸一铵": {"url": "https://www.100ppi.com/vane/detail-785.html", "vid": 785},
        },
        "mprice": {},
        "subsite": {},
        "news": {},
        "peer_plants": [
            {"name": "史丹利农业集团", "location": "山东临沂", "products": ["复合肥", "缓控释肥"], "capacity": "高塔造粒规模化产能", "status": "以高塔硝基与硫基复合肥为主，随原料跟调。", "note": "华北复合肥价格主要参照方之一。"},
            {"name": "新洋丰农业科技", "location": "湖北荆门", "products": ["复合肥", "磷酸一铵"], "capacity": "磷复肥一体化", "status": "磷铵自供，成本端抗波动能力强。", "note": "华中复合肥主力，与丰喜复肥在华北渠道竞争。"}
        ],
        "data_file": "data-fxff.json",
        "history_file": "price_history_fxff.json",
    },
    "xjgt": {
        "meta": {
            "甲醇": {"formula": "CH4O", "unit": "元/吨", "tag": "product"},
            "1,4-丁二醇": {"formula": "C4H10O2", "unit": "元/吨", "tag": "product"},
            "动力煤": {"formula": "Coal", "unit": "元/吨", "tag": "raw"},
        },
        "products": ["甲醇", "1,4-丁二醇"],
        "raw": ["动力煤"],
        "mid": [],
        "vane": {
            "甲醇": {"url": "https://www.100ppi.com/vane/detail-817.html", "vid": 817},
            "1,4-丁二醇": {"url": "https://www.100ppi.com/vane/detail-788.html", "vid": 788},
            "动力煤": {"url": "https://www.100ppi.com/vane/detail-369.html", "vid": 369},
        },
        "subsite": {},
        "news": {
            "甲醇": "https://www.100ppi.com/news/list-14--397-1.html",
        },
        "peer_plants": [
            {"name": "新疆美克化工", "location": "新疆库尔勒", "products": ["BDO", "PTMEG"], "capacity": "BDO 主力产能", "status": "电石-BDO-PTMEG 一体化运行。", "note": "西北 BDO 主力，价格是国泰新华的直接对标。"},
            {"name": "新疆天业（集团）", "location": "新疆石河子", "products": ["电石", "PVC", "BDO"], "capacity": "电石与氯碱一体化", "status": "电石自用与外销并行。", "note": "同区域电石主要供应方，成本优势明显。"},
            {"name": "中泰化学", "location": "新疆乌鲁木齐", "products": ["电石", "PVC", "烧碱"], "capacity": "电石与氯碱大基地", "status": "一体化装置长周期运行。", "note": "西北氯碱龙头，电石与烧碱价格影响区域比价。"}
        ],
        "data_file": "data-xjgt.json",
        "history_file": "price_history_xjgt.json",
    },
}


def apply_unit(unit):
    """切换到指定单位的数据配置（thxcl 为默认，无需切换）"""
    global PRODUCT_META, PRODUCTS_ORDER, RAW_MATERIALS_ORDER, INTERMEDIATES_ORDER
    global VANE_SOURCES, SUBSITE_SOURCES, NEWS_COMMODITY_PAGES
    global PROFIT_LINES, PROFIT_LINE_PRICE_MAP, PROFIT_LINE_RAW_MAP, PEER_PLANTS
    global OUTPUT_FILE, HISTORY_FILE

    if unit in ("", "thxcl", None):
        return
    cfg = UNIT_CONFIGS.get(unit)
    if not cfg:
        print(f"[WARN] unknown unit '{unit}', fallback to thxcl")
        return

    PRODUCT_META = cfg["meta"]
    PRODUCTS_ORDER = cfg["products"]
    RAW_MATERIALS_ORDER = cfg["raw"]
    INTERMEDIATES_ORDER = cfg["mid"]
    VANE_SOURCES = cfg["vane"]
    SUBSITE_SOURCES = cfg.get("subsite", {})
    NEWS_COMMODITY_PAGES = cfg.get("news", {})
    PROFIT_LINES = []
    PROFIT_LINE_PRICE_MAP = {}
    PROFIT_LINE_RAW_MAP = {}
    PEER_PLANTS = cfg.get("peer_plants", [])
    OUTPUT_FILE = os.path.join(SCRIPT_DIR, cfg["data_file"])
    HISTORY_FILE = os.path.join(SCRIPT_DIR, cfg["history_file"])
    print(
        f"[UNIT] {unit}: {len(PRODUCTS_ORDER)} products, "
        f"{len(RAW_MATERIALS_ORDER)} raw, {len(INTERMEDIATES_ORDER)} mid "
        f"-> {os.path.basename(OUTPUT_FILE)}"
    )


def main():
    unit = "thxcl"
    argv = sys.argv[1:]
    for i, a in enumerate(argv):
        if a == "--unit" and i + 1 < len(argv):
            unit = argv[i + 1]
        elif a.startswith("--unit="):
            unit = a.split("=", 1)[1]
    apply_unit(unit)

    print("=" * 60)
    print("Chemical Price Board - Price Fetcher")
    print(f"Unit: {unit}")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    existing = load_existing_data()

    print("\n[1/3] Fetching prices...")
    prices, failed = fetch_all_prices()

    # 合并 mysteel 工业气体价格（液氧 / 液氮）
    gas_prices = fetch_mysteel_gases()
    if gas_prices:
        prices.update(gas_prices)
        print(f"  Merged gas prices: {', '.join(gas_prices.keys())}")

    # 合并报价中心(mprice)厂家挂牌价（无生意社基准价的品种）
    mp_cfg = (UNIT_CONFIGS.get(unit) or {}).get("mprice", {})
    if mp_cfg:
        print("  Fetching mprice quotes...")
        mp_prices = fetch_mprice_prices(mp_cfg, existing)
        if mp_prices:
            prices.update(mp_prices)

    print(f"\nResult: {len(prices)} fetched, {len(failed)} failed")
    if failed:
        print(f"Failed: {', '.join(failed)}")

    if not prices:
        print("\n[ERROR] No prices fetched, aborting")
        sys.exit(1)

    print("\n[2/3] Fetching chemical industry news...")
    existing_news = existing.get("news", []) if existing else []
    news_items = fetch_news(existing_news, max_items=NEWS_MAX_ITEMS)

    print("\n[3/3] Building data.json...")
    data = build_data(prices, existing, news_items)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print("\nOutput: %s" % OUTPUT_FILE)
    print(
        "Products: %s | Raw: %s | Mid: %s | Profit: %s"
        % (
            len(data["products"]),
            len(data["rawMaterials"]),
            len(data["intermediates"]),
            len(data["profitLines"]),
        )
    )

    # Append to price history
    print("\n[4/4] Updating price_history.json...")
    history_data = load_history()
    append_history(data, history_data)
    save_history(history_data)
    print(f"History: {len(history_data['history'])} days recorded")

    print(f"\nNews: {len(data['news'])} items (auto-fetched + manual)")
    print("Done!")


if __name__ == "__main__":
    main()
