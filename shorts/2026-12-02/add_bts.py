"""加老公花絮：鏡 3 後插 2 秒「這位就是老公」+ 片尾「幕後花絮」。
用法：python add_bts.py <合成版.mp4> <花絮原檔.mp4> <輸出.mp4>
花絮原檔是上下分割畫面：上半是筆電螢幕（審片小幫手），下半是老公的臉。
"""
import subprocess, sys, os
SRC, BTS, OUT = sys.argv[1:4]
TMP = os.path.join(os.path.dirname(os.path.abspath(OUT)), 'bts_tmp'); os.makedirs(TMP, exist_ok=True)
FONT = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
for f in ['C:/Windows/Fonts/msjhbd.ttc', 'C:/Windows/Fonts/msjh.ttc']:
    if os.path.exists(f): FONT = f
CUT = 13.93  # 鏡 3 結束
V = 'fps=30,format=yuv420p,setsar=1'
A = 'aresample=48000,aformat=channel_layouts=stereo'
def run(a): subprocess.run(['ffmpeg', '-y', '-v', 'error'] + a, check=True)
def dt(text, y, size, color, box='0x0E1116@0.85'):
    return f"drawtext=fontfile='{FONT}':text='{text}':x=(w-text_w)/2:y={y}:fontsize={size}:fontcolor={color}:box=1:boxcolor={box}:boxborderw=24"
enc = ['-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000']

# 1. 正片前段、後段
run(['-i', SRC, '-t', str(CUT), '-af', A, '-vf', V] + enc + [f'{TMP}/a.mp4'])
run(['-ss', str(CUT), '-i', SRC, '-af', A, '-vf', V] + enc + [f'{TMP}/c.mp4'])
# 2. 插入：下半部老公的臉放大，2 秒，配一聲「叮咚」
run(['-ss', '4.6', '-t', '2.0', '-i', BTS, '-f', 'lavfi', '-t', '2.0', '-i',
     "sine=f=880:d=0.15,apad=pad_dur=0.1,volume=0.4",
     '-filter_complex', f"[0:v]crop=1080:960:0:960,pad=1080:1920:0:620:color=0x0E1116,{dt('這位就是老公', 260, 72, '0xFF7A1A')},{dt('（剪這支片的人）', 400, 46, 'white')},{V}[v];"
     f"[0:a]volume=0.5,{A}[x];[1:a]{A}[y];[x][y]amix=inputs=2:normalize=0,atrim=0:2.0[a]",
     '-map', '[v]', '-map', '[a]'] + enc + [f'{TMP}/b.mp4'])
# 3. 片尾花絮：字卡 0.8 秒 + 完整花絮
run(['-f', 'lavfi', '-t', '0.8', '-i', 'color=c=0x0E1116:s=1080x1920:r=30', '-f', 'lavfi', '-t', '0.8', '-i', 'anullsrc=r=48000:cl=stereo',
     '-vf', f"{dt('幕後花絮', 820, 110, '0xFF7A1A', '0x16202A@1')},{V}", '-map', '0:v', '-map', '1:a'] + enc + [f'{TMP}/d.mp4'])
run(['-i', BTS, '-vf', f"scale=1080:1920,{dt('幕後花絮：老公在用審片小幫手', 60, 44, '0xFF7A1A')},{V}", '-af', A] + enc + [f'{TMP}/e.mp4'])

lst = f'{TMP}/list.txt'
open(lst, 'w').write(''.join(f"file '{TMP}/{x}.mp4'\n" for x in 'abcde'))
run(['-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', OUT])
print('ok', OUT)
