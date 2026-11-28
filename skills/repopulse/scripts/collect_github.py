#!/usr/bin/env python3
"""Collect a bounded, read-only GitHub repository snapshot using the stdlib."""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlparse
from urllib.request import Request, urlopen


API_BASE = "https://api.github.com"
API_VERSION = "2026-03-10"
USER_AGENT = "RepoPulse/0.1.0 (read-only repository research)"
PER_PAGE = 100
README_LIMIT = 50_000
TREE_LIMIT = 2_000
OWNER_REPO = re.compile(r"^[A-Za-z0-9_.-]+$")


class ApiError(Exception):
    def __init__(self, status: int, message: str, rate_limited: bool = False):
        super().__init__(message)
        self.status = status
        self.message = message
        self.rate_limited = rate_limited


def parse_repository(value: str) -> str:
    """Return owner/repo from a GitHub URL or shorthand; reject other hosts."""
    raw = value.strip()
    if "://" not in raw:
        parts = raw.strip("/").split("/")
    else:
        parsed = urlparse(raw)
        if parsed.scheme != "https" or parsed.hostname != "github.com":
            raise ValueError("Use owner/repo or an https://github.com/owner/repo URL.")
        if parsed.username or parsed.password or parsed.port or parsed.query or parsed.fragment:
            raise ValueError("Repository URL must not contain credentials, a port, a query, or a fragment.")
        parts = [part for part in parsed.path.split("/") if part]
    if len(parts) < 2:
        raise ValueError("Repository must include both owner and repository name.")
    owner, repo = parts[0], parts[1]
    if repo.endswith(".git"):
        repo = repo[:-4]
    if (not OWNER_REPO.fullmatch(owner) or not OWNER_REPO.fullmatch(repo)
            or owner in {".", ".."} or repo in {".", ".."}):
        raise ValueError("Repository owner or name contains unsupported characters.")
    return f"{owner}/{repo}"


def _message_from_body(body: bytes) -> str:
    try:
        payload = json.loads(body.decode("utf-8"))
        message = payload.get("message", "GitHub API request failed") if isinstance(payload, dict) else "GitHub API request failed"
    except (UnicodeDecodeError, json.JSONDecodeError):
        message = "GitHub API request failed"
    return str(message).replace("\n", " ")[:180]


class GitHubClient:
    def __init__(self, token: str | None = None, timeout: int = 20):
        self.token = token
        self.timeout = timeout
        self.request_count = 0
        self.rate_limited = False
        self.rate_limit: dict[str, Any] | None = None

    def get(self, url: str) -> tuple[Any, dict[str, str]]:
        if not url.startswith(API_BASE + "/"):
            raise ValueError("Refusing to request a URL outside api.github.com.")
        if self.rate_limited:
            raise ApiError(403, "Skipped after GitHub rate limit response", rate_limited=True)
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": API_VERSION,
            "User-Agent": USER_AGENT,
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        request = Request(url, headers=headers, method="GET")
        for attempt in range(2):
            self.request_count += 1
            try:
                with urlopen(request, timeout=self.timeout) as response:
                    response_headers = {k.lower(): v for k, v in response.headers.items()}
                    remaining = response_headers.get("x-ratelimit-remaining")
                    if remaining is not None:
                        self.rate_limit = {
                            "remaining": remaining,
                            "reset": response_headers.get("x-ratelimit-reset"),
                        }
                    return json.loads(response.read().decode("utf-8")), response_headers
            except HTTPError as exc:
                response_headers = {k.lower(): v for k, v in exc.headers.items()} if exc.headers else {}
                message = _message_from_body(exc.read())
                limited = (exc.code == 429 or response_headers.get("x-ratelimit-remaining") == "0"
                           or "rate limit" in message.lower())
                if limited:
                    self.rate_limited = True
                    self.rate_limit = {
                        "remaining": response_headers.get("x-ratelimit-remaining", "0"),
                        "reset": response_headers.get("x-ratelimit-reset"),
                    }
                if exc.code in {500, 502, 503, 504} and attempt == 0:
                    time.sleep(0.3)
                    continue
                raise ApiError(exc.code, message, limited) from None
            except URLError as exc:
                if attempt == 0:
                    time.sleep(0.3)
                    continue
                reason = str(getattr(exc, "reason", "network error"))[:120]
                raise ApiError(0, f"Network error: {reason}") from None
            except (UnicodeDecodeError, json.JSONDecodeError):
                raise ApiError(0, "GitHub returned invalid JSON") from None
        raise ApiError(0, "Request failed")

    @staticmethod
    def _next_url(link_header: str | None) -> str | None:
        if not link_header:
            return None
        for part in link_header.split(","):
            match = re.match(r'\s*<([^>]+)>\s*;\s*rel="([^"]+)"', part)
            if match and match.group(2) == "next":
                candidate = match.group(1)
                if candidate.startswith(API_BASE + "/"):
                    return candidate
                return None
        return None

    def list_pages(self, url: str, max_pages: int, section: str,
                   coverage: dict[str, Any], errors: list[dict[str, Any]]) -> list[Any]:
        items: list[Any] = []
        pages = 0
        next_url: str | None = url
        status = "ok"
        while next_url and pages < max_pages:
            try:
                payload, headers = self.get(next_url)
            except ApiError as exc:
                status = "rate_limited" if exc.rate_limited else "partial"
                if not exc.rate_limited:
                    errors.append({"section": section, "status": exc.status, "message": exc.message})
                break
            if not isinstance(payload, list):
                status = "partial"
                errors.append({"section": section, "status": 0, "message": "Expected a list response"})
                break
            items.extend(payload)
            pages += 1
            next_url = self._next_url(headers.get("link"))
        if status == "ok" and next_url:
            status = "capped"
        coverage[section] = {"status": status, "pages": pages, "items": len(items), "more_available": bool(next_url)}
        return items


