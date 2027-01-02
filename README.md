# 口语跟读 · 极简版

## 打开方式
- 电脑：双击 `启动本地预览.bat` → 浏览器打开 http://127.0.0.1:8080/
- iPhone：与电脑同一 Wi-Fi，Safari 打开 bat 窗口里显示的 `http://<电脑IP>:8080/` → 分享 →「添加到主屏幕」全屏使用

## 词库
- `data/classic_900.json`：经典句（原 900 句清洗后 855 句）
- `data/my_daily.json`：个人短句
- 页面「设置」里 Ctrl+V 粘贴新增的句子保存在本机浏览器；可「复制为 JSON」并入 `my_daily.json` 后重新生成音频

## 跟读规则
每句连读 5 遍 → 当天全部句子走完算 1 轮 → 共 R1–R4 四轮 = 每句 20 遍。
计划：5 句/天（+1）、8 句/天（+2）、10 句/天（+4，默认）；滚到最后一句后自动回到第 1 句循环。
当天 4 轮全部读完，第二天窗口才往前滑；没读完就继续读那一组。

## 音频（edge-tts）
- 音色：Jenny（女，奇数句）/ Andrew（男，偶数句）逐句交替
- 全量重新生成：`python scripts/generate_audio.py --force`
- 只补个别句：`python scripts/generate_audio.py --ids C001,S003`
- 修改 `my_daily.json` 后补新句（已有的跳过）：`python scripts/generate_audio.py`
- 音色小样：`samples/voice_test/index.html`
