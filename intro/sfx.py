"""用程式合成片頭 A 版音效（免費，不用任何付費服務）。輸出 intro_sfx.wav，長 5 秒。"""
import numpy as np, wave
SR, DUR = 48000, 5.0
t = np.arange(int(SR * DUR)) / SR
out = np.zeros_like(t)
rng = np.random.default_rng(3)

def env(start, length, attack=0.005, curve=6.0):
    """從 start 開始的衰減包絡"""
    x = (t - start)
    e = np.where((x >= 0) & (x < length), 1.0, 0.0)
    a = np.clip(x / attack, 0, 1)
    d = np.exp(-curve * np.clip(x, 0, None) / length)
    return e * a * d

# 1. 低沉氛圍音（整段），淡入淡出
drone = 0.10 * (np.sin(2 * np.pi * 55 * t) + 0.6 * np.sin(2 * np.pi * 82.5 * t))
drone *= np.clip(t / 1.0, 0, 1) * np.clip((DUR - t) / 0.8, 0, 1) * (1 - 0.5 * (t > 3.0))
out += drone

# 2. 上升音 1.0–2.95 秒
x = np.clip((t - 1.0) / 1.95, 0, 1)
freq = 180 + 1100 * x ** 2
phase = 2 * np.pi * np.cumsum(freq) / SR
riser = 0.12 * np.sin(phase) * x ** 2 * (t < 2.95)
riser += 0.05 * rng.standard_normal(len(t)) * x ** 3 * (t < 2.95)
out += riser

# 3. 紙箱彈出「咚」 2.1 秒
out += 0.35 * np.sin(2 * np.pi * 170 * t) * env(2.1, 0.18)

# 4. 爆開：重低音 + 噪音衝擊 2.95 秒
out += 0.6 * np.sin(2 * np.pi * (48 + 30 * np.exp(-8 * np.clip(t - 2.95, 0, None))) * t) * env(2.95, 1.3, curve=4)
out += 0.35 * rng.standard_normal(len(t)) * env(2.95, 0.35, curve=8)

# 5. 逐字彈出（3 下：Jess／學／AI）3.4 + 0.07i 秒
for i in range(3):
    out += 0.18 * np.sin(2 * np.pi * (700 + 60 * i) * t) * env(3.4 + i * 0.07, 0.08)

# 5b. 「新手」貼紙貼上「啪」約 3.58 秒
out += 0.22 * rng.standard_normal(len(t)) * env(3.58, 0.05, curve=10)
out += 0.15 * np.sin(2 * np.pi * 1100 * t) * env(3.58, 0.06)

# 6. 反光閃爍聲 4.15–4.65 秒
sh = np.clip((t - 4.15) / 0.5, 0, 1) * (t < 4.65) * np.sin(np.pi * np.clip((t - 4.15) / 0.5, 0, 1))
out += 0.06 * sh * (np.sin(2 * np.pi * 2400 * t) + np.sin(2 * np.pi * 3200 * t)) * (0.6 + 0.4 * np.sin(2 * np.pi * 18 * t))

out = out / np.max(np.abs(out)) * 0.85
pcm = (out * 32767).astype(np.int16)
stereo = np.stack([pcm, pcm], axis=1).tobytes()
with wave.open('intro_sfx.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(stereo)
print('ok')