def _url(path: str, params: dict[str, str] | None = None) -> str:
    result = API_BASE + path
    if params:
        result += "?" + urlencode(params)
    return result


def _single(client: GitHubClient, url: str, section: str,
            coverage: dict[str, Any], errors: list[dict[str, Any]]) -> Any:
    if client.rate_limited:
        coverage[section] = {"status": "skipped_rate_limit"}
        return None
    try:
        payload, _ = client.get(url)
        coverage[section] = {"status": "ok", "items": len(payload) if isinstance(payload, (list, dict)) else None}
        return payload
    except ApiError as exc:
        status = "rate_limited" if exc.rate_limited else "unavailable"
        coverage[section] = {"status": status}
        if not exc.rate_limited:
            errors.append({"section": section, "status": exc.status, "message": exc.message})
        return None


def _query(path: str, fields: dict[str, str]) -> str:
    return _url(path, {**fields, "per_page": str(PER_PAGE), "page": "1"})


def _list_query(path: str, fields: dict[str, str], page_size: int) -> str:
    return _url(path, {**fields, "per_page": str(page_size), "page": "1"})


def collect(owner_repo: str, profile: str = "quick", days: int = 180,
            max_pages: int | None = None, comments_limit: int | None = None,
            token: str | None = None) -> dict[str, Any]:
    if profile not in {"quick", "full"}:
        raise ValueError("Profile must be quick or full.")
    page_cap = max_pages if max_pages is not None else 1
    comment_cap = comments_limit if comments_limit is not None else (0 if profile == "quick" else 8)
    page_size = 25 if profile == "quick" else PER_PAGE
    if not 1 <= page_cap <= 20:
        raise ValueError("max-pages must be between 1 and 20.")
    if not 0 <= comment_cap <= 25:
        raise ValueError("comments must be between 0 and 25.")
    if not 1 <= days <= 3650:
        raise ValueError("days must be between 1 and 3650.")

    repo = parse_repository(owner_repo)
    path = "/repos/" + "/".join(quote(part, safe="") for part in repo.split("/"))
    collection_started_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    client = GitHubClient(token=token)
    coverage: dict[str, Any] = {}
    errors: list[dict[str, Any]] = []
    result: dict[str, Any] = {
        "repository": _single(client, _url(path), "repository", coverage, errors),
        "languages": _single(client, _url(path + "/languages"), "languages", coverage, errors),
        "readme": None,
        "issues": {"open_recent": [], "closed_recent": []},
        "pull_requests": {"recent": []},
        "releases": [],
        "contributors": [],
        "commits": [],
        "tree": None,
        "comments": {"by_issue": {}},
    }

    readme = _single(client, _url(path + "/readme"), "readme", coverage, errors)
    if isinstance(readme, dict):
        try:
            raw = base64.b64decode(readme.get("content", ""), validate=False).decode("utf-8", errors="replace")
            result["readme"] = {
                "path": readme.get("path"), "html_url": readme.get("html_url"),
                "text": raw[:README_LIMIT], "truncated": len(raw) > README_LIMIT,
            }
        except (ValueError, TypeError):
            result["readme"] = {"path": readme.get("path"), "html_url": readme.get("html_url"), "text": None, "truncated": False}

    open_issues = client.list_pages(
        _list_query(path + "/issues", {"state": "open", "sort": "updated", "direction": "desc"}, page_size),
        page_cap, "open_issues", coverage, errors)
    result["issues"]["open_recent"] = [item for item in open_issues if isinstance(item, dict) and "pull_request" not in item]
    open_pulls = client.list_pages(
        _list_query(path + "/pulls", {"state": "open", "sort": "updated", "direction": "desc"}, page_size),
        page_cap, "open_pull_requests", coverage, errors)
    result["pull_requests"]["recent"].extend(open_pulls)

    cutoff = None
    if profile == "full" and not client.rate_limited:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        closed_issues = client.list_pages(
            _list_query(path + "/issues", {"state": "closed", "sort": "updated", "direction": "desc", "since": cutoff}, page_size),
            page_cap, "closed_recent_issues", coverage, errors)
        result["issues"]["closed_recent"] = [item for item in closed_issues if isinstance(item, dict) and "pull_request" not in item]
        all_pulls = client.list_pages(
            _list_query(path + "/pulls", {"state": "all", "sort": "updated", "direction": "desc"}, page_size),
            page_cap, "recent_pull_requests", coverage, errors)
        result["pull_requests"]["recent"] = all_pulls
        result["releases"] = client.list_pages(_query(path + "/releases", {}), page_cap, "releases", coverage, errors)
        result["contributors"] = client.list_pages(_query(path + "/contributors", {}), 1, "contributors", coverage, errors)
        result["commits"] = client.list_pages(
            _query(path + "/commits", {"since": cutoff}), page_cap, "recent_commits", coverage, errors)
        tree = _single(client, _url(path + "/git/trees/" + quote(str((result.get("repository") or {}).get("default_branch") or "HEAD"), safe=""), {"recursive": "1"}), "tree", coverage, errors)
        if isinstance(tree, dict):
            entries = tree.get("tree", [])
            result["tree"] = {
                "sha": tree.get("sha"), "truncated": bool(tree.get("truncated")) or len(entries) > TREE_LIMIT,
                "entries": [{key: entry.get(key) for key in ("path", "type", "sha", "size") if key in entry}
                            for entry in entries[:TREE_LIMIT] if isinstance(entry, dict)],
            }
            if result["tree"]["truncated"]:
                coverage["tree"]["status"] = "truncated"
                coverage["tree"]["items"] = len(result["tree"]["entries"])

        if comment_cap and not client.rate_limited:
            candidates = result["issues"]["open_recent"] + result["issues"]["closed_recent"]
            candidates = sorted((item for item in candidates if item.get("comments", 0) > 0),
                                key=lambda item: (item.get("comments", 0), item.get("updated_at", "")), reverse=True)
            selected = candidates[:comment_cap]
            comment_results = {}
            for issue in selected:
                number = issue.get("number")
                if number is None:
                    continue
                comment_results[str(number)] = client.list_pages(
                    _query(path + f"/issues/{int(number)}/comments", {}), 1,
                    f"issue_{number}_comments", coverage, errors)
                if client.rate_limited:
                    break
            result["comments"]["by_issue"] = comment_results
            result["comments"]["selected_issues"] = list(comment_results.keys())
            result["comments"]["selection_limit"] = comment_cap

    collection = {
        "repository": repo,
        "profile": profile,
        "collection_started_at": collection_started_at,
        "collected_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "recent_window_days": days if profile == "full" else None,
        "recent_window_since": cutoff,
        "max_pages_per_list": page_cap,
        "records_per_page": page_size,
        "comment_threads_limit": comment_cap if profile == "full" else 0,
        "authentication_configured": bool(token),
        "request_count": client.request_count,
        "rate_limit": client.rate_limit,
        "coverage": coverage,
        "errors": errors,
    }
    return {"_collection": collection, **result}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Collect bounded, read-only GitHub repository data as JSON.")
    parser.add_argument("repository", help="GitHub owner/repo or repository URL")
    parser.add_argument("--profile", choices=("quick", "full"), default="quick")
    parser.add_argument("--days", type=int, default=180, help="Recent closed issue and commit window for full profile")
    parser.add_argument("--max-pages", type=int, default=None, help="Page cap per list endpoint (default: 1 for both profiles)")
    parser.add_argument("--comments", type=int, default=None, help="Comment threads to sample (default: quick 0, full 8)")
    parser.add_argument("--output", help="Write JSON to this caller-selected path instead of stdout")
    args = parser.parse_args(argv)
    try:
        token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        data = collect(args.repository, args.profile, args.days, args.max_pages, args.comments, token)
        serialized = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            Path(args.output).write_text(serialized, encoding="utf-8")
        else:
            sys.stdout.write(serialized)
        return 0
    except (ValueError, OSError) as exc:
        print(f"RepoPulse collector: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
