import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from functools import cache
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


SOURCE_ID = "go_blog"
SOURCE_NAME = "The Go Blog"
FEED_URL = "https://go.dev/blog/feed.atom"
PROGRAM_NAME = "cnc-collector"
USER_AGENT = f"{PROGRAM_NAME}/1.0 (https://github.com/danpa9/cnc-2026-hjy)"
ATOM = "{http://www.w3.org/2005/Atom}"
KST = timezone(timedelta(hours=9))
ROOT = Path(__file__).resolve().parent


class CollectionError(Exception):
    pass


class ManualRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # 이동하는 주소도 요청 전에 robots.txt를 확인할 수 있게 한다.
        return None


def retry_delay(value):
    if value:
        if value.strip().isascii() and value.strip().isdecimal():
            return int(value)
        try:
            retry_at = parsedate_to_datetime(value)
            if retry_at.tzinfo is not None:
                return max(0, (retry_at - datetime.now(timezone.utc)).total_seconds())
        except (ValueError, TypeError, OverflowError):
            pass
    raise CollectionError("HTTP 429의 Retry-After 대기 시간을 확인할 수 없습니다.")


def download(url, purpose, check_url=None):
    opener = build_opener(ManualRedirect())
    redirects = set()
    retried = False
    while True:
        parts = urlsplit(url)
        if parts.scheme != "https" or not parts.hostname or parts.username is not None:
            raise CollectionError(f"{purpose}의 HTTPS 주소를 확인할 수 없습니다.")
        if check_url is not None:
            check_url(url)
        request = Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with opener.open(request, timeout=20) as response:
                return response.read()
        except HTTPError as error:
            status = error.code
            location = error.headers.get("Location")
            retry_after = error.headers.get("Retry-After")
            error.close()
            if status == 429 and not retried:
                time.sleep(retry_delay(retry_after))
                retried = True
                continue
            if status in (301, 302, 303, 307, 308) and location:
                redirects.add(url)
                url = urljoin(url, location)
                if url in redirects or len(redirects) > 5:
                    raise CollectionError(f"{purpose}의 리디렉션이 반복되거나 너무 많습니다.")
                continue
            raise CollectionError(f"{purpose} 요청이 HTTP {status}로 실패했습니다.") from None
        except URLError as error:
            # 오류에 포함될 수 있는 요청 주소를 그대로 출력하지 않는다.
            raise CollectionError(f"{purpose} 연결에 실패했습니다 ({type(error.reason).__name__}).") from None


def parse_robots(content):
    groups = {}
    agents = []
    has_rules = False
    for line in content.decode("utf-8-sig").splitlines():
        field, _, value = line.split("#", 1)[0].partition(":")
        field, value = field.strip().lower(), value.strip()
        if field == "user-agent" and value:
            if has_rules:
                agents = []
                has_rules = False
            agents.append(value.lower())
        elif field in ("allow", "disallow") and agents:
            has_rules = True
            for agent in agents:
                rules = groups.setdefault(agent, [])
                if value:
                    rules.append((value, field == "allow"))
    return groups.get(PROGRAM_NAME, groups.get("*", []))


def collect():
    @cache
    def rules_for(origin):
        return parse_robots(download(origin + "/robots.txt", "robots.txt"))

    def check_robots(url):
        parts = urlsplit(url)
        path = parts.path or "/"
        if parts.query:
            path += "?" + parts.query
        matches = []
        for rule, allowed in rules_for(f"{parts.scheme}://{parts.netloc}"):
            pattern = re.escape(rule.removesuffix("$")).replace(r"\*", ".*")
            if rule.endswith("$"):
                pattern += "$"
            if re.match(pattern, path):
                matches.append((len(rule.rstrip("$").replace("*", "")), allowed))
        # 가장 구체적인 경로 규칙을 적용하고, 길이가 같으면 Allow를 우선한다.
        if matches and not max(matches)[1]:
            raise CollectionError("robots.txt가 Go 블로그 피드 경로를 허용하지 않습니다.")

    entries = parse_feed(download(FEED_URL, "Go 블로그 피드", check_robots))
    return {
        "source_id": SOURCE_ID,
        "title": "Go 공식 블로그 최신 글",
        "source_name": SOURCE_NAME,
        "source_url": FEED_URL,
        "license": "CC BY 4.0",
        "collected_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "items": entries,
    }


def parse_feed(content):
    feed = ET.fromstring(content)
    if feed.tag != ATOM + "feed":
        raise CollectionError("Go 블로그 응답이 Atom 피드 형식이 아닙니다.")

    entries = []
    for index, entry in enumerate(feed.findall(ATOM + "entry"), start=1):
        title_element = entry.find(ATOM + "title")
        title = "" if title_element is None else " ".join("".join(title_element.itertext()).split())
        url = next(
            (link.get("href").strip() for link in entry.findall(ATOM + "link")
             if link.get("rel", "alternate") == "alternate" and link.get("href", "").strip()),
            "",
        )
        stamp = entry.findtext(ATOM + "published") or entry.findtext(ATOM + "updated") or ""
        link_parts = urlsplit(url)
        if not title or link_parts.scheme not in ("http", "https") or not link_parts.hostname:
            raise CollectionError(f"Atom {index}번째 글의 제목 또는 원문 링크가 올바르지 않습니다.")
        try:
            posted = datetime.fromisoformat(stamp.strip())
            if posted.tzinfo is None:
                raise ValueError
            posted_kst = posted.astimezone(KST)
        except (ValueError, OverflowError):
            raise CollectionError(f"Atom {index}번째 글의 게시 시각이 올바르지 않습니다.") from None
        entries.append((posted_kst, title, url))

    # 초 단위까지 비교한 뒤 중복 링크를 제거하고 최신 다섯 건만 남긴다.
    items = []
    seen_urls = set()
    for posted, title, url in sorted(entries, key=lambda entry: entry[0], reverse=True):
        if url in seen_urls:
            continue
        seen_urls.add(url)
        date_kst = posted.isoformat(sep=" ", timespec="minutes")[:16]
        items.append({"title": title, "detail": f"{date_kst} KST", "url": url, "date_kst": date_kst})
        if len(items) == 5:
            break
    if len(items) < 5:
        raise CollectionError(f"Atom 피드에서 중복을 제외한 글이 {len(items)}건만 확인됐습니다.")
    return items


def write_json(path, content, cache_dir):
    # 임시 파일을 완전히 쓰고 교체해 실행이 중단돼도 이전 결과를 보존한다.
    cache_dir.mkdir(exist_ok=True)
    temporary = NamedTemporaryFile(mode="w", encoding="utf-8", dir=cache_dir, suffix=".tmp", delete=False)
    temporary_path = Path(temporary.name)
    try:
        with temporary:
            temporary.write(content + "\n")
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)


def main():
    cache_dir = ROOT / ".cache"
    cache_file = cache_dir / f"{SOURCE_ID}.json"
    try:
        if cache_file.is_file():
            content = cache_file.read_text(encoding="utf-8").rstrip("\n")
            json.loads(content)
        else:
            result = collect()
            content = json.dumps(result, ensure_ascii=False, indent=2)
            write_json(cache_file, content, cache_dir)
        write_json(ROOT / "collected.json", content, cache_dir)
    except (CollectionError, OSError, ValueError, ET.ParseError) as error:
        print(f"수집 실패: {error}", file=sys.stderr)
        return 1
    print(content)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
