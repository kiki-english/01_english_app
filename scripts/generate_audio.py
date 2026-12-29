# -*- coding: utf-8 -*-
"""
Batch generate offline natural American English MP3 audio files using edge-tts.
Reads data/classic_900.json and data/my_daily.json -> saves MP3s to audio/<id>.mp3.
Also refreshes data/bundle.js so file:// opening stays in sync after you edit my_daily.json.

Usage:
  python scripts/generate_audio.py
  python scripts/generate_audio.py --force          # 默认 Jenny / Andrew 逐句交替
  python scripts/generate_audio.py --voice en-US-JennyNeural --force
  python scripts/generate_audio.py --only daily
"""
import argparse
import asyncio
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

import edge_tts

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

ROOT = Path(__file__).resolve().parent.parent
CLASSIC_JSON = ROOT / "data" / "classic_900.json"
DAILY_JSON = ROOT / "data" / "my_daily.json"
BUNDLE_JS = ROOT / "data" / "bundle.js"
AUDIO_DIR = ROOT / "audio"
VOICE_FEMALE = "en-US-JennyNeural"
VOICE_MALE = "en-US-AndrewMultilingualNeural"


def detect_proxy(cli_proxy: str = "") -> str:
    if cli_proxy:
        return cli_proxy
    for key in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy"):
        val = os.environ.get(key)
        if val:
            if val.startswith("https://127.0.0.1") or val.startswith("https://localhost"):
                val = "http://" + val[len("https://"):]
            return val
    proxies = urllib.request.getproxies()
    val = proxies.get("http") or proxies.get("https") or ""
    if val.startswith("https://127.0.0.1") or val.startswith("https://localhost"):
        val = "http://" + val[len("https://"):]
    return val


def load_sentences(only: str):
    classic = json.loads(CLASSIC_JSON.read_text(encoding="utf-8")) if CLASSIC_JSON.exists() else []
    daily = json.loads(DAILY_JSON.read_text(encoding="utf-8")) if DAILY_JSON.exists() else []

    # 男女声交替：按「经典 + 个人」合并后的序号，奇数句 Jenny（女），偶数句 Andrew（男）
    for idx, it in enumerate(classic + daily):
        it["_voice"] = VOICE_FEMALE if idx % 2 == 0 else VOICE_MALE

    # Refresh bundle.js so file:// opening always works
    strip = lambda arr: [{k: v for k, v in x.items() if k != "_voice"} for x in arr]
    classic_json_str = json.dumps(strip(classic), ensure_ascii=False)
    daily_json_str = json.dumps(strip(daily), ensure_ascii=False)
    bundle_content = (
        "// Auto-generated fallback bundle for file:// access.\n"
        "// When served via HTTP, index.html fetches data/classic_900.json and data/my_daily.json live.\n"
        f"window.__CLASSIC_900__ = {classic_json_str};\n"
        f"window.__MY_DAILY__ = {daily_json_str};\n"
    )
    BUNDLE_JS.write_text(bundle_content, encoding="utf-8")

    if only == "classic":
        return classic
    if only == "daily":
        return daily
    return daily + classic


async def generate_one(sem, item, voice, rate, proxy, force, stats):
    sid = item["id"]
    text = item["en"].strip()
    rel_audio = item.get("audio") or f"audio/{sid}.mp3"
    out_path = ROOT / rel_audio
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if not force and out_path.exists() and out_path.stat().st_size > 1024:
        stats["skipped"] += 1
        return True

    tmp_path = out_path.with_suffix(".mp3.tmp")
    async with sem:
        for attempt in range(1, 5):
            try:
                kwargs = {"rate": rate}
                if proxy:
                    kwargs["proxy"] = proxy
                use_voice = voice if voice != "alternate" else item.get("_voice", VOICE_FEMALE)
                comm = edge_tts.Communicate(text, use_voice, **kwargs)
                await comm.save(str(tmp_path))
                if tmp_path.exists() and tmp_path.stat().st_size > 512:
                    os.replace(tmp_path, out_path)
                    stats["done"] += 1
                    total_proc = stats["done"] + stats["skipped"] + stats["failed"]
                    if stats["done"] % 50 == 0 or total_proc == stats["total"]:
                        elapsed = time.time() - stats["start"]
                        print(
                            f"[{total_proc}/{stats['total']}] done={stats['done']} skipped={stats['skipped']} failed={stats['failed']} ({elapsed:.1f}s)",
                            flush=True,
                        )
                    return True
            except Exception as e:
                if tmp_path.exists():
                    try:
                        tmp_path.unlink()
                    except OSError:
                        pass
                if attempt == 4:
                    stats["failed"] += 1
                    stats["errors"].append((sid, str(e)))
                    print(f"FAIL {sid}: {e}", flush=True)
                    return False
                await asyncio.sleep(1.2 * attempt)
    return False


SELF_INTRO_TEMPLATES = {
    "C003": "I'm {name}.",
    "C061": "I'm {name}.",
    "C077": "My name is {name}.",
    "C078": "Just call me {name}.",
    "C559": "This is {name} speaking.",
}


async def run(args):
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    items = load_sentences(args.only)
    if args.ids:
        wanted = {x.strip() for x in args.ids.split(",") if x.strip()}
        items = [it for it in items if it["id"] in wanted]
        args.force = True
    if args.name:
        custom = args.name.strip()
        target_items = []
        for it in items:
            if it["id"] in SELF_INTRO_TEMPLATES:
                copy_it = dict(it)
                copy_it["en"] = SELF_INTRO_TEMPLATES[it["id"]].format(name=custom)
                target_items.append(copy_it)
        items = target_items
        args.force = True
        print(f"Custom name mode: regenerating {len(items)} self-intro MP3s for '{custom}'", flush=True)
    proxy = detect_proxy(args.proxy)
    print(
        f"Voice: {args.voice} | Rate: {args.rate} | Items: {len(items)} | Concurrency: {args.concurrency} | Proxy: {proxy or 'direct'}",
        flush=True,
    )

    stats = {
        "total": len(items),
        "done": 0,
        "skipped": 0,
        "failed": 0,
        "errors": [],
        "start": time.time(),
    }
    sem = asyncio.Semaphore(args.concurrency)
    tasks = [
        generate_one(sem, item, args.voice, args.rate, proxy, args.force, stats)
        for item in items
    ]
    await asyncio.gather(*tasks)

    elapsed = time.time() - stats["start"]
    print(
        f"FINISHED in {elapsed:.1f}s -> done={stats['done']}, skipped={stats['skipped']}, failed={stats['failed']}",
        flush=True,
    )
    if stats["errors"]:
        print("Failed IDs:", [x[0] for x in stats["errors"]], flush=True)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Generate offline US English MP3s with edge-tts")
    parser.add_argument("--voice", default="alternate", help="'alternate' = Jenny/Andrew 逐句交替（默认），或指定单一音色名")
    parser.add_argument("--rate", default="+0%", help="Speech rate (default: +0%%)")
    parser.add_argument("--concurrency", type=int, default=8, help="Concurrent requests (default: 8)")
    parser.add_argument("--proxy", default="", help="Optional HTTP proxy URL")
    parser.add_argument("--only", choices=["all", "classic", "daily"], default="all", help="Which bank to generate")
    parser.add_argument("--name", default="", help="Optional custom English name (regenerates the 5 self-intro MP3s)")
    parser.add_argument("--ids", default="", help="只重新生成指定 ID（逗号分隔），用于补生成失败句")
    parser.add_argument("--force", action="store_true", help="Overwrite existing MP3 files")
    args = parser.parse_args()
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
