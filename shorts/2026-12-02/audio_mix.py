"""2026-12-02 Short 音效 + 背景音樂（全部程式合成，不花額度）。
用法：python audio_mix.py <base.mp4> <影片.video.mp4> <輸出.mp4>
音樂：無歌詞的輕電子節拍（踩雷 A3），講話時自動壓低；兩段片頭自帶音效，那裡不放音樂。
"""
import subprocess, sys, numpy as np, wave
BASE, VID, OUT = sys.argv[1:4]
SR, TOTAL, END = 48000, 56.2, 53.49
t = np.arange(int(SR * TOTAL)) / SR
rng = np.random.default_rng(7)
def env(a, d, c=6): x = t - a; return np.where((x >= 0) & (x < d), np.exp(-c * np.clip(x, 0, None) / d), 0)

# 背景音樂：C-Am-F-G，每小節 2 秒（120 BPM）
mus = np.zeros_like(t)
chords = [[261.6, 329.6, 392.0], [220.0, 261.6, 329.6], [174.6, 220.0, 261.6], [196.0, 246.9, 293.7]]
for bar in range(int(TOTAL / 2) + 1):
    a = bar * 2.0; ch = chords[bar % 4]
    for f in ch: mus += 0.05 * np.sin(2 * np.pi * f * t) * env(a, 2.0, 2.5)
    mus += 0.10 * np.sin(2 * np.pi * ch[0] / 2 * t) * env(a, 1.0, 3)       # 低音
    for beat in range(4):
        b = a + beat * 0.5
        mus += 0.22 * np.sin(2 * np.pi * (55 + 60 * np.exp(-30 * np.clip(t - b, 0, None))) * t) * env(b, 0.18, 5)  # 大鼓
        mus += 0.03 * rng.standard_normal(len(t)) * env(b + 0.25, 0.05, 8)  # 腳踏鈸
mute = np.ones_like(t)
for a, b in [(3.55, 8.55), (36.81, 41.81)]:
    mute *= 1 - np.clip(np.minimum((t - a + .2) / .2, (b - t + .2) / .2), 0, 1)
mus *= mute

# 音效
sfx = np.zeros_like(t)
def whoosh(a):
    x = np.clip((t - a) / 0.35, 0, 1); n = rng.standard_normal(len(t))
    return 0.25 * n * np.sin(np.pi * x) * ((t >= a) & (t < a + .35))
for a in (13.93, 17.83, 24.20, 48.85): sfx += whoosh(a)               # 步驟卡、問題卡飛入
for a in (15.4, 18.6, 33.5, 34.7): sfx += 0.25 * np.sin(2 * np.pi * 1320 * t) * env(a, .12)  # 對話送出「叮」
sfx += 0.7 * np.sin(2 * np.pi * (50 + 40 * np.exp(-10 * np.clip(t - 47.0, 0, None))) * t) * env(47.0, .5, 4)  # 印章「咚」
sfx += 0.3 * rng.standard_normal(len(t)) * env(47.0, .12, 8)
sfx += 0.25 * np.sin(2 * np.pi * 880 * t) * env(50.9, .2) + 0.2 * np.sin(2 * np.pi * 1320 * t) * env(51.0, .25)
for k, f in enumerate([523.3, 659.3, 784.0, 1046.5]): sfx += 0.18 * np.sin(2 * np.pi * f * t) * env(END + .1 + k * .12, .6, 3)  # 片尾
sfx += 0.15 * np.sin(2 * np.pi * 1600 * t) * env(42.0, .3) + 0.12 * np.sin(2 * np.pi * 2100 * t) * env(42.15, .35)  # 反應鏡頭亮晶晶

def wav(path, x):
    x = np.clip(x, -1, 1); pcm = (x * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
wav(OUT + '.music.wav', mus); wav(OUT + '.sfx.wav', sfx)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', VID, '-i', BASE, '-i', OUT + '.music.wav', '-i', OUT + '.sfx.wav', '-filter_complex',
    '[1:a]apad,atrim=0:%s,aresample=48000[v];[v]asplit[v1][v2];[2:a]volume=0.55[m];[m][v1]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=300[md];'
    '[v2][md][3:a]amix=inputs=3:normalize=0,alimiter=limit=0.95,loudnorm=I=-14:TP=-1.5[a]' % TOTAL,
    '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', OUT], check=True)
print('ok', OUT)
