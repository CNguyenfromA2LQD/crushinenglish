# FinLingo — Website Học Tiếng Anh Tài Chính Doanh Nghiệp & Công Nghệ

Ứng dụng web học tiếng Anh cá nhân hóa (1 người dùng) thiết kế riêng cho Phó Giám đốc công ty phần mềm định hướng Tài chính Doanh nghiệp, phong cách thân thiện như Duolingo, hỗ trợ song ngữ Anh–Việt và chế độ Sáng/Tối.

## Cấu trúc dự án

- `public/index.html`: Giao diện Web tương tác (HTML/CSS/JS, Tailwind CSS, Chart.js, Web Speech API).
- `api/analyze.py`: Vercel Python Serverless Function gọi **Claude API** (`CLAUDE_API_KEY`) để phân tích đúng/sai và chấm điểm phần Viết/Nói.
- `api/send_report.py`: Vercel Python Serverless Function + Cron Job gửi báo cáo tiến độ & điểm yếu định kỳ về 2 email (Email người học & `chinguyenlop5.4@gmail.com`).
- `cpp_engine/fast_scorer.cpp`: Mô-đun C++17 tốc độ cao chấm điểm mật độ thuật ngữ Tài chính–Công nghệ và tính hệ số kỷ luật (>2 ngày vắng).
- `vercel.json`: Cấu hình định tuyến và lịch Cron gửi email định kỳ (Chủ nhật 20:00 giờ Việt Nam / 13:00 UTC).

## Hướng dẫn đẩy lên GitHub & Deploy bằng Vercel (3 phút)

1. **Đẩy mã nguồn lên GitHub:**
   ```bash
   git init
   git add .
   git commit -m "Initial commit: FinLingo Executive English"
   git branch -M main
   git remote add origin https://github.com/<username>/finlingo-executive.git
   git push -u origin main
   ```

2. **Deploy trên Vercel:**
   - Truy cập [vercel.com](https://vercel.com) → **Add New Project** → chọn repository `finlingo-executive`.
   - Trong mục **Environment Variables**, thêm các biến từ file `.env.example`:
     - `CLAUDE_API_KEY`: API key lấy từ Anthropic Console.
     - `USER_EMAIL`: Email của mẹ bạn.
     - `SECOND_REPORT_EMAIL`: `chinguyenlop5.4@gmail.com`.
     - `SMTP_USER` và `SMTP_PASS`: Gmail & App Password (16 ký tự) để hệ thống tự gửi báo cáo định kỳ.
   - Nhấn **Deploy**.

3. **Biên dịch mô-đun C++ (tùy chọn khi chạy server cục bộ):**
   ```bash
   g++ -O3 -std=c++17 cpp_engine/fast_scorer.cpp -o cpp_engine/fast_scorer
   echo "Our SaaS ARR grew while protecting Free Cash Flow and OpEx." | ./cpp_engine/fast_scorer 0
   ```
