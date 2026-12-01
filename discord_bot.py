import argparse
import http.client
import json
import math
import os
import re
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


ROOT = Path(__file__).resolve().parent
WEBHOOK_KEY = "DISCORD_WEBHOOK_URL"
USER_AGENT = "DiscordBot (https://github.com/danpa9/cnc-2026-hjy, 1.0)"
LICENSE_LINKS = {
    "CC BY 4.0": "https://creativecommons.org/licenses/by/4.0/",
    "CC BY-SA 4.0": "https://creativecommons.org/licenses/by-sa/4.0/",
    "CC BY-SA 3.0": "https://creativecommons.org/licenses/by-sa/3.0/",
}


class BotError(Exception):
    pass


class SafeArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        # 잘못 입력한 인자에도 비밀 값이 있을 수 있으므로 그대로 출력하지 않는다.
        super().error("지원하는 옵션은 --send와 --help입니다.")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # 리디렉션으로 POST를 반복하거나 웹후크 주소를 다른 곳에 보내지 않는다.
        return None


def required_text(record, key, label, limit):
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise BotError(f"메시지 구성 실패. {label} 값이 비어 있거나 문자열이 아닙니다.")
    value = value.strip()
    if len(value) > limit:
        raise BotError(f"메시지 구성 실패. {label} 값이 Discord 제한 {limit}자를 초과했습니다.")
    return value


def public_link(record, key, label, limit):
    value = required_text(record, key, label, limit)
    try:
        parts = urlsplit(value)
        if (parts.scheme in ("https", "http") and parts.hostname and parts.username is None
                and not any(char.isspace() or char in "<>" for char in value)):
            return value
    except ValueError:
        pass
    raise BotError(f"메시지 구성 실패. {label}에 유효한 HTTP 또는 HTTPS 링크가 필요합니다.")


def make_payload(data):
    if not isinstance(data, dict):
        raise BotError("메시지 구성 실패. collected.json의 최상위 값은 객체여야 합니다.")
    items = data.get("items")
    if not isinstance(items, list) or len(items) != 5 or any(not isinstance(item, dict) for item in items):
        raise BotError("메시지 구성 실패. collected.json에 올바른 항목 5건이 필요합니다.")
    title = required_text(data, "title", "메시지 제목", 256)
    source_name = required_text(data, "source_name", "출처 이름", 2000)
    source_url = public_link(data, "source_url", "출처 링크", 512)
    license_name = data.get("license")
    if "license" not in data or (license_name is not None and (
            not isinstance(license_name, str) or license_name not in LICENSE_LINKS)):
        raise BotError("메시지 구성 실패. collected.json의 라이선스 값 또는 링크를 확인해 주세요.")

    fields = []
    for number, item in enumerate(items, 1):
        name = required_text(item, "title", f"{number}번 항목 제목", 256)
        detail = required_text(item, "detail", f"{number}번 항목 설명", 1024)
        url = public_link(item, "url", f"{number}번 항목 링크", 1024)
        value = f"{detail}\n<{url}>"
        if len(value) > 1024:
            raise BotError(f"메시지 구성 실패. {number}번 항목의 설명과 링크가 합계 1024자를 초과했습니다.")
        fields.append({"name": name, "value": value, "inline": False})

    footer = f"출처 · {source_name}"
    buttons = [{"type": 2, "style": 5, "label": "출처 보기", "url": source_url}]
    if license_name is not None:
        footer += f" | 데이터 가공 · {license_name}"
        buttons.append({"type": 2, "style": 5, "label": "라이선스 보기", "url": LICENSE_LINKS[license_name]})

    total = len(title) + len(footer) + sum(len(field["name"]) + len(field["value"]) for field in fields)
    if len(footer) > 2048 or total > 6000:
        raise BotError("메시지 구성 실패. Embed의 하단 표기 또는 전체 길이가 Discord 제한을 초과했습니다.")

    # 한 Embed 안에 항목 전체를 넣고 하단 버튼으로 출처와 라이선스를 연결한다.
    payload = {
        "embeds": [{"title": title, "fields": fields, "footer": {"text": footer}}],
        "components": [{"type": 1, "components": buttons}],
        "allowed_mentions": {"parse": []},
    }
    embeds = payload["embeds"]
    if len(embeds) != 1 or len(embeds[0]["fields"]) != len(items) or any(field["inline"] for field in fields):
        raise BotError("전송 전 검증 실패. Embed가 1개이고 항목별 세로 필드가 5개여야 합니다.")
    return payload


