#!/usr/bin/env python3
"""Generate one original post and publish it to the configured social platforms."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import textwrap
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Any


OPENAI_URL = "https://api.openai.com/v1/chat/completions"
TIKTOK_API = "https://open.tiktokapis.com/v2"
YOUTUBE_UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
MAX_TIKTOK_VIDEO_BYTES = 64 * 1024 * 1024

REQUIRED_SECRETS = (
    "OPENAI_API_KEY",
    "CLOUDINARY_CLOUD_NAME",
    "CLOUDINARY_API_KEY",
    "CLOUDINARY_API_SECRET",
    "INSTAGRAM_USER_ID",
    "INSTAGRAM_ACCESS_TOKEN",
    "TIKTOK_CLIENT_KEY",
    "TIKTOK_CLIENT_SECRET",
    "TIKTOK_REFRESH_TOKEN",
    "YOUTUBE_CLIENT_ID",
    "YOUTUBE_CLIENT_SECRET",
    "YOUTUBE_REFRESH_TOKEN",
)


def request_bytes(
    url: str,
    *,
    data: bytes | None = None,
    headers: dict[str, str] | None = None,
    method: str | None = None,
) -> bytes:
    request = urllib.request.Request(
        url, data=data, headers=headers or {}, method=method
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"HTTP request failed with status {error.code}") from None
    except urllib.error.URLError:
        raise RuntimeError("HTTP request failed to reach the service") from None


def request_json(
    url: str,
    *,
    data: bytes | None = None,
    headers: dict[str, str] | None = None,
    method: str | None = None,
) -> dict[str, Any]:
    raw = request_bytes(url, data=data, headers=headers, method=method)
    try:
        result = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise RuntimeError("Service returned invalid JSON") from None
    if not isinstance(result, dict):
        raise RuntimeError("Service returned an unexpected response")
    error = result.get("error")
    if error is not None:
        if not isinstance(error, dict) or error.get("code") not in (None, "ok", "0"):
            raise RuntimeError("Service rejected the request")
    return result


def require_fields(value: dict[str, Any], names: tuple[str, ...]) -> None:
    missing = [
        name
        for name in names
        if not isinstance(value.get(name), str) or not value[name].strip()
    ]
    if missing:
        raise RuntimeError(f"Generated content is missing required fields: {', '.join(missing)}")


def generate_content() -> dict[str, Any]:
    prompt = (
        "Create original, evergreen football social content focused mainly on FC "
        "Barcelona and Lionel Messi. Do not claim to represent or be affiliated with "
        "them. Avoid unverified or time-sensitive facts, match results, statistics, "
        "quotes, transfers, and news. Do not invent facts. Prefer clearly labeled "
        "opinion or general football commentary. Do not use copyrighted lyrics or "
        "quotes. Return JSON only with these string fields: headline (at most 8 words), "
        "visual_text (at most 20 words), instagram_caption (include a few relevant "
        "hashtags), tiktok_title (at most 90 characters), youtube_title (at most 90 "
        "characters), youtube_description. Make the post engaging but not misleading."
    )
    response = request_json(
        OPENAI_URL,
        data=json.dumps(
            {
                "model": "gpt-4o-mini",
                "response_format": {"type": "json_object"},
                "messages": [
                    {
                        "role": "system",
                        "content": "You write accurate, original football social content.",
                    },
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.8,
            }
        ).encode(),
        headers={
            "Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
            "Content-Type": "application/json",
        },
    )
    try:
        content = json.loads(response["choices"][0]["message"]["content"])
    except (KeyError, IndexError, TypeError, json.JSONDecodeError):
        raise RuntimeError("Content generation returned an invalid result") from None
    if not isinstance(content, dict):
        raise RuntimeError("Content generation returned an invalid result")
    require_fields(
        content,
        (
            "headline",
            "visual_text",
            "instagram_caption",
            "tiktok_title",
            "youtube_title",
            "youtube_description",
        ),
    )
    if (
        len(content["headline"].split()) > 8
        or len(content["visual_text"].split()) > 20
    ):
        raise RuntimeError("Generated visual text exceeded the configured limits")
    if len(content["tiktok_title"]) > 90 or len(content["youtube_title"]) > 100:
        raise RuntimeError("Generated title exceeded a platform limit")
    return content


def safe_drawtext_file(path: Path, text: str, width: int) -> None:
    cleaned = "".join(char for char in text if char.isprintable() or char == "\n")
    path.write_text(textwrap.fill(cleaned, width=width), encoding="utf-8")


def make_media(content: dict[str, Any], directory: Path) -> tuple[Path, Path]:
    headline = directory / "headline.txt"
    visual_text = directory / "visual.txt"
    safe_drawtext_file(headline, content["headline"], width=20)
    safe_drawtext_file(visual_text, content["visual_text"], width=28)
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    image = directory / "instagram.jpg"
    video = directory / "short.mp4"

    image_filter = (
        f"drawtext=fontfile={font}:textfile={headline}:expansion=none:"
        "fontcolor=white:fontsize=72:x=(w-text_w)/2:y=430:"
        "box=1:boxcolor=0x07111ddd:boxborderw=40,"
        f"drawtext=fontfile={font}:textfile={visual_text}:expansion=none:"
        "fontcolor=0xe6b84a:fontsize=38:x=(w-text_w)/2:y=650:"
        "box=1:boxcolor=0x07111ddd:boxborderw=28"
    )
    video_filter = (
        f"drawtext=fontfile={font}:textfile={headline}:expansion=none:"
        "fontcolor=white:fontsize=76:x=(w-text_w)/2:y=700:"
        "box=1:boxcolor=0x07111ddd:boxborderw=44,"
        f"drawtext=fontfile={font}:textfile={visual_text}:expansion=none:"
        "fontcolor=0xe6b84a:fontsize=40:x=(w-text_w)/2:y=930:"
        "box=1:boxcolor=0x07111ddd:boxborderw=32"
    )
    run_ffmpeg(
        [
            "-f", "lavfi", "-i", "color=c=0x10243a:s=1080x1350:d=1",
            "-vf", image_filter, "-frames:v", "1", "-q:v", "3", str(image),
        ]
    )
    run_ffmpeg(
        [
            "-f", "lavfi", "-i", "color=c=0x10243a:s=1080x1920:r=30:d=12",
            "-vf", video_filter, "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", "-an", str(video),
        ]
    )
    return image, video


def run_ffmpeg(arguments: list[str]) -> None:
    try:
        result = subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *arguments],
            check=False,
            capture_output=True,
            text=True,
            timeout=300,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        raise RuntimeError("FFmpeg is unavailable or timed out") from None
    if result.returncode:
        raise RuntimeError("FFmpeg could not create the post media")


def form_post(url: str, values: dict[str, str]) -> dict[str, Any]:
    return request_json(
        url,
        data=urllib.parse.urlencode(values).encode(),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )


def multipart_post(
    url: str,
    values: dict[str, str],
    field: str,
    filename: str,
    content: bytes,
) -> dict[str, Any]:
    boundary = f"----copilot{uuid.uuid4().hex}"
    pieces: list[bytes] = []
    for key, value in values.items():
        pieces.extend(
            [
                f"--{boundary}\r\n".encode(),
                f'Content-Disposition: form-data; name="{key}"\r\n\r\n'.encode(),
                value.encode(),
                b"\r\n",
            ]
        )
    pieces.extend(
        [
            f"--{boundary}\r\n".encode(),
            f'Content-Disposition: form-data; name="{field}"; filename="{filename}"\r\n'.encode(),
            b"Content-Type: image/jpeg\r\n\r\n",
            content,
            b"\r\n",
            f"--{boundary}--\r\n".encode(),
        ]
    )
    return request_json(
        url,
        data=b"".join(pieces),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )


def cloudinary_signature(values: dict[str, str], secret: str) -> str:
    source = "&".join(f"{key}={values[key]}" for key in sorted(values)) + secret
    return hashlib.sha1(source.encode()).hexdigest()


def upload_instagram_image(image_path: Path) -> str:
    cloud = os.environ["CLOUDINARY_CLOUD_NAME"]
    api_key = os.environ["CLOUDINARY_API_KEY"]
    values = {
        "timestamp": str(int(time.time())),
        "public_id": f"social/daily-{uuid.uuid4().hex}",
    }
    signature = cloudinary_signature(values, os.environ["CLOUDINARY_API_SECRET"])
    response = multipart_post(
        f"https://api.cloudinary.com/v1_1/{cloud}/image/upload",
        {**values, "api_key": api_key, "signature": signature},
        "file",
        image_path.name,
        image_path.read_bytes(),
    )
    url = response.get("secure_url")
    if not isinstance(url, str) or not url.startswith("https://"):
        raise RuntimeError("Media host did not return a secure image URL")
    return url


def publish_instagram(content: dict[str, Any], image_url: str) -> None:
    version = os.environ["META_GRAPH_API_VERSION"]
    user_id = os.environ["INSTAGRAM_USER_ID"]
    token = os.environ["INSTAGRAM_ACCESS_TOKEN"]
    base = f"https://graph.facebook.com/{version}/{user_id}"
    container = form_post(
        f"{base}/media",
        {
            "image_url": image_url,
            "caption": content["instagram_caption"],
            "access_token": token,
        },
    )
    creation_id = container.get("id")
    if not isinstance(creation_id, str):
        raise RuntimeError("Instagram did not return a media container ID")
    status_url = (
        f"https://graph.facebook.com/{version}/{creation_id}?"
        + urllib.parse.urlencode({"fields": "status_code", "access_token": token})
    )
    for _ in range(24):
        status = request_json(status_url).get("status_code")
        if status == "FINISHED":
            break
        if status in ("ERROR", "EXPIRED"):
            raise RuntimeError("Instagram media processing failed")
        time.sleep(5)
    else:
        raise RuntimeError("Instagram media processing timed out")
    published = form_post(
        f"{base}/media_publish",
        {"creation_id": creation_id, "access_token": token},
    )
    if not isinstance(published.get("id"), str):
        raise RuntimeError("Instagram did not confirm publication")


def refresh_tiktok_token() -> str:
    response = form_post(
        f"{TIKTOK_API}/oauth/token/",
        {
            "client_key": os.environ["TIKTOK_CLIENT_KEY"],
            "client_secret": os.environ["TIKTOK_CLIENT_SECRET"],
            "grant_type": "refresh_token",
            "refresh_token": os.environ["TIKTOK_REFRESH_TOKEN"],
        },
    )
    token = response.get("access_token")
    if not isinstance(token, str):
        raise RuntimeError("TikTok did not return an access token")
    print("TikTok returned refreshed credentials; check token rotation settings.")
    return token


def publish_tiktok(content: dict[str, Any], video_path: Path) -> None:
    access_token = refresh_tiktok_token()
    creator = request_json(
        f"{TIKTOK_API}/post/publish/creator_info/query/",
        data=b"{}",
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json; charset=UTF-8",
        },
        method="POST",
    )
    creator_info = creator.get("data", {})
    options = creator_info.get("privacy_level_options", [])
    if "PUBLIC_TO_EVERYONE" not in options:
        raise RuntimeError("TikTok account does not currently allow public posting")

    media = video_path.read_bytes()
    if len(media) > MAX_TIKTOK_VIDEO_BYTES:
        raise RuntimeError("Generated TikTok video exceeds the 64 MB upload limit")
    init = request_json(
        f"{TIKTOK_API}/post/publish/video/init/",
        data=json.dumps(
            {
                "post_info": {
                    "title": content["tiktok_title"],
                    "privacy_level": "PUBLIC_TO_EVERYONE",
                    "disable_duet": False,
                    "disable_comment": False,
                    "disable_stitch": False,
                    "is_aigc": True,
                },
                "source_info": {
                    "source": "FILE_UPLOAD",
                    "video_size": len(media),
                    "chunk_size": max(5 * 1024 * 1024, len(media)),
                    "total_chunk_count": 1,
                },
            }
        ).encode(),
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json; charset=UTF-8",
        },
        method="POST",
    )
    data = init.get("data", {})
    publish_id, upload_url = data.get("publish_id"), data.get("upload_url")
    if not isinstance(publish_id, str) or not isinstance(upload_url, str):
        raise RuntimeError("TikTok did not initialize the video upload")
    request_bytes(
        upload_url,
        data=media,
        headers={
            "Content-Type": "video/mp4",
            "Content-Range": f"bytes 0-{len(media) - 1}/{len(media)}",
        },
        method="PUT",
    )
    status_url = f"{TIKTOK_API}/post/publish/status/fetch/"
    for _ in range(24):
        status = request_json(
            status_url,
            data=json.dumps({"publish_id": publish_id}).encode(),
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json; charset=UTF-8",
            },
            method="POST",
        ).get("data", {})
        state = status.get("status")
        if state == "PUBLISH_COMPLETE":
            return
        if state in ("FAILED", "SEND_TO_USER_INBOX", "IN_PROGRESS"):
            if state == "FAILED":
                raise RuntimeError("TikTok reported that the post failed")
            time.sleep(5)
            continue
        time.sleep(5)
    raise RuntimeError("TikTok publication status timed out")


def youtube_access_token() -> str:
    response = form_post(
        "https://oauth2.googleapis.com/token",
        {
            "client_id": os.environ["YOUTUBE_CLIENT_ID"],
            "client_secret": os.environ["YOUTUBE_CLIENT_SECRET"],
            "refresh_token": os.environ["YOUTUBE_REFRESH_TOKEN"],
            "grant_type": "refresh_token",
        },
    )
    token = response.get("access_token")
    if not isinstance(token, str):
        raise RuntimeError("Google did not return an access token")
    return token


def publish_youtube(content: dict[str, Any], video_path: Path) -> None:
    boundary = f"----copilot{uuid.uuid4().hex}"
    metadata = json.dumps(
        {
            "snippet": {
                "title": content["youtube_title"],
                "description": content["youtube_description"],
                "categoryId": "17",
            },
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
        }
    ).encode()
    video = video_path.read_bytes()
    body = b"".join(
        [
            f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode(),
            metadata,
            f"\r\n--{boundary}\r\nContent-Type: video/mp4\r\n\r\n".encode(),
            video,
            f"\r\n--{boundary}--".encode(),
        ]
    )
    response = request_json(
        f"{YOUTUBE_UPLOAD_URL}?uploadType=multipart&part=snippet,status",
        data=body,
        headers={
            "Authorization": f"Bearer {youtube_access_token()}",
            "Content-Type": f"multipart/related; boundary={boundary}",
        },
    )
    if not isinstance(response.get("id"), str):
        raise RuntimeError("YouTube did not confirm publication")


def check_configuration() -> None:
    missing = [name for name in REQUIRED_SECRETS if not os.environ.get(name, "").strip()]
    if missing:
        raise RuntimeError(
            "Publishing is not configured. Add the required GitHub Actions secrets: "
            + ", ".join(missing)
        )
    graph_version = os.environ.get("META_GRAPH_API_VERSION", "").strip()
    if not graph_version:
        raise RuntimeError("Set the META_GRAPH_API_VERSION GitHub Actions variable")
    if not graph_version.startswith("v"):
        raise RuntimeError("META_GRAPH_API_VERSION must be a supported version such as vXX.0")


def main() -> int:
    try:
        check_configuration()
        content = generate_content()
        with tempfile.TemporaryDirectory(prefix="social-post-") as temp_dir:
            image, video = make_media(content, Path(temp_dir))
            image_url = upload_instagram_image(image)
            publish_instagram(content, image_url)
            print("Instagram: published.")
            publish_tiktok(content, video)
            print("TikTok: published.")
            publish_youtube(content, video)
            print("YouTube: published.")
    except Exception as error:
        print(f"Publishing stopped: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
