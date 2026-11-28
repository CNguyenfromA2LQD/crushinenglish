"""
Vercel Python Serverless Function & Cron Job: /api/send_report
Sends periodic English progress & weakness reports to 2 recipients:
1) Learner's email (USER_EMAIL)
2) Accountability email (default: chinguyenlop5.4@gmail.com)
"""
from http.server import BaseHTTPRequestHandler
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import datetime
import json
import os
import smtplib

DEFAULT_SECOND_EMAIL = "chinguyenlop5.4@gmail.com"


def build_html_report(data: dict) -> str:
    user_name = data.get("userName", "Phó Giám đốc")
    cefr = data.get("cefrLevel", "B1")
    streak = data.get("streak", 0)
    xp = data.get("xp", 0)
    hard_mode = data.get("hardMode", False)
    skills = data.get("skillScores", {"listening": 0, "speaking": 0, "reading": 0, "writing": 0})
    strong = data.get("strongAreas", [])
    weak = data.get("weakAreas", [])
    today = datetime.date.today().strftime("%d/%m/%Y")

    status_badge = (
        '<span style="background:#FEE2E2;color:#DC2626;padding:4px 10px;border-radius:999px;font-weight:700;">CẢNH BÁO: Vắng >2 ngày (Đã tăng độ khó C1)</span>'
        if hard_mode
        else '<span style="background:#DCFCE7;color:#15803D;padding:4px 10px;border-radius:999px;font-weight:700;">Kỷ luật tốt (Học đều đặn)</span>'
    )

    return f"""
    <div style="font-family:Inter,Arial,sans-serif;max-width:620px;margin:0 auto;background:#ffffff;border:1px solid #e2e8f0;border-radius:16px;overflow:hidden;">
      <div style="background:#58CC02;color:#ffffff;padding:24px;">
        <h2 style="margin:0;font-size:20px;">FinLingo — Báo cáo Tiến độ Tiếng Anh Định kỳ</h2>
        <p style="margin:6px 0 0;font-size:13px;opacity:0.95;">Ngày báo cáo: {today} • Học viên: {user_name}</p>
      </div>
      <div style="padding:24px;color:#1e293b;font-size:14px;line-height:1.6;">
        <p style="margin-top:0;">Trạng thái kỷ luật: {status_badge}</p>
        <table style="width:100%;border-collapse:collapse;margin:16px 0;">
          <tr>
            <td style="padding:10px;background:#f8fafc;border-radius:8px;text-align:center;"><strong>CEFR</strong><br/><span style="font-size:20px;color:#1CB0F6;font-weight:800;">{cefr}</span></td>
            <td style="padding:10px;background:#f8fafc;border-radius:8px;text-align:center;"><strong>Streak</strong><br/><span style="font-size:20px;color:#FF9600;font-weight:800;">{streak} ngày</span></td>
            <td style="padding:10px;background:#f8fafc;border-radius:8px;text-align:center;"><strong>Tổng XP</strong><br/><span style="font-size:20px;color:#58CC02;font-weight:800;">{xp}</span></td>
          </tr>
        </table>
        <h3 style="margin-bottom:8px;">1. Điểm 4 kỹ năng</h3>
        <ul>
          <li>Listening (Nghe): <strong>{skills.get('listening', 0)}/100</strong></li>
          <li>Speaking (Nói): <strong>{skills.get('speaking', 0)}/100</strong></li>
          <li>Reading (Đọc): <strong>{skills.get('reading', 0)}/100</strong></li>
          <li>Writing (Viết): <strong>{skills.get('writing', 0)}/100</strong></li>
        </ul>
        <h3 style="margin-bottom:8px;">2. Điểm mạnh & Tiến bộ</h3>
        <ul>{"".join(f"<li>{s}</li>" for s in strong) or "<li>Đang tích lũy dữ liệu học tập.</li>"}</ul>
        <h3 style="margin-bottom:8px;color:#dc2626;">3. Điểm yếu cần tập trung tuần tới</h3>
        <ul>{"".join(f"<li>{w}</li>" for w in weak) or "<li>Tiếp tục duy trì bài kiểm tra ngắn 15 phút mỗi tuần.</li>"}</ul>
      </div>
    </div>
    """


def send_smtp_email(recipients: list, subject: str, html_body: str) -> dict:
    host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    port = int(os.environ.get("SMTP_PORT", "587"))
    user = os.environ.get("SMTP_USER", "")
    password = os.environ.get("SMTP_PASS", "")
    if not user or not password:
        return {"sent": False, "reason": "SMTP_USER / SMTP_PASS chưa được cấu hình trong Vercel Environment Variables."}

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = user
    msg["To"] = ", ".join(recipients)
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP(host, port, timeout=15) as server:
        server.starttls()
        server.login(user, password)
        server.sendmail(user, recipients, msg.as_string())
    return {"sent": True, "recipients": recipients}


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Supports Vercel Cron automated trigger
        recipients = [
            e for e in [
                os.environ.get("USER_EMAIL", "").strip(),
                os.environ.get("SECOND_REPORT_EMAIL", DEFAULT_SECOND_EMAIL).strip(),
            ] if e
        ]
        html_body = build_html_report({})
        res = send_smtp_email(recipients, "FinLingo — Báo cáo Tiến độ Tiếng Anh Hàng Tuần", html_body)
        self._send_json(200, res)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
            recipients = body.get("recipients") or [
                e for e in [
                    os.environ.get("USER_EMAIL", "").strip(),
                    os.environ.get("SECOND_REPORT_EMAIL", DEFAULT_SECOND_EMAIL).strip(),
                ] if e
            ]
            if DEFAULT_SECOND_EMAIL not in recipients:
                recipients.append(DEFAULT_SECOND_EMAIL)
            html_body = build_html_report(body)
            subject = f"FinLingo Progress Report — {body.get('userName', 'Phó Giám đốc')} (CEFR {body.get('cefrLevel', 'B1')})"
            res = send_smtp_email(recipients, subject, html_body)
            self._send_json(200, res)
        except Exception as exc:
            self._send_json(500, {"error": str(exc)})

    def _send_json(self, status: int, payload: dict):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps(payload, ensure_ascii=False).encode("utf-8"))
