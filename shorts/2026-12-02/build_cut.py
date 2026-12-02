"""2026-12-02 Short 初剪（階段 3）：只剪畫面 + 原聲，不上字幕、不上音樂、不換背景。
用法：python build_cut.py <原檔資料夾> <輸出.mp4>
原檔資料夾放 Google Drive「Jess」資料夾的 VID*.mp4。對話卡先用 chat.html 渲染成 assets/chat_{a,b,c}.mp4。
"""
import subprocess, sys, os
RAW, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TMP = os.path.join(os.path.dirname(os.path.abspath(OUT)), 'cut_tmp'); os.makedirs(TMP, exist_ok=True)

# 裁到腰（720x1280 原檔 → 494x880 → 1080x1920）
CROP = 'crop=494:880:113:20,scale=1080:1920:flags=lanczos,setsar=1,fps=30'
FULL = 'scale=1080:1920:flags=lanczos,setsar=1,fps=30'
CARD = 'pad=1080:1920:0:480:color=0x0E1116,setsar=1,fps=30'

# (鏡, 來源, 開始, 結束, 畫面處理, 音訊來源或 None=原聲)
SEG = [
    (1, f'{RAW}/VID143300.mp4', 1.28, 4.83, CROP, None),
    (2, f'{ROOT}/intro/intro_A_vertical.mp4', 0, 5.0, FULL, None),
    (3, f'{RAW}/VID143400.mp4', 0.38, 5.76, CROP, None),
    (4, f'{HERE}/assets/chat_a.mp4', 0, 3.9, CARD, f'{HERE}/audio/鏡4_老公.wav'),
    (5, f'{HERE}/assets/chat_b.mp4', 0, 1.8, CARD, 'silence'),
    (5, f'{RAW}/VID143602.mp4', 1.08, 5.65, CROP, None),
    (6, f'{HERE}/assets/code_sfx.mp4', 0, 3.26, FULL, ('raw', 'VID143629.mp4', 0.34)),  # 她低頭半閉眼 → 畫面換成音效程式碼，保留她的聲音
    (7, f'{RAW}/VID143812.mp4', 0.40, 5.55, CROP, None),
    (7, f'{HERE}/assets/chat_c.mp4', 0, 4.2, CARD, 'silence'),
    (7, f'{ROOT}/intro/intro_jess_vertical.mp4', 0, 5.0, FULL, None),
    (7, f'{RAW}/VID150552.mp4', 7.40, 10.80, CROP.replace(':113:20', ':170:330'), 'silence'),  # 她坐得偏右偏低；聲音消掉，只留反應
    (8, f'{RAW}/VID143847.mp4', 0.70, 4.18, CROP, None),
    (9, f'{RAW}/VID143928.mp4', 1.05, 5.85, CROP, None),
]

def run(a): subprocess.run(['ffmpeg', '-y', '-v', 'error'] + a, check=True)

parts = []
for i, (shot, src, s, e, vf, aud) in enumerate(SEG):
    p = f'{TMP}/p{i:02d}.mp4'; d = round(e - s, 3)
    inp = ['-ss', str(s), '-t', str(d), '-i', src]
    if aud == 'silence':
        inp += ['-f', 'lavfi', '-t', str(d), '-i', 'anullsrc=r=48000:cl=stereo']; amap = '1:a'
    elif isinstance(aud, tuple):
        inp += ['-ss', str(aud[2]), '-i', f'{RAW}/{aud[1]}']; amap = '1:a'
    elif aud:
        inp += ['-i', aud]; amap = '1:a'
    else:
        amap = '0:a'
    run(inp + ['-filter_complex', f'[0:v]{vf}[v];[{amap}]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{d}[a]',
               '-map', '[v]', '-map', '[a]', '-t', str(d), '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast',
               '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', p])
    parts.append(p)

lst = f'{TMP}/list.txt'
open(lst, 'w').write(''.join(f"file '{p}'\n" for p in parts))
run(['-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', OUT])
print('ok', OUT)
