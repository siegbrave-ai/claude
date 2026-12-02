"""審片小幫手：本機開啟器（選用）

用途：讓 Claude Code 剪完片後，直接給你一個連結打開審片小幫手，
影片和字幕自動載入，波形和截圖都能用。
（直接雙擊 審片小幫手.html 再把影片拖進去，也一樣能用，不需要這支。）

用法（Windows 命令列 / Claude Code）：
    python tools/review_server.py "D:\\剪片小幫手\\專案A\\初剪v1.mp4" --srt "D:\\剪片小幫手\\專案A\\初剪v1.srt"

- 只開在 127.0.0.1（只有這台電腦連得到），不連外網、不上傳任何東西。
- 關掉：在視窗按 Ctrl + C。
"""
import argparse
import http.server
import mimetypes
import os
import re
import sys
import urllib.parse
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(HERE, "審片小幫手.html")


class Handler(http.server.BaseHTTPRequestHandler):
    media_root = "."

    def do_GET(self):
        self._serve(send_body=True)

    def do_HEAD(self):
        self._serve(send_body=False)

    def _serve(self, send_body):
        path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        if path in ("/", "/index.html"):
            fp = HTML
        elif path.startswith("/media/"):
            root = os.path.realpath(self.media_root)
            fp = os.path.realpath(os.path.join(root, path[len("/media/"):]))
            if not fp.startswith(root + os.sep):
                return self.send_error(403)
        else:
            return self.send_error(404)
        if not os.path.isfile(fp):
            return self.send_error(404)

        size = os.path.getsize(fp)
        low = fp.lower()
        if low.endswith(".html"):
            ctype = "text/html; charset=utf-8"
        elif low.endswith((".srt", ".vtt")):
            ctype = "text/plain; charset=utf-8"
        else:
            ctype = mimetypes.guess_type(fp)[0] or "application/octet-stream"

        # 支援 Range，影片才能拖進度條
        start, end, status = 0, size - 1, 200
        m = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
        if m and (m.group(1) or m.group(2)):
            if m.group(1):
                start = int(m.group(1))
                end = int(m.group(2)) if m.group(2) else size - 1
            else:
                start = max(0, size - int(m.group(2)))
            end = min(end, size - 1)
            if start > end:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
            status = 206

        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Cache-Control", "no-store")
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        if not send_body:
            return
        with open(fp, "rb") as f:
            f.seek(start)
            left = end - start + 1
            while left > 0:
                chunk = f.read(min(1 << 20, left))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    return
                left -= len(chunk)

    def log_message(self, *args):
        pass


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="打開審片小幫手並自動載入影片")
    ap.add_argument("video", help="要審的影片路徑")
    ap.add_argument("--srt", help="字幕檔路徑（.srt / .vtt，選用）")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true", help="不要自動開瀏覽器")
    a = ap.parse_args()

    video = os.path.abspath(a.video)
    if not os.path.isfile(video):
        sys.exit(f"找不到影片：{video}")
    files = [video]
    if a.srt:
        srt = os.path.abspath(a.srt)
        if not os.path.isfile(srt):
            sys.exit(f"找不到字幕檔：{srt}")
        files.append(srt)
    root = os.path.commonpath([os.path.dirname(f) for f in files])
    Handler.media_root = root

    def media_url(f):
        rel = os.path.relpath(f, root).replace(os.sep, "/")
        return "media/" + urllib.parse.quote(rel)

    server = None
    for port in range(a.port, a.port + 20):
        try:
            server = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
            break
        except OSError:
            continue
    if server is None:
        sys.exit("找不到可用的連接埠")

    q = "video=" + urllib.parse.quote(media_url(video), safe="")
    if a.srt:
        q += "&srt=" + urllib.parse.quote(media_url(files[1]), safe="")
    url = f"http://127.0.0.1:{server.server_port}/?{q}"
    print("審片小幫手已開啟：", url, flush=True)
    print("審完按「匯出審片意見」或「複製文字」貼給 Claude Code。關掉這個視窗按 Ctrl + C。", flush=True)
    if not a.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
