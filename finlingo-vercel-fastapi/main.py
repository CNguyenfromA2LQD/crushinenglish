"""
FinLingo Executive English — FastAPI Backend for Vercel
Entrypoint: main:app (auto-detected by Vercel FastAPI preset)
Endpoints:
  - GET  /                  -> Serves public/index.html
  - GET  /api/health        -> Health check
  - POST /api/analyze       -> Claude API (CLAUDE_API_KEY) grading & analysis
  - GET/POST /api/send_report -> Periodic dual-email progress report (incl. chinguyenlop5.4@gmail.com)
"""
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any, Dict, List, Optional
import datetime
import json
import os
import smtplib
import urllib.request

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from pydantic import BaseModel

app = FastAPI(title="FinLingo Executive English API")

BASE_DIR = Path(__file__).resolve().parent
INDEX_HTML_PATH = BASE_DIR / "public" / "index.html"
DEFAULT_SECOND_EMAIL = "chinguyenlop5.4@gmail.com"


class AnalyzePayload(BaseModel):
    type: str = "writing_eval"
    text: str = ""
    keywords: List[str] = []
    isCorrect: Optional[bool] = None
    lang: str = "vi"
    hardMode: bool = False
    apiKey: Optional[str] = None
    model: Optional[str] = None
    explain_vi: Optional[str] = None
    explain_en: Optional[str] = None


class ReportPayload(BaseModel):
    recipients: Optional[List[str]] = None
    userName: str = "Phó Giám đốc"
    cefrLevel: str = "B1"
    streak: int = 0
    xp: int = 0
    skillScores: Dict[str, Any] = {"listening": 0, "speaking": 0, "reading": 0, "writing": 0}
    strongAreas: List[str] = []
    weakAreas: List[str] = []
    hardMode: bool = False


def get_claude_api_key(override_key: Optional[str] = None) -> str:
    return (
        os.environ.get("CLAUDE_API_KEY")
        or os.environ.get("ANTHROPIC_API_KEY")
        or override_key
        or ""
    ).strip()


def call_claude(api_key: str, model: str, system_prompt: str, user_prompt: str) -> str:
    url = "https://api.anthropic.com/v1/messages"
    payload = {
        "model": model or "claude-sonnet-4-20250514",
        "max_tokens": 700,
        "system": system_prompt,
        "messages": [{"role": "user", "content": user_prompt}],
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        blocks = data.get("content", [])
        return "".join(b.get("text", "") for b in blocks if b.get("type") == "text")


def fallback_writing_eval(text: str, keywords: List[str]) -> Dict[str, Any]:
    words = [w for w in text.strip().split() if w]
    wc = len(words)
    lower = text.lower()
    matched = [k for k in keywords if k.lower() in lower]
    score = 40
    if wc >= 25:
        score += 22
    elif wc >= 12:
        score += 12
    score += min(25, len(matched) * 8)
    if any(c in lower for c in ["however", "therefore", "while", "because", "consequently"]):
        score += 13
    if wc < 6:
        score = 20
    score = min(100, score)
    return {
        "score": score,
        "feedback_vi": f"Độ dài {wc} từ. Từ khóa chuyên ngành đạt: {', '.join(matched) if matched else 'chưa có'}. Gợi ý: bổ sung lập luận gắn với dòng tiền/OpEx và từ nối điều hành.",
        "feedback_en": f"{wc} words. Target terms used: {', '.join(matched) if matched else 'none yet'}. Tip: link your stance to cash flow/OpEx and use executive connectors.",
        "engine": "fastapi-fast-fallback",
    }


def build_html_report(data: Dict[str, Any]) -> str:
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


def send_smtp_email(recipients: List[str], subject: str, html_body: str) -> Dict[str, Any]:
    host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    port = int(os.environ.get("SMTP_PORT", "587"))
    user = os.environ.get("SMTP_USER", "")
    password = os.environ.get("SMTP_PASS", "")
    if not user or not password:
        return {
            "sent": False,
            "reason": "SMTP_USER / SMTP_PASS chưa được cấu hình trong Vercel Environment Variables.",
        }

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


@app.get("/", response_class=HTMLResponse)
def serve_home():
    if INDEX_HTML_PATH.exists():
        return FileResponse(INDEX_HTML_PATH, media_type="text/html")
    return HTMLResponse("<h1>FinLingo</h1><p>public/index.html not found.</p>", status_code=404)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "framework": "fastapi",
        "claude_configured": bool(get_claude_api_key()),
    }


@app.post("/api/analyze")
def analyze_endpoint(body: AnalyzePayload):
    api_key = get_claude_api_key(body.apiKey)
    model = body.model or os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-20250514")

    if not api_key:
        if body.type == "quiz":
            return {
                "score": 100 if body.isCorrect else 35,
                "feedback_vi": body.explain_vi or "Đã phân tích câu trả lời.",
                "feedback_en": body.explain_en or "Answer analyzed.",
                "engine": "fastapi-fast-fallback",
            }
        return fallback_writing_eval(body.text, body.keywords)

    system_prompt = (
        "You are an Executive Business English coach for a Vietnamese Deputy Director "
        "at a software company transitioning into Corporate Finance. "
        "Return strict JSON with keys: score (0-100 int), feedback_vi (concise Vietnamese), "
        "feedback_en (concise English), upgrade_sentence (C1 executive rewrite). "
        + ("Apply strict C1 executive grading standards (Discipline Mode)." if body.hardMode else "")
    )
    user_prompt = json.dumps(
        {
            "task_type": body.type,
            "response_text": body.text,
            "target_keywords": body.keywords,
            "is_correct": body.isCorrect,
        },
        ensure_ascii=False,
    )

    try:
        raw_text = call_claude(api_key, model, system_prompt, user_prompt)
        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError:
            parsed = {"score": 78, "feedback_vi": raw_text[:400], "feedback_en": raw_text[:400]}
        parsed["engine"] = f"claude:{model}"
        return parsed
    except Exception as exc:
        fb = fallback_writing_eval(body.text, body.keywords)
        fb["warning"] = str(exc)
        return fb


@app.get("/api/send_report")
def cron_send_report():
    recipients = [
        e for e in [
            os.environ.get("USER_EMAIL", "").strip(),
            os.environ.get("SECOND_REPORT_EMAIL", DEFAULT_SECOND_EMAIL).strip(),
        ] if e
    ]
    html_body = build_html_report({})
    return send_smtp_email(recipients, "FinLingo — Báo cáo Tiến độ Tiếng Anh Hàng Tuần", html_body)


@app.post("/api/send_report")
def manual_send_report(body: ReportPayload):
    recipients = list(body.recipients or [])
    if not recipients:
        recipients = [
            e for e in [
                os.environ.get("USER_EMAIL", "").strip(),
                os.environ.get("SECOND_REPORT_EMAIL", DEFAULT_SECOND_EMAIL).strip(),
            ] if e
        ]
    if DEFAULT_SECOND_EMAIL not in recipients:
        recipients.append(DEFAULT_SECOND_EMAIL)
    html_body = build_html_report(body.model_dump())
    subject = f"FinLingo Progress Report — {body.userName} (CEFR {body.cefrLevel})"
    return send_smtp_email(recipients, subject, html_body)
