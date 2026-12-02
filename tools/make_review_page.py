"""把影片（和字幕）直接包進審片小幫手，做成一個打開就能看的 HTML。
用法：python tools/make_review_page.py <影片.mp4> [字幕.srt] [-o 輸出.html]
影片會縮成 540x960 再包進去（檔案小、手機也能開）。用在：每次初剪 / 字幕版剪完，直接發給用戶審片。
"""
import base64, os, subprocess, sys, tempfile, argparse

ap = argparse.ArgumentParser()
ap.add_argument('video'); ap.add_argument('srt', nargs='?'); ap.add_argument('-o')
a = ap.parse_args()
here = os.path.dirname(os.path.abspath(__file__))
name = os.path.basename(a.video)
out = a.o or os.path.splitext(a.video)[0] + '_審片.html'

small = os.path.join(tempfile.mkdtemp(), 'v.mp4')
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', a.video, '-vf', 'scale=540:-2', '-c:v', 'libx264', '-crf', '27',
                '-preset', 'veryfast', '-c:a', 'aac', '-b:a', '96k', '-movflags', '+faststart', small], check=True)
b64 = base64.b64encode(open(small, 'rb').read()).decode()
srt = open(a.srt, encoding='utf-8').read() if a.srt else ''

html = open(os.path.join(here, '審片小幫手.html'), encoding='utf-8').read()
inject = f"""<script>
/* make_review_page.py：內嵌影片，打開就載入 */
(function () {{
  const bin = atob('{b64}'), u8 = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
  const blob = new Blob([u8], {{ type: 'video/mp4' }});
  const go = () => {{ loadVideo(URL.createObjectURL(blob), {name!r}, blob);
    const s = {srt!r}; if (s) loadSubs(s, {os.path.basename(a.srt or '')!r}); }};
  if (document.readyState === 'complete') setTimeout(go, 50); else addEventListener('load', () => setTimeout(go, 50));
}})();
</script>
</body>"""
html = html.replace('</body>', inject, 1) if html.count('</body>') == 1 else html[:html.rindex('</body>')] + inject + html[html.rindex('</body>') + 7:]
open(out, 'w', encoding='utf-8').write(html)
print(out, f'{os.path.getsize(out) / 1e6:.1f} MB')
