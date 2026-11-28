# FinLingo — Website Học Tiếng Anh Tài Chính Doanh Nghiệp & Công Nghệ (FastAPI + Vercel)

Phiên bản chuẩn **FastAPI** tương thích hoàn toàn với Vercel CLI mới nhất (không còn lỗi `PYTHON_ENTRYPOINT_NOT_FOUND`).

## Cấu trúc dự án
- `main.py`: Ứng dụng **FastAPI** (`app = FastAPI()`), phục vụ giao diện web tại `/` và các API `/api/analyze` (gọi Claude API), `/api/send_report` (gửi báo cáo định kỳ về 2 email), `/api/health`.
- `public/index.html`: Giao diện người dùng phong cách Duolingo (song ngữ Anh–Việt, Sáng/Tối, kiểm tra 4 kỹ năng, sổ ghi chú, từ điển Tài chính – Phần mềm, chế độ kỷ luật >2 ngày).
- `pyproject.toml`: Khai báo sẵn `[tool.vercel] entrypoint = "main:app"`.
- `vercel.json`: Lịch Cron Job gửi báo cáo tự động mỗi Chủ nhật 20:00 giờ Việt Nam (`0 13 * * 0`).
- `cpp_engine/fast_scorer.cpp`: Mô-đun C++17 tốc độ cao (tùy chọn biên dịch cục bộ).

## Deploy lên Vercel
1. Giải nén và đẩy toàn bộ thư mục này lên GitHub (xóa thư mục `api/` cũ nếu có để tránh xung đột).
2. Trên Vercel, giữ **Framework Preset: FastAPI** (mặc định tự nhận diện từ `main.py` và `pyproject.toml`).
3. Thêm Environment Variables từ `.env.example` (`CLAUDE_API_KEY`, `USER_EMAIL`, `SECOND_REPORT_EMAIL=chinguyenlop5.4@gmail.com`, `SMTP_USER`, `SMTP_PASS`) và nhấn **Redeploy**.
