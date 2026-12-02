"""階段 4 上字幕：把 .srt 照風格檔（tools/style.json）燒進影片。

用法：
    python tools/burn_subs.py 初剪v2.mp4 初剪v2_修正.srt
    python tools/burn_subs.py 初剪v2.mp4 初剪v2_修正.srt --frame 12.5    # 只輸出 12.5 秒那一格 .png，先看字幕樣子

讀得懂審片小幫手「⬇ 修正後字幕 (.srt)」的標記：
    <font color="#FF7A1A">關鍵字</font>   變色
    {pos:top} {pos:middle} {pos:bottom}   這句的位置
    {size:small} {size:large} {size:xlarge}   這句的大小
    第二行以後（例如英文）用 en 樣式：橘色、比較小

輸出：初剪v2_字幕.mp4（另外留一份 .ass 字幕檔在旁邊，方便查問題）
"""
import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def ass_color(hex_rgb):
    h = hex_rgb.lstrip("#")
    return f"&H00{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def parse_t(s):
    p = [float(x) for x in s.strip().replace(",", ".").split(":")]
    t = 0.0
    for x in p:
        t = t * 60 + x
    return t


def ass_t(t):
    cs = int(round(max(0, t) * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def read_srt(path):
    txt = open(path, encoding="utf-8-sig").read().replace("\r", "")
    out = []
    for b in re.split(r"\n\s*\n", txt):
        lines = b.strip().split("\n")
        for i, l in enumerate(lines):
            m = re.match(r"\s*([\d:,.]+)\s*-->\s*([\d:,.]+)", l)
            if m:
                out.append((parse_t(m.group(1)), parse_t(m.group(2)), lines[i + 1:]))
                break
    return out


def video_size(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0:s=x", video], capture_output=True, text=True, check=True)
    w, h = r.stdout.strip().split("x")[:2]
    return int(w), int(h)


def line_to_ass(line, base_color):
    """<font color> → ASS 顏色碼；其他 HTML 標籤去掉；大括號跳脫。"""
    line = line.replace("{", "｛").replace("}", "｝")
    line = re.sub(r'<font\s+color="?(#[0-9A-Fa-f]{6})"?\s*>', lambda m: "{\\c" + ass_color(m.group(1)) + "&}", line)
    end_tag = "{\\c" + base_color + "&}"
    line = re.sub(r"</font\s*>", lambda m: end_tag, line)
    return re.sub(r"<[^>]+>", "", line)


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="照風格檔燒字幕")
    ap.add_argument("video")
    ap.add_argument("srt")
    ap.add_argument("--style", default=os.path.join(HERE, "style.json"))
    ap.add_argument("--out")
    ap.add_argument("--frame", type=float, help="只輸出這個秒數的一格畫面 .png（先看樣子）")
    a = ap.parse_args()

    st = json.load(open(a.style, encoding="utf-8"))
    video = os.path.abspath(a.video)
    W, H = video_size(video)
    fs = round(H * st["size_ratio"])
    fs_en = round(H * st["en_size_ratio"])
    outline = max(1, round(H * st["outline_ratio"]))
    prim, en_c = ass_color(st["primary_color"]), ass_color(st["en_color"])
    out_c = ass_color(st["outline_color"])
    bold = -1 if st.get("bold") else 0
    mv, ml = round(H * st["margin_bottom_ratio"]), round(W * st["margin_side_ratio"])
    scale = st.get("size_scale", {})
    an = {"top": 8, "middle": 5, "bottom": 2}

    events = []
    for s, e, lines in read_srt(a.srt):
        if not lines:
            continue
        first = lines[0]
        tags = dict(re.findall(r"\{(pos|size):(\w+)\}", first))
        first = re.sub(r"\{(pos|size):\w+\}", "", first).strip()
        ov = ""
        if tags.get("pos") in an and tags["pos"] != "bottom":
            ov += f"\\an{an[tags['pos']]}"
        if tags.get("size") in scale:
            k = round(scale[tags["size"]] * 100)
            ov += f"\\fscx{k}\\fscy{k}"
        text = ("{" + ov + "}" if ov else "") + line_to_ass(first, prim)
        for extra in lines[1:]:
            if extra.strip():
                text += "\\N{\\fs" + str(fs_en) + "\\c" + en_c + "&}" + line_to_ass(extra.strip(), en_c)
        events.append(f"Dialogue: 0,{ass_t(s)},{ass_t(e)},Main,,0,0,0,,{text}")

    stem = os.path.splitext(video)[0]
    out = os.path.abspath(a.out or stem + "_字幕.mp4")
    ass_path = os.path.splitext(out)[0] + ".ass"
    with open(ass_path, "w", encoding="utf-8-sig") as f:
        f.write(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,{st['font']},{fs},{prim},{prim},{out_c},&H00000000,{bold},0,0,0,100,100,0,0,1,{outline},0,2,{ml},{ml},{mv},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(events) + "\n")
    print(f"字幕 {len(events)} 句 → {ass_path}")

    # ffmpeg 的 ass 濾鏡在 Windows 遇到 C:\ 會出錯，所以切到字幕檔的資料夾，用檔名就好
    vf = "ass=" + os.path.basename(ass_path)
    cwd = os.path.dirname(ass_path)
    if a.frame is not None:
        png = os.path.splitext(out)[0] + f"_{a.frame:g}s.png"
        cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(a.frame), "-copyts", "-i", video,
               "-vf", vf, "-frames:v", "1", png]
        subprocess.run(cmd, check=True, cwd=cwd)
        print(f"預覽：{png}")
        return
    cmd = ["ffmpeg", "-v", "error", "-stats", "-y", "-i", video, "-vf", vf,
           "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "copy", out]
    subprocess.run(cmd, check=True, cwd=cwd)
    print(f"完成：{out}")


if __name__ == "__main__":
    main()
