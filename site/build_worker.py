#!/usr/bin/env python3
"""Собирает Cloudflare Worker «safegram-terms» из donation-terms.html: python3 build_worker.py"""
import json
from pathlib import Path

here = Path(__file__).resolve().parent
page = (here / "donation-terms.html").read_text(encoding="utf-8")
(here / "terms-worker.js").write_text(
    "const PAGE = " + json.dumps(page, ensure_ascii=False) + ";\n"
    "export default {\n"
    "  async fetch(request) {\n"
    "    if (request.method !== 'GET' && request.method !== 'HEAD') return new Response(null, { status: 405 });\n"
    "    return new Response(PAGE, { headers: {\n"
    "      'content-type': 'text/html; charset=utf-8',\n"
    "      'cache-control': 'public, max-age=300',\n"
    "      'x-content-type-options': 'nosniff',\n"
    "      'content-security-policy': \"default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'\"\n"
    "    } });\n"
    "  }\n"
    "};\n", encoding="utf-8")
