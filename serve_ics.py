"""临时 HTTP 服务器，让 iPhone 通过浏览器导入 .ics"""

import http.server
import socket
import os

PORT = 8888
ICS_FILE = "schedule.ics"


class ICSHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/" or self.path == "/schedule.ics":
            with open(ICS_FILE, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/calendar; charset=utf-8")
            self.send_header("Content-Disposition", f"attachment; filename={ICS_FILE}")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        print(f"  {self.address_string()} - {args[0]}")


def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    ip = get_local_ip()
    print(f"\n  iPhone Safari 打开这个地址：")
    print(f"  http://{ip}:{PORT}/schedule.ics\n")
    print(f"  确保手机和电脑在同一个 WiFi 下")
    print(f"  按 Ctrl+C 停止\n")
    server = http.server.HTTPServer(("0.0.0.0", PORT), ICSHandler)
    server.serve_forever()
