"""2026-12-02 Short 合成（階段 4）：換背景（rembg）+ 推近 + 動畫疊加層 + 片尾卡 + 音效音樂。
用法：python compose.py <base.mp4> <fg 幀資料夾> <bg 幀資料夾> <輸出.mp4>
base = build_cut.py 的初剪；fg = overlay.html 透明幀；bg = overlay.html?layer=bg 幀（只有 Jess 鏡頭的時間有）。
"""
import subprocess, sys, os, numpy as np
from PIL import Image
from rembg import remove, new_session

BASE, FG, BGD, OUT = sys.argv[1:5]
COV = sys.argv[5] if len(sys.argv) > 5 else ''  # overlay.html?layer=cover 的幀：有就整格替換（眼神飄的地方）
Wd, Hd, FPS, TOTAL, END = 1080, 1920, 30, 56.2, 53.49
# Jess 鏡頭：(開始, 結束, 推近方式)
JESS = [(0, 3.55, 'in'), (8.55, 13.93, 'in'), (19.63, 24.20, 'in'), (27.46, 32.61, 'punch'),
        (41.81, 45.21, 'punch'), (45.21, 48.69, 'in'), (48.69, 53.49, 'in')]
SHAKE = [(47.0, 47.35, 18), (36.81, 37.1, 14)]  # 印章、片頭轉場
sess = new_session('u2net_human_seg')

dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', BASE, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{Wd}x{Hd}', '-r', str(FPS),
                        '-i', '-', '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-pix_fmt', 'yuv420p', OUT + '.video.mp4'],
                       stdin=subprocess.PIPE)
prev, last = None, None
n = int(round(TOTAL * FPS))
for i in range(n):
    t = i / FPS
    raw = dec.stdout.read(Wd * Hd * 3) if t < END else b''
    if raw and len(raw) == Wd * Hd * 3:
        fr = np.frombuffer(raw, np.uint8).reshape(Hd, Wd, 3); last = fr
    else:
        fr = last
    seg = next((s for s in JESS if s[0] <= t < s[1]), None)
    cvp = os.path.join(COV, f'f{i:04d}.jpg') if COV else ''
    if cvp and os.path.exists(cvp): fr = np.asarray(Image.open(cvp).convert('RGB')); seg = None
    if seg:
        small = Image.fromarray(fr).resize((540, 960))
        m = np.asarray(remove(small, session=sess, only_mask=True), np.float32) / 255
        m = m if prev is None else 0.6 * m + 0.4 * prev  # 減少邊緣閃爍
        prev = m
        mask = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((Wd, Hd), Image.BILINEAR), np.float32)[..., None] / 255
        bgp = os.path.join(BGD, f'f{i:04d}.jpg')
        plate = np.asarray(Image.open(bgp).convert('RGB'), np.float32) if os.path.exists(bgp) else np.full((Hd, Wd, 3), 14, np.float32)
        fr = (fr * mask + plate * (1 - mask)).astype(np.uint8)
        a, b, mode = seg; k = (t - a) / (b - a)
        z = 1 + 0.06 * k if mode == 'in' else 1.10 - 0.06 * min(1, k * 3)
        img = Image.fromarray(fr)
        cw, ch = int(Wd / z), int(Hd / z)
        img = img.crop(((Wd - cw) // 2, int((Hd - ch) * 0.35), (Wd - cw) // 2 + cw, int((Hd - ch) * 0.35) + ch)).resize((Wd, Hd), Image.BICUBIC)
    else:
        prev = None
        img = Image.fromarray(fr)
    for a, b, amp in SHAKE:  # 畫面震動
        if a <= t < b:
            d = int(amp * (1 - (t - a) / (b - a)) * (1 if i % 2 else -1))
            img = img.transform(img.size, Image.AFFINE, (1, 0, d, 0, 1, -d // 2))
    fg = os.path.join(FG, f'f{i:04d}.png')
    if os.path.exists(fg):
        img = img.convert('RGBA'); img.alpha_composite(Image.open(fg).convert('RGBA')); img = img.convert('RGB')
    enc.stdin.write(np.asarray(img, np.uint8).tobytes())
    if i % 150 == 0: print(f'{t:.1f}s', flush=True)
enc.stdin.close(); enc.wait(); dec.kill()
print('video ok')
