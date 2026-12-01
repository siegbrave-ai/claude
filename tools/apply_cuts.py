"""把審片小幫手的「刪除片段」套到影片上，字幕時間一起往前移。

用法：
    python tools/apply_cuts.py 初剪v1.mp4 --review 審片意見_初剪v1_20261201_2330.md --srt 初剪v1.srt
    python tools/apply_cuts.py 初剪v1.mp4 --cut 12.3-14.05 --cut 1:02.5-1:04     # 不用審片檔，直接給範圍
    加 --dry-run：只檢查、不輸出影片

輸出（放在影片旁邊）：初剪v1_剪.mp4、初剪v1_剪.srt
會自動檢查踩雷 A1：刪除點如果落在一句話中間，會列出警告（要有 --srt 才能檢查）。
"""
import argparse
import os
import re
import subprocess
import sys

TIME = r"(?:\d+:)?\d{1,2}:\d{2}(?:\.\d+)?|\d+(?:\.\d+)?"


def parse_t(s):
    s = s.strip().replace(",", ".")
    parts = [float(x) for x in s.split(":")]
    t = 0.0
    for p in parts:
        t = t * 60 + p
    return t


def fmt(t):
    return f"{int(t // 60):02d}:{t % 60:05.2f}"


def cuts_from_review(path):
    """讀審片意見 .md 裡「## 刪除片段」底下的 `1. 00:12.30 → 00:14.05` 這種行。"""
    cuts, on = [], False
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("## "):
                on = line.strip() == "## 刪除片段"
                continue
            m = on and re.match(rf"\s*\d+\.\s*({TIME})\s*(?:→|->)\s*({TIME})", line)
            if m:
                cuts.append((parse_t(m.group(1)), parse_t(m.group(2))))
    return cuts


def merge(rs):
    out = []
    for s, e in sorted(rs):
        if out and s <= out[-1][1] + 0.01:
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out


def read_srt(path):
    txt = open(path, encoding="utf-8-sig").read().replace("\r", "")
    cues = []
    for b in re.split(r"\n\s*\n", txt):
        lines = b.strip().split("\n")
        for i, l in enumerate(lines):
            m = re.match(r"\s*([\d:,.]+)\s*-->\s*([\d:,.]+)", l)
            if m:
                cues.append([parse_t(m.group(1)), parse_t(m.group(2)), "\n".join(lines[i + 1:])])
                break
    return cues


def clean(tx):
    return re.sub(r"<[^>]+>|\{(pos|size):\w+\}", "", tx).replace("\n", " ")


def srt_ts(t):
    ms = int(round(max(0, t) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def duration(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def has_audio(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                        "-of", "csv=p=0", video], capture_output=True, text=True)
    return bool(r.stdout.strip())


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="套用刪除片段")
    ap.add_argument("video")
    ap.add_argument("--review", help="審片小幫手匯出的 .md")
    ap.add_argument("--cut", action="append", default=[], help="直接給範圍，例如 12.3-14.05 或 1:02.5-1:04")
    ap.add_argument("--srt", help="這支影片的字幕（會一起改時間，並檢查踩雷 A1）")
    ap.add_argument("--out", help="輸出檔名（預設：原檔名_剪.mp4）")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    video = os.path.abspath(a.video)
    dur = duration(video)
    cuts = cuts_from_review(a.review) if a.review else []
    for c in a.cut:
        s, e = c.split("-", 1)
        cuts.append((parse_t(s), parse_t(e)))
    cuts = merge([(max(0, s), min(dur, e)) for s, e in cuts if e > s])
    if not cuts:
        sys.exit("沒有刪除片段（審片檔裡「## 刪除片段」是空的？）")

    keeps, t = [], 0.0
    for s, e in cuts:
        if s > t + 0.01:
            keeps.append((t, s))
        t = e
    if dur > t + 0.01:
        keeps.append((t, dur))

    removed = sum(e - s for s, e in cuts)
    print(f"刪除 {len(cuts)} 段，共 {removed:.2f} 秒；{fmt(dur)} → {fmt(dur - removed)}")
    for i, (s, e) in enumerate(cuts, 1):
        print(f"  {i}. {fmt(s)} → {fmt(e)}（{e - s:.2f} 秒）")

    cues = read_srt(a.srt) if a.srt else None
    if cues is None:
        print("\n（沒給 --srt，無法檢查踩雷 A1：刀口有沒有切在話講一半）")
    else:
        warn = []
        for s, e in cuts:
            for b in (s, e):
                for cs, ce, tx in cues:
                    if cs + 0.15 < b < ce - 0.15:
                        warn.append(f"  ⚠️ {fmt(b)} 落在「{clean(tx)}」（{fmt(cs)}–{fmt(ce)}）中間")
        print("\n踩雷 A1 檢查：" + ("沒問題，刀口都不在一句話中間" if not warn else f"{len(warn)} 個刀口可能把話切一半"))
        for w in warn:
            print(w)

    if a.dry_run:
        return

    stem = os.path.splitext(video)[0]
    out = a.out or stem + "_剪.mp4"
    audio = has_audio(video)
    parts, labels = [], ""
    for i, (s, e) in enumerate(keeps):
        parts.append(f"[0:v]trim={s:.3f}:{e:.3f},setpts=PTS-STARTPTS[v{i}]")
        labels += f"[v{i}]"
        if audio:
            fo = max(0, e - s - 0.01)
            parts.append(f"[0:a]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS,"
                         f"afade=t=in:d=0.01,afade=t=out:st={fo:.3f}:d=0.01[a{i}]")  # 接縫淡入淡出 10ms，避免爆音
            labels += f"[a{i}]"
    parts.append(f"{labels}concat=n={len(keeps)}:v=1:a={1 if audio else 0}[v]" + ("[a]" if audio else ""))
    cmd = ["ffmpeg", "-v", "error", "-stats", "-y", "-i", video, "-filter_complex", ";".join(parts), "-map", "[v]"]
    if audio:
        cmd += ["-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", out]
    print("\n輸出影片中…", flush=True)
    subprocess.run(cmd, check=True)
    print(f"完成：{out}")

    if cues is not None:
        def remap(t):
            acc = 0.0
            for s, e in keeps:
                if t <= s:
                    return acc
                if t < e:
                    return acc + t - s
                acc += e - s
            return acc
        lines, n = [], 0
        for cs, ce, tx in cues:
            ns, ne = remap(cs), remap(ce)
            if ne - ns < 0.05:
                continue  # 整句被刪掉了
            n += 1
            lines.append(f"{n}\n{srt_ts(ns)} --> {srt_ts(ne)}\n{tx}\n")
        sout = os.path.splitext(out)[0] + ".srt"
        with open(sout, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        print(f"字幕：{sout}（{len(cues)} → {n} 句）")


if __name__ == "__main__":
    main()
