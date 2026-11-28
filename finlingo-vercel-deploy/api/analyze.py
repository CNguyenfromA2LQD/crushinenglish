"""
Vercel Python Serverless Function: /api/analyze
Uses Claude API (CLAUDE_API_KEY / ANTHROPIC_API_KEY) to analyze quiz answers,
grade 4-skill placement/practice essays, and generate personalized curricula.
"""
from http.server import BaseHTTPRequestHandler
import json
import os
import urllib.request
import urllib.error


def get_claude_api_key(body: dict) -> str:
    return (
        os.environ.get("CLAUDE_API_KEY")
        or os.environ.get("ANTHROPIC_API_KEY")
        or body.get("apiKey")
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


def fallback_writing_eval(text: str, keywords: list) -> dict:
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
        "engine": "python-fast-fallback",
    }


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
            api_key = get_claude_api_key(body)
            task_type = body.get("type", "writing_eval")
            hard_mode = bool(body.get("hardMode", False))
            model = body.get("model") or os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-20250514")

            if not api_key:
                result = fallback_writing_eval(body.get("text", ""), body.get("keywords", []))
                self._send_json(200, result)
                return

            system_prompt = (
                "You are an Executive Business English coach for a Vietnamese Deputy Director "
                "at a software company transitioning into Corporate Finance. "
                "Return strict JSON with keys: score (0-100 int), feedback_vi (concise Vietnamese), "
                "feedback_en (concise English), upgrade_sentence (C1 executive rewrite). "
                + ("Apply strict C1 executive grading standards (Discipline Mode)." if hard_mode else "")
            )
            user_prompt = json.dumps(
                {
                    "task_type": task_type,
                    "response_text": body.get("text", ""),
                    "target_keywords": body.get("keywords", []),
                    "is_correct": body.get("isCorrect"),
                },
                ensure_ascii=False,
            )

            raw_text = call_claude(api_key, model, system_prompt, user_prompt)
            try:
                parsed = json.loads(raw_text)
            except json.JSONDecodeError:
                parsed = {
                    "score": 78,
                    "feedback_vi": raw_text[:400],
                    "feedback_en": raw_text[:400],
                }
            parsed["engine"] = f"claude:{model}"
            self._send_json(200, parsed)
        except Exception as exc:
            self._send_json(500, {"error": str(exc)})

    def _send_json(self, status: int, payload: dict):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps(payload, ensure_ascii=False).encode("utf-8"))
