#!/usr/bin/env python3
"""Headless Chromium Playwright E2E smoke verifier for MatchLiveRoom."""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import re
import shutil
import socketserver
import sys
import threading
from pathlib import Path
from typing import ClassVar
from urllib.parse import urlparse


class QuietStaticHandler(http.server.SimpleHTTPRequestHandler):
    extensions_map: ClassVar[dict[str, str]] = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".js": "application/javascript",
        ".mjs": "application/javascript",
    }

    def log_message(self, fmt: str, *args) -> None:
        return


class ReusableTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def start_server(serve_dir: Path) -> tuple[ReusableTCPServer, int]:
    handler = functools.partial(QuietStaticHandler, directory=str(serve_dir))
    server = ReusableTCPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, port


def is_external_font_url(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return host in ("fonts.googleapis.com", "fonts.gstatic.com")


def build_mock_nba_scoreboard() -> dict:
    return {
        "events": [
            {
                "id": "401999001",
                "date": "2027-01-02T12:00Z",
                "status": {
                    "type": {"state": "in", "shortDetail": "Q4 02:15", "detail": "4th Quarter 02:15"},
                    "displayClock": "02:15",
                    "period": 4,
                },
                "competitions": [
                    {
                        "venue": {"fullName": "Chase Center", "address": {"city": "San Francisco"}},
                        "competitors": [
                            {
                                "homeAway": "away",
                                "score": "108",
                                "records": [{"summary": "22-11"}],
                                "linescores": [{"value": 28}, {"value": 27}, {"value": 29}, {"value": 24}],
                                "team": {
                                    "id": "13",
                                    "displayName": "Los Angeles Lakers",
                                    "shortDisplayName": "Lakers",
                                    "abbreviation": "LAL",
                                },
                            },
                            {
                                "homeAway": "home",
                                "score": "111",
                                "records": [{"summary": "24-9"}],
                                "linescores": [{"value": 30}, {"value": 26}, {"value": 28}, {"value": 27}],
                                "team": {
                                    "id": "9",
                                    "displayName": "Golden State Warriors",
                                    "shortDisplayName": "Warriors",
                                    "abbreviation": "GSW",
                                },
                            },
                        ],
                        "situation": {
                            "lastPlay": {
                                "text": "Stephen Curry hits a step-back three pointer.",
                                "probability": {"awayWinPercentage": 0.36, "homeWinPercentage": 0.64},
                            }
                        },
                    }
                ],
            }
        ]
    }


def build_mock_nba_summary() -> dict:
    return {
        "winprobability": [{"awayWinPercentage": 0.36, "homeWinPercentage": 0.64}],
        "plays": [
            {
                "id": "p1",
                "period": {"number": 4, "displayValue": "Q4"},
                "clock": {"displayValue": "03:02"},
                "type": {"text": "Turnover"},
                "text": "Lakers turnover forced near half-court.",
                "scoringPlay": False,
                "awayScore": 108,
                "homeScore": 108,
            },
            {
                "id": "p2",
                "period": {"number": 4, "displayValue": "Q4"},
                "clock": {"displayValue": "02:15"},
                "type": {"text": "3pt Jump Shot"},
                "text": "Stephen Curry makes 27-foot three point jumper.",
                "scoringPlay": True,
                "awayScore": 108,
                "homeScore": 111,
            },
        ],
        "boxscore": {
            "teams": [
                {
                    "homeAway": "away",
                    "team": {"abbreviation": "LAL"},
                    "statistics": [
                        {"name": "fieldGoalPct", "label": "FG%", "displayValue": "48.2"},
                        {"name": "threePointPct", "label": "3P%", "displayValue": "36.5"},
                        {"name": "totalRebounds", "label": "REB", "displayValue": "41"},
                    ],
                },
                {
                    "homeAway": "home",
                    "team": {"abbreviation": "GSW"},
                    "statistics": [
                        {"name": "fieldGoalPct", "label": "FG%", "displayValue": "50.4"},
                        {"name": "threePointPct", "label": "3P%", "displayValue": "41.8"},
                        {"name": "totalRebounds", "label": "REB", "displayValue": "44"},
                    ],
                },
            ],
            "players": [
                {
                    "team": {"displayName": "Los Angeles Lakers", "abbreviation": "LAL"},
                    "statistics": [
                        {
                            "name": "starters",
                            "labels": ["MIN", "PTS", "REB", "AST"],
                            "athletes": [
                                {
                                    "athlete": {"shortName": "L. James", "position": {"abbreviation": "F"}},
                                    "stats": ["35", "29", "8", "9"],
                                }
                            ],
                        }
                    ],
                },
                {
                    "team": {"displayName": "Golden State Warriors", "abbreviation": "GSW"},
                    "statistics": [
                        {
                            "name": "starters",
                            "labels": ["MIN", "PTS", "REB", "AST"],
                            "athletes": [
                                {
                                    "athlete": {"shortName": "S. Curry", "position": {"abbreviation": "G"}},
                                    "stats": ["34", "33", "5", "7"],
                                }
                            ],
                        }
                    ],
                },
            ],
        },
        "leaders": [
            {
                "team": {"abbreviation": "LAL"},
                "leaders": [
                    {
                        "displayName": "得分",
                        "leaders": [{"athlete": {"displayName": "LeBron James"}, "displayValue": "29 PTS"}],
                    }
                ],
            },
            {
                "team": {"abbreviation": "GSW"},
                "leaders": [
                    {
                        "displayName": "得分",
                        "leaders": [{"athlete": {"displayName": "Stephen Curry"}, "displayValue": "33 PTS"}],
                    }
                ],
            },
        ],
    }


def setup_mock_routes(page) -> None:
    nba_scoreboard = json.dumps(build_mock_nba_scoreboard())
    nba_summary = json.dumps(build_mock_nba_summary())
    empty_espn = json.dumps({"events": []})
    empty_lol = json.dumps({"data": {"schedule": {"events": []}}})

    def handle_external(route):
        url = route.request.url
        host = (urlparse(url).hostname or "").lower()
        if host == "site.api.espn.com":
            if "/basketball/nba/scoreboard" in url:
                return route.fulfill(status=200, content_type="application/json", body=nba_scoreboard)
            if "/basketball/nba/summary" in url:
                return route.fulfill(status=200, content_type="application/json", body=nba_summary)
            return route.fulfill(status=200, content_type="application/json", body=empty_espn)
        if host in ("esports-api.lolesports.com", "feed.lolesports.com"):
            return route.fulfill(status=200, content_type="application/json", body=empty_lol)
        if host == "ddragon.leagueoflegends.com":
            return route.fulfill(status=204, body="")
        return route.continue_()

    page.route("https://site.api.espn.com/**", handle_external)
    page.route("https://esports-api.lolesports.com/**", handle_external)
    page.route("https://feed.lolesports.com/**", handle_external)
    page.route("https://ddragon.leagueoflegends.com/**", handle_external)


def parse_vote_count(text: str) -> int:
    m = re.search(r"(\d+)", text)
    if not m:
        raise ValueError(f"Could not parse vote count from {text!r}")
    return int(m.group(1))


def run_smoke(serve_dir: Path, out_dir: Path) -> dict:
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import sync_playwright

    expected_shots = ["desktop-main.png", "desktop-stats.png", "mobile-main.png"]
    out_dir.mkdir(parents=True, exist_ok=True)
    for stale in [*expected_shots, "report.json"]:
        (out_dir / stale).unlink(missing_ok=True)

    server, port = start_server(serve_dir)
    base_url = f"http://127.0.0.1:{port}/"

    console_errors: list[str] = []
    page_errors: list[str] = []
    local_http_errors: list[str] = []
    external_warnings: list[str] = []
    assertions: dict[str, object] = {}
    fatal_error: str | None = None

    def attach_listeners(page, tag: str) -> None:
        def on_console(msg):
            if msg.type == "error":
                loc_url = (msg.location or {}).get("url", "")
                if loc_url and is_external_font_url(loc_url):
                    external_warnings.append(f"[{tag}] {msg.text} ({loc_url})")
                else:
                    console_errors.append(f"[{tag}] {msg.text} ({loc_url})")

        def on_pageerror(err):
            page_errors.append(f"[{tag}] {err}")

        def on_response(resp):
            if resp.status >= 400:
                if resp.url.startswith(base_url):
                    local_http_errors.append(f"[{tag}] HTTP {resp.status} {resp.url}")
                elif is_external_font_url(resp.url):
                    external_warnings.append(f"[{tag}] HTTP {resp.status} {resp.url}")

        def on_requestfailed(req):
            if req.url.startswith(base_url):
                failure = req.failure or "request failed"
                local_http_errors.append(f"[{tag}] FAILED {failure} {req.url}")
            elif is_external_font_url(req.url):
                failure = req.failure or "request failed"
                external_warnings.append(f"[{tag}] FAILED {failure} {req.url}")

        page.on("console", on_console)
        page.on("pageerror", on_pageerror)
        page.on("response", on_response)
        page.on("requestfailed", on_requestfailed)

    try:
        with sync_playwright() as pw:
            try:
                browser = pw.chromium.launch(headless=True)
            except Exception:
                chrome_bin = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
                if not chrome_bin:
                    raise
                browser = pw.chromium.launch(headless=True, executable_path=chrome_bin)

            try:
                # --- Desktop 1440x900 ---
                ctx = browser.new_context(viewport={"width": 1440, "height": 900})
                page = ctx.new_page()
                attach_listeners(page, "desktop")
                setup_mock_routes(page)
                page.goto(base_url, wait_until="domcontentloaded", timeout=15000)

                title = page.title().strip()
                assert "MatchLiveRoom" in title, f"Unexpected title: {title}"
                assertions["title"] = title

                page.wait_for_function(
                    "() => document.querySelectorAll('#match-ticker-strip .ticker-card').length >= 1",
                    timeout=10000,
                )
                card_count = page.locator("#match-ticker-strip .ticker-card").count()
                assertions["ticker_cards"] = card_count

                page.wait_for_function(
                    "() => (document.getElementById('pbp-feed-list')?.innerText || '').includes('Curry')",
                    timeout=10000,
                )
                page.wait_for_function(
                    "() => (document.getElementById('stats-content-area')?.innerText || '').includes('S. Curry')",
                    timeout=10000,
                )
                assertions["pbp_and_boxscore_loaded"] = True
                page.screenshot(path=str(out_dir / "desktop-main.png"), full_page=False)

                # Open & close datacenter modal
                page.locator("#btn-open-datacenter").click()
                page.wait_for_function(
                    "() => !document.getElementById('datacenter-modal')?.hidden",
                    timeout=5000,
                )
                page.locator("#btn-close-datacenter").click()
                page.wait_for_function(
                    "() => Boolean(document.getElementById('datacenter-modal')?.hidden)",
                    timeout=5000,
                )
                assertions["datacenter_modal_ok"] = True

                # Filter PBP to scoring plays only
                page.locator("#pbp-filter-scoring").click()
                page.wait_for_function(
                    "() => { const t = document.getElementById('pbp-feed-list')?.innerText || ''; return t.includes('Curry') && !t.includes('turnover'); }",
                    timeout=5000,
                )
                assertions["pbp_scoring_filter_ok"] = True

                # Switch stats tabs
                page.locator("#stat-tab-team").click()
                page.wait_for_function(
                    "() => (document.getElementById('stats-content-area')?.innerText || '').includes('FG%')",
                    timeout=5000,
                )
                page.locator("#stat-tab-leaders").click()
                page.wait_for_function(
                    "() => (document.getElementById('stats-content-area')?.innerText || '').includes('33 PTS')",
                    timeout=5000,
                )
                assertions["stats_tabs_ok"] = True

                # Vote in poll
                votes_before = parse_vote_count(page.locator("#poll-total-votes").inner_text())
                page.locator("#btn-vote-away").click()
                page.wait_for_function(
                    f"() => {{ const m = (document.getElementById('poll-total-votes')?.textContent || '').match(/(\\d+)/); return m && Number(m[1]) === {votes_before + 1}; }}",
                    timeout=5000,
                )
                assertions["poll_incremented"] = f"{votes_before} -> {votes_before + 1}"

                # Submit chat message
                test_msg = "Playwright Smoke Test Cheer!"
                page.locator("#chat-text-input").fill(test_msg)
                page.locator("#chat-send-btn").click()
                page.wait_for_function(
                    "(msg) => (document.getElementById('chat-messages-list')?.innerText || '').includes(msg)",
                    arg=test_msg,
                    timeout=5000,
                )
                assertions["chat_submit_ok"] = True
                page.screenshot(path=str(out_dir / "desktop-stats.png"), full_page=False)
                ctx.close()

                # --- Mobile 390x844 ---
                mctx = browser.new_context(viewport={"width": 390, "height": 844})
                mpage = mctx.new_page()
                attach_listeners(mpage, "mobile")
                setup_mock_routes(mpage)
                mpage.goto(base_url, wait_until="domcontentloaded", timeout=15000)
                mpage.wait_for_function(
                    "() => document.querySelectorAll('#match-ticker-strip .ticker-card').length >= 1",
                    timeout=10000,
                )
                assertions["mobile_ticker_cards"] = mpage.locator("#match-ticker-strip .ticker-card").count()
                mpage.screenshot(path=str(out_dir / "mobile-main.png"), full_page=False)
                mctx.close()
            finally:
                browser.close()

        missing_or_empty = [
            name for name in expected_shots if not (out_dir / name).is_file() or (out_dir / name).stat().st_size == 0
        ]
        assert not missing_or_empty, f"Missing/empty screenshots: {missing_or_empty}"
    except (AssertionError, OSError, RuntimeError, TimeoutError, ValueError, PlaywrightError) as exc:
        fatal_error = f"{type(exc).__name__}: {exc}"
    finally:
        server.shutdown()
        server.server_close()

        existing_shots = [
            name for name in expected_shots if (out_dir / name).is_file() and (out_dir / name).stat().st_size > 0
        ]
        passed = (
            fatal_error is None
            and len(existing_shots) == len(expected_shots)
            and len(console_errors) == 0
            and len(page_errors) == 0
            and len(local_http_errors) == 0
        )
        report = {
            "status": "PASS" if passed else "FAIL",
            "serveDir": str(serve_dir),
            "assertions": assertions,
            "screenshots": existing_shots,
            "consoleErrors": console_errors,
            "pageErrors": page_errors,
            "localHttpErrors": local_http_errors,
            "externalWarnings": external_warnings,
        }
        if fatal_error is not None:
            report["error"] = fatal_error
        (out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Run headless Playwright smoke E2E against MatchLiveRoom.")
    parser.add_argument("--dir", default=".", help="Directory to serve (default: .)")
    parser.add_argument("--out-dir", default="smoke-evidence", help="Output directory for screenshots and report.json")
    args = parser.parse_args()

    serve_dir = Path(args.dir).resolve()
    out_dir = Path(args.out_dir).resolve()
    if not (serve_dir / "index.html").is_file():
        print(f"FAIL: index.html not found in {serve_dir}", file=sys.stderr)
        return 1

    report = run_smoke(serve_dir, out_dir)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