def webhook_endpoint():
    env_file = ROOT / ".env"
    try:
        lines = env_file.read_text(encoding="utf-8-sig").splitlines()
    except FileNotFoundError:
        value = os.environ.get(WEBHOOK_KEY, "")
    except (OSError, UnicodeError):
        raise BotError("웹후크 설정 실패. .env 파일의 읽기 권한과 UTF-8 인코딩을 확인해 주세요.") from None
    else:
        value = ""
        for line in lines:
            key, sep, raw = line.strip().removeprefix("export ").partition("=")
            if sep and key.strip() == WEBHOOK_KEY:
                value = re.split(r"\s+#", raw, maxsplit=1)[0].strip()
                if len(value) >= 2 and value[0] in ("'", '"') and value[-1] == value[0]:
                    value = value[1:-1]

    value = value.strip()
    if not value:
        raise BotError("웹후크 설정 실패. 저장소 루트의 .env에 DISCORD_WEBHOOK_URL을 설정해 주세요.")

    try:
        parts = urlsplit(value)
        if (parts.scheme == "https" and parts.netloc.lower() in ("discord.com", "ptb.discord.com", "canary.discord.com", "discordapp.com")
                and re.fullmatch(r"/api/(?:v\d+/)?webhooks/\d+/[A-Za-z0-9_-]+/?", parts.path)
                and not parts.fragment and not any(char.isspace() for char in value)):
            query = dict(parse_qsl(parts.query, keep_blank_values=True))
            query.update(wait="true", with_components="true")
            return urlunsplit(parts._replace(query=urlencode(query)))
    except ValueError:
        pass
    raise BotError("웹후크 설정 실패. Discord에서 웹후크 주소를 다시 복사해 .env 설정을 확인해 주세요.")


def rate_limit_wait(error):
    try:
        body = json.loads(error.read(8192))
    except (ValueError, OSError, http.client.HTTPException):
        body = None
    # 응답 본문을 출력하지 않고 공식 응답에 담긴 대기 시간만 읽는다.
    candidates = (error.headers.get("Retry-After"), body.get("retry_after") if isinstance(body, dict) else None)
    waits = []
    for candidate in candidates:
        try:
            seconds = float(candidate)
        except (TypeError, ValueError, OverflowError):
            continue
        if math.isfinite(seconds) and seconds >= 0:
            waits.append(math.ceil(seconds))
    return max(waits, default=None)


def message_matches(message, payload):
    expected_embed = payload["embeds"][0]
    expected_buttons = payload["components"][0]["components"]
    try:
        [embed] = message["embeds"]
        [row] = message["components"]
        fields = [
            {"name": field["name"], "value": field["value"], "inline": field.get("inline", False)}
            for field in embed["fields"]
        ]
        return (
            bool(message["id"])
            and embed["title"] == expected_embed["title"]
            and fields == expected_embed["fields"]
            and embed["footer"]["text"] == expected_embed["footer"]["text"]
            and [button["url"] for button in row["components"]] == [button["url"] for button in expected_buttons]
        )
    except (KeyError, TypeError, ValueError, AttributeError):
        return False


def send(payload):
    endpoint = webhook_endpoint()
    try:
        request = Request(
            endpoint,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": USER_AGENT},
            method="POST",
        )
        with build_opener(NoRedirect()).open(request, timeout=20) as response:
            status = response.status
            if status == 204:
                return "Discord API 전송 응답을 받았습니다 (HTTP 204). 채널에서 항목 5건을 확인해 주세요."
            message = json.loads(response.read(65536))
    except HTTPError as error:
        with error:
            status = error.code
            if status in (401, 404):
                raise BotError(f"Discord 전송 실패 (HTTP {status}). 새 웹후크를 만든 뒤 .env를 갱신해 주세요.") from None
            if status == 429:
                wait = rate_limit_wait(error)
                advice = f"최소 {wait}초 뒤에 다시 시도할 수 있습니다." if wait is not None else "응답에서 대기 시간을 확인할 수 없습니다."
                raise BotError(f"Discord 전송 실패 (HTTP 429). {advice} 자동 재전송은 하지 않았습니다.") from None
            if 400 <= status < 500:
                raise BotError(f"Discord 전송 실패 (HTTP {status}). 웹후크의 채널 설정과 메시지 구성을 확인해 주세요.") from None
            raise BotError(f"Discord 전송 확인 실패 (HTTP {status}). 채널을 확인해 주세요. 자동 재전송은 하지 않았습니다.") from None
    except (URLError, OSError, ValueError, http.client.HTTPException):
        raise BotError("Discord 전송 확인 실패. 연결 또는 응답을 확인할 수 없습니다. 채널을 확인해 주세요. 자동 재전송은 하지 않았습니다.") from None

    # wait=true 응답의 메시지에서 항목과 하단 출처 표시를 함께 확인한다.
    if status != 200 or not message_matches(message, payload):
        raise BotError("Discord 전송 응답에서 항목 5건 또는 출처 표기를 확인할 수 없습니다. 채널을 확인해 주세요. 자동 재전송은 하지 않았습니다.")
    return "Discord API가 항목 5건이 담긴 메시지를 확인했습니다 (HTTP 200). 채널에서 실제 표시를 확인해 주세요."


def main(argv=None):
    parser = SafeArgumentParser(description="collected.json의 Discord 메시지를 미리 보거나 전송합니다.", allow_abbrev=False)
    parser.add_argument("--send", action="store_true", help="Discord 웹후크로 메시지를 한 번 전송합니다.")
    args = parser.parse_args(argv)
    try:
        data = json.loads((ROOT / "collected.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        print("데이터 읽기 실패. collected.json이 있으며 올바른 UTF-8 JSON인지 확인해 주세요.", file=sys.stderr)
        return 1

    try:
        payload = make_payload(data)
        if args.send:
            print(send(payload))
        else:
            print("미리보기 · Embed 1개 · 필드 5개")
            print(json.dumps(payload, ensure_ascii=False, indent=2))
    except BotError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
