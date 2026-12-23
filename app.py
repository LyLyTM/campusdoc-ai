"""CampusDoc AI web UI — Python standard library only, fully offline.

Run:  python3 app.py            (http://127.0.0.1:8765)
      PORT=9000 python3 app.py

Documents are analysed in memory and never stored or sent anywhere.
"""
from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from campusdoc import deadlines
from campusdoc.export import to_html, to_markdown
from campusdoc.rules import ReportConfig, analyze

MAX_BODY = 512 * 1024  # 512 KB of text is far beyond a student report

PAGE = """<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CampusDoc AI — kiểm tra thể thức văn bản sinh viên</title>
<style>
:root{color-scheme:light dark;--err:#c0392b;--warn:#b7791f;--info:#2563eb;--ok:#15803d}
*{box-sizing:border-box}body{font-family:system-ui,sans-serif;margin:0 auto;max-width:960px;padding:20px;line-height:1.5}
h1{font-size:1.5rem;margin:.2em 0}.sub{opacity:.75;margin-top:0}
textarea{width:100%;min-height:300px;padding:12px;border-radius:10px;border:1px solid #8886;font:inherit}
.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:12px 0}
button,select{font:inherit;padding:9px 16px;border-radius:999px;border:1px solid #8886;cursor:pointer;background:transparent;color:inherit}
button.primary{background:#15803d;color:#fff;border-color:#15803d;font-weight:600}
.score{font-size:2.4rem;font-weight:800}
.finding{border-left:4px solid var(--info);padding:8px 12px;margin:8px 0;border-radius:0 8px 8px 0;background:#8881}
.finding.error{border-color:var(--err)}.finding.warn{border-color:var(--warn)}
.code{font-weight:700}.excerpt{opacity:.75;font-style:italic}
footer{margin-top:32px;opacity:.7;font-size:.9em}
</style>
</head>
<body>
<h1>🪷 CampusDoc AI</h1>
<p class="sub">Kiểm tra thể thức báo cáo &amp; đơn sinh viên — chạy hoàn toàn trên máy của bạn,
văn bản không rời khỏi thiết bị. Điểm sẵn sàng chỉ đo thể thức, không chấm nội dung học thuật.</p>
<div class="row">
<label>Loại văn bản
<select id="template">
<option value="auto">Tự nhận diện</option>
<option value="report">Báo cáo / tiểu luận</option>
<option value="petition">Đơn / kiến nghị</option>
</select></label>
<button type="button" id="sample">Nạp văn bản mẫu</button>
<label>hoặc mở file .txt/.md <input type="file" id="file" accept=".txt,.md,text/plain"></label>
</div>
<textarea id="text" placeholder="Dán nội dung văn bản vào đây…"></textarea>
<div class="row"><button class="primary" id="check" type="button">Kiểm tra thể thức</button>
<button type="button" id="export-md">Tải bản sạch .md</button>
<button type="button" id="export-html">Tải bản in .html</button>
<span id="meta"></span></div>
<div id="result" aria-live="polite"></div>
<h2 style="margin-top:36px">⏰ Hạn nộp của tôi</h2>
<p class="sub">Lưu ngay trên máy này (JSON local), không tài khoản, không gửi đi đâu.
🟡 sắp tới là dưới 48 giờ, 🔴 là đã quá hạn.</p>
<div class="row">
<input id="dl-title" placeholder="Tên môn / việc" style="flex:2;min-width:180px;padding:9px 14px;border-radius:999px;border:1px solid #8886;font:inherit;background:transparent;color:inherit">
<input id="dl-due" type="datetime-local" style="padding:9px 14px;border-radius:999px;border:1px solid #8886;font:inherit;background:transparent;color:inherit">
<input id="dl-note" placeholder="Ghi chú (không bắt buộc)" style="flex:1;min-width:140px;padding:9px 14px;border-radius:999px;border:1px solid #8886;font:inherit;background:transparent;color:inherit">
<button type="button" id="dl-add" class="primary">Thêm hạn</button>
</div>
<div id="dl-list" aria-live="polite"></div>
<footer>CampusDoc AI — Cosmo Hacks 2026, College/University division (Vietnam).
Lõi kiểm tra theo luật, giải thích được từng phát hiện; không phát hiện đạo văn,
không chấm điểm nội dung.</footer>
<script>
const $=id=>document.getElementById(id);
const SAMPLE_REPORT=`Ứng dụng cảm biến trong canh tác lúa thông minh

1. Mở đầu

Báo cáo này trình bày việc ứng dụng cảm biến độ ẩm đất trong canh tác lúa tại Đồng bằng sông Cửu Long, dựa trên tài liệu [1] và khảo sát thực địa [2] của nhóm sinh viên trong học kỳ vừa qua tại địa phương.

2. Nội dung chính

Hệ thống gồm cảm biến độ ẩm, bộ thu thập dữ liệu và bảng điều khiển cho nông hộ theo dõi mực nước ruộng theo thời gian thực, giúp giảm lượng nước tưới và chi phí vận hành trong mùa khô.

3. Kết luận

Kết quả bước đầu cho thấy cảm biến giúp nông hộ chủ động lịch tưới, giảm rủi ro khô hạn cục bộ và có thể mở rộng sang các mô hình lúa chất lượng cao trong khu vực.

Tài liệu tham khảo

[1] Nguyễn Văn A (2024). Cảm biến nông nghiệp. NXB Nông nghiệp.
[2] Trần Thị B (2025). Canh tác lúa thông minh. Tạp chí Khoa học.`;
const SAMPLE_PETITION=`CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM
Độc lập – Tự do – Hạnh phúc

ĐƠN XIN NGHỈ HỌC

Kính gửi: Ban chủ nhiệm Khoa Công nghệ và Kỹ thuật

Họ và tên: Nguyễn Văn A. Lớp: CNTT24B.

Nay em viết đơn này kính đề nghị được nghỉ học ba ngày vì lý do sức khỏe.

Em xin cam kết sẽ học bù đầy đủ các buổi đã nghỉ.

Đồng Tháp, ngày 22 tháng 12 năm 2026
Người làm đơn
(Ký tên)
Nguyễn Văn A`;
$("sample").onclick=()=>{$("text").value=$("template").value==="petition"?SAMPLE_PETITION:SAMPLE_REPORT;};
$("file").onchange=async e=>{const f=e.target.files[0];if(f)$("text").value=await f.text();};
function el(tag,cls,text){const n=document.createElement(tag);if(cls)n.className=cls;n.textContent=text;return n;}
$("check").onclick=async()=>{
  const box=$("result");box.replaceChildren(el("p","","Đang kiểm tra…"));
  try{
    const r=await fetch("/api/check",{method:"POST",headers:{"Content-Type":"application/json"},
      body:JSON.stringify({text:$("text").value,template:$("template").value})});
    const d=await r.json();
    if(!r.ok)throw new Error(d.error||r.status);
    box.replaceChildren();
    const head=el("p","");const s=el("span","score",d.score+"/100");
    s.style.color=d.score>=85?"var(--ok)":d.score>=60?"var(--warn)":"var(--err)";
    head.append(s,document.createTextNode("  điểm sẵn sàng thể thức · "+d.total_words+" từ"));
    box.append(head);
    if(!d.findings.length)box.append(el("p","","✅ Không phát hiện lỗi thể thức nào."));
    for(const f of d.findings){
      const div=el("div","finding "+f.level);
      div.append(el("span","code",f.code+" · dòng "+f.line+" · "));
      div.append(document.createTextNode(f.suggestion));
      if(f.excerpt)div.append(el("div","excerpt","“"+f.excerpt+"”"));
      box.append(div);
    }
  }catch(err){box.replaceChildren(el("p","","Lỗi: "+err.message));}
};
async function download(fmt){
  const r=await fetch("/api/export",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({text:$("text").value,template:$("template").value,format:fmt})});
  if(!r.ok){$("meta").textContent="Lỗi xuất file: "+r.status;return;}
  const a=document.createElement("a");
  a.href=URL.createObjectURL(await r.blob());
  a.download="campusdoc-ban-sach."+fmt;a.click();URL.revokeObjectURL(a.href);
}
$("export-md").onclick=()=>download("md");
$("export-html").onclick=()=>download("html");
const DL_ICON={"overdue":"🔴 quá hạn","due-soon":"🟡 sắp tới","upcoming":"🟢 còn hạn","done":"✅ đã xong"};
async function dlCall(body){
  const r=await fetch("/api/deadlines",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify(body)});
  const d=await r.json();
  if(!r.ok)throw new Error(d.error||r.status);
  return d;
}
async function dlRender(){
  const box=$("dl-list");
  try{
    const d=await dlCall({action:"list"});
    box.replaceChildren();
    if(!d.deadlines.length){box.append(el("p","","Chưa có hạn nộp nào."));return;}
    for(const e of d.deadlines){
      const row=el("div","finding "+(e.status==="overdue"?"error":e.status==="due-soon"?"warn":""));
      const when=new Date(e.due).toLocaleString("vi-VN");
      row.append(el("span","code",DL_ICON[e.status]+" · "+when+" · "));
      row.append(document.createTextNode(e.title+(e.note?" ("+e.note+")":"")+"  "));
      if(e.status!=="done"){
        const b=el("button","","Xong");b.type="button";
        b.onclick=async()=>{await dlCall({action:"done",id:e.id});dlRender();};
        row.append(b);
      }
      const x=el("button","","Xóa");x.type="button";
      x.onclick=async()=>{await dlCall({action:"remove",id:e.id});dlRender();};
      row.append(x);
      box.append(row);
    }
  }catch(err){box.replaceChildren(el("p","","Lỗi hạn nộp: "+err.message));}
}
$("dl-add").onclick=async()=>{
  try{
    await dlCall({action:"add",title:$("dl-title").value,due:$("dl-due").value,note:$("dl-note").value});
    $("dl-title").value="";$("dl-note").value="";dlRender();
  }catch(err){$("dl-list").replaceChildren(el("p","","Lỗi: "+err.message));}
};
dlRender();
</script>
</body>
</html>
"""


