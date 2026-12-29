# -*- coding: utf-8 -*-
"""
生成「5 句小样试听包」：4 个美音音色 × 同一组 5 句 → samples/voice_test/
打开 samples/voice_test/index.html 即可点击试听挑选音色。

Usage:
  python scripts/make_voice_samples.py
"""
import asyncio
import html
import json
import sys
from pathlib import Path

import edge_tts

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_audio import detect_proxy  # noqa: E402

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "samples" / "voice_test"

VOICES = [
    "en-US-EmmaMultilingualNeural",
    "en-US-AriaNeural",
    "en-US-JennyNeural",
    "en-US-AndrewMultilingualNeural",
]
SAMPLE_IDS = ["C007", "C450", "S001", "S006", "S009"]


def load_samples():
    classic = json.loads((ROOT / "data" / "classic_900.json").read_text(encoding="utf-8"))
    daily = json.loads((ROOT / "data" / "my_daily.json").read_text(encoding="utf-8"))
    by_id = {x["id"]: x for x in classic + daily}
    return [by_id[i] for i in SAMPLE_IDS]


async def gen(voice, idx, item, proxy):
    path = OUT / voice / f"{idx}.mp3"
    path.parent.mkdir(parents=True, exist_ok=True)
    kw = {"proxy": proxy} if proxy else {}
    for attempt in range(1, 5):
        try:
            await edge_tts.Communicate(item["en"], voice, **kw).save(str(path))
            if path.stat().st_size > 512:
                return True
        except Exception as e:  # noqa: BLE001
            if attempt == 4:
                print(f"FAIL {voice} #{idx}: {e}", flush=True)
                return False
            await asyncio.sleep(1.5 * attempt)
    return False


def write_html(items):
    rows = []
    for i, it in enumerate(items, 1):
        cells = "".join(
            f'<button onclick="play(\'{v}/{i}.mp3\', this)">▶ {v.replace("en-US-", "").replace("Neural", "")}</button>'
            for v in VOICES
        )
        rows.append(
            f'<div class="card"><div class="en">{i}. {html.escape(it["en"])}</div>'
            f'<div class="zh">{html.escape(it["zh"])}</div><div class="btns">{cells}</div></div>'
        )
    voice_rows = "".join(
        f'<button class="all" onclick="playAll(\'{v}\', this)">▶ 连播 5 句 · {v.replace("en-US-", "").replace("Neural", "")}</button>'
        for v in VOICES
    )
    page = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>音色小样试听 · 4 选 1</title>
<style>
body{{margin:0;background:#F5F7FA;color:#111827;font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;
padding:calc(16px + env(safe-area-inset-top)) 16px calc(24px + env(safe-area-inset-bottom));max-width:640px;margin:auto}}
h1{{font-size:20px;margin:8px 0 4px}} p{{color:#8B95A5;font-size:13px;margin:0 0 14px}}
.card{{background:#fff;border-radius:16px;padding:14px;margin-bottom:12px;box-shadow:0 4px 18px rgba(17,24,39,.05)}}
.en{{font-size:17px;font-weight:600}} .zh{{color:#8B95A5;font-size:14px;margin:4px 0 10px}}
.btns{{display:grid;grid-template-columns:1fr 1fr;gap:8px}}
button{{border:0;border-radius:10px;padding:10px 6px;background:#EEF3FF;color:#0052FF;font-size:13px;font-weight:600;cursor:pointer}}
button.on{{background:#0052FF;color:#fff}} .all{{width:100%;margin-bottom:8px;padding:12px}}
</style></head><body>
<h1>音色小样试听（4 选 1）</h1>
<p>同一组 5 句，分别由 4 个 edge-tts 美音音色朗读。听完告诉我选哪个，再批量生成全量音频。</p>
<div class="card">{voice_rows}</div>
{''.join(rows)}
<script>
const a=new Audio();let q=[],cur=null;
function mark(b){{document.querySelectorAll('button.on').forEach(x=>x.classList.remove('on'));if(b)b.classList.add('on');}}
function play(src,b){{q=[];a.src=src;a.play();mark(b);}}
function playAll(v,b){{q=[1,2,3,4,5].map(i=>v+'/'+i+'.mp3');mark(b);next();}}
function next(){{if(!q.length){{mark(null);return;}}a.src=q.shift();a.play();}}
a.onended=()=>{{if(q.length)setTimeout(next,700);else mark(null);}};
</script></body></html>"""
    (OUT / "index.html").write_text(page, encoding="utf-8")


async def main():
    items = load_samples()
    proxy = detect_proxy("")
    print(f"Proxy: {proxy or 'direct'}", flush=True)
    results = await asyncio.gather(
        *[gen(v, i, it, proxy) for v in VOICES for i, it in enumerate(items, 1)]
    )
    write_html(items)
    print(f"OK {sum(results)}/{len(results)} -> {OUT / 'index.html'}", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
