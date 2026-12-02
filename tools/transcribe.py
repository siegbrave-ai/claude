"""階段 1 聽打：影片 → 逐字稿（.srt + .txt），免費、在自己電腦上跑。

用法：
    python tools/transcribe.py "D:\\剪片小幫手\\專案A\\毛片.mp4"
    python tools/transcribe.py 毛片.mp4 --model small        # 電腦慢就用 small

需要：ffmpeg、Python 套件 faster-whisper、numpy
    pip install faster-whisper numpy
第一次跑會下載 Whisper 模型（medium 約 1.5 GB），之後就不用。
選用：pip install opencc-python-reimplemented → 自動轉成繁體。

輸出（放在影片旁邊）：
    毛片.srt   每句一條，給審片小幫手和 Claude Code 用
    毛片.txt   帶時間的純文字逐字稿
"""
import argparse
import os
import subprocess
import sys
import tempfile
import wave


def ts_srt(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def ts_txt(t):
    return f"{int(t // 60):02d}:{t % 60:05.2f}"


def load_wav(path):
    import numpy as np
    with wave.open(path) as w:
        data = w.readframes(w.getnframes())
    return np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="影片聽打成逐字稿")
    ap.add_argument("video")
    ap.add_argument("--model", default="medium", help="tiny / base / small / medium / large-v3（預設 medium）")
    ap.add_argument("--lang", default="zh")
    ap.add_argument("--prompt", default="以下是繁體中文的影片逐字稿，主題是 AI 工具的開箱、測試與教學，常提到 Claude、Claude Code、ChatGPT。",
                    help="提示詞：放常出現的專有名詞可以減少錯字")
    a = ap.parse_args()

    video = os.path.abspath(a.video)
    if not os.path.isfile(video):
        sys.exit(f"找不到影片：{video}")
    stem = os.path.splitext(video)[0]

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("缺少 faster-whisper，請先執行：pip install faster-whisper numpy")

    to_trad = None
    try:
        import opencc
        to_trad = opencc.OpenCC("s2twp").convert
    except Exception:
        pass

    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "audio.wav")
        print("1/2 抽出音軌…", flush=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vn", "-ac", "1", "-ar", "16000", wav], check=True)
        audio = load_wav(wav)  # 用 numpy 讀，避開 faster-whisper 讀檔套件的版本問題

    print(f"2/2 聽打中（模型 {a.model}，長片要等一陣子）…", flush=True)
    model = WhisperModel(a.model, device="auto", compute_type="int8")
    segs, _ = model.transcribe(audio, language=a.lang, beam_size=5, vad_filter=True, initial_prompt=a.prompt)

    srt, txt, n = [], [], 0
    for s in segs:
        text = s.text.strip()
        if to_trad:
            text = to_trad(text)
        if not text:
            continue
        n += 1
        srt.append(f"{n}\n{ts_srt(s.start)} --> {ts_srt(s.end)}\n{text}\n")
        txt.append(f"[{ts_txt(s.start)} → {ts_txt(s.end)}] {text}")
        print(txt[-1], flush=True)

    with open(stem + ".srt", "w", encoding="utf-8") as f:
        f.write("\n".join(srt))
    with open(stem + ".txt", "w", encoding="utf-8") as f:
        f.write("\n".join(txt) + "\n")
    print(f"\n完成：{n} 句\n  {stem}.srt\n  {stem}.txt")
    if not to_trad:
        print("（提示：pip install opencc-python-reimplemented 之後會自動轉繁體）")


if __name__ == "__main__":
    main()