def handle_check(payload: bytes) -> tuple[int, dict]:
    """Pure request handler so tests do not need a live socket."""
    try:
        data = json.loads(payload.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return 400, {"error": "JSON không hợp lệ."}
    if not isinstance(data, dict) or not isinstance(data.get("text"), str):
        return 400, {"error": "Thiếu trường text (chuỗi)."}
    template = data.get("template", "auto")
    if template not in ("auto", "report", "petition"):
        return 400, {"error": "template phải là 'auto', 'report' hoặc 'petition'."}
    cfg = ReportConfig()
    for key in ("min_words", "max_words"):
        value = data.get(key)
        if isinstance(value, int) and 0 < value <= 100_000:
            setattr(cfg, key, value)
    return 200, analyze(data["text"], template=template, cfg=cfg)


def handle_export(payload: bytes) -> tuple[int, bytes, str]:
    """Pure export handler: (status, body, content_type)."""
    try:
        data = json.loads(payload.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return 400, b'{"error": "JSON khong hop le."}', "application/json"
    if not isinstance(data, dict) or not isinstance(data.get("text"), str):
        return 400, b'{"error": "Thieu truong text."}', "application/json"
    template = data.get("template", "auto")
    fmt = data.get("format", "md")
    if template not in ("auto", "report", "petition") or fmt not in ("md", "html"):
        return 400, b'{"error": "template/format khong hop le."}', \
            "application/json"
    if fmt == "html":
        return 200, to_html(data["text"], template=template).encode("utf-8"), \
            "text/html; charset=utf-8"
    return 200, to_markdown(data["text"], template=template).encode("utf-8"), \
        "text/markdown; charset=utf-8"


def handle_deadlines(payload: bytes) -> tuple[int, dict]:
    """Pure deadline handler: list/add/done/remove on the local JSON."""
    try:
        data = json.loads(payload.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return 400, {"error": "JSON không hợp lệ."}
    if not isinstance(data, dict):
        return 400, {"error": "Dữ liệu không hợp lệ."}
    action = data.get("action", "list")
    try:
        if action == "list":
            return 200, {"deadlines": deadlines.list_deadlines()}
        if action == "add":
            if not isinstance(data.get("title"), str) \
                    or not isinstance(data.get("due"), str):
                return 400, {"error": "Thiếu tên môn/việc hoặc thời điểm hạn."}
            note = data.get("note") if isinstance(data.get("note"), str) else ""
            return 200, {"deadline": deadlines.add_deadline(
                data["title"], data["due"], note=note)}
        if action in ("done", "remove"):
            if not isinstance(data.get("id"), str):
                return 400, {"error": "Thiếu mã hạn nộp."}
            if action == "done":
                return 200, {"deadline": deadlines.set_done(data["id"])}
            return 200, deadlines.remove_deadline(data["id"])
    except ValueError as exc:
        return 400, {"error": str(exc)}
    return 400, {"error": "action phải là list/add/done/remove."}


class Handler(BaseHTTPRequestHandler):
    server_version = "CampusDoc/0.2"

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'unsafe-inline'; "
            "script-src 'unsafe-inline'; img-src 'none'; base-uri 'none'",
        )
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 (http.server API)
        if self.path in ("/", "/index.html"):
            self._send(200, PAGE.encode("utf-8"), "text/html; charset=utf-8")
        elif self.path == "/healthz":
            self._send(200, b'{"ok": true}', "application/json")
        else:
            self._send(404, b'{"error": "not found"}', "application/json")

    def do_POST(self) -> None:  # noqa: N802
        if self.path not in ("/api/check", "/api/export", "/api/deadlines"):
            self._send(404, b'{"error": "not found"}', "application/json")
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = -1
        if length < 0 or length > MAX_BODY:
            self._send(413, json.dumps(
                {"error": "Văn bản quá dài (tối đa 512 KB)."},
                ensure_ascii=False).encode("utf-8"), "application/json")
            return
        payload = self.rfile.read(length)
        if self.path == "/api/export":
            status, body, content_type = handle_export(payload)
            self._send(status, body, content_type)
            return
        if self.path == "/api/deadlines":
            status, result = handle_deadlines(payload)
            self._send(status, json.dumps(result, ensure_ascii=False).encode("utf-8"),
                       "application/json; charset=utf-8")
            return
        status, result = handle_check(payload)
        self._send(status, json.dumps(result, ensure_ascii=False).encode("utf-8"),
                   "application/json; charset=utf-8")

    def log_message(self, *args) -> None:  # keep the console quiet
        pass


def main() -> None:
    port = int(os.environ.get("PORT", "8765"))
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"CampusDoc AI: http://127.0.0.1:{port}  (Ctrl+C để dừng)")
    server.serve_forever()


if __name__ == "__main__":
    main()
