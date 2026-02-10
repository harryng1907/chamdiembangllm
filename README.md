# Hệ Thống Chấm Điểm & Sát Hạch Tự Động
Hệ thống chấm điểm tự động sử dụng công nghệ **RAG (Retrieval-Augmented Generation)** và kiến trúc **Microservices**. Hệ thống bao gồm Backend (FastAPI) xử lý logic AI và Frontend (Streamlit) cung cấp giao diện tương tác.

## 📦 Cấu Trúc Dự Án
- **`vidu.txt`**: Dữ liệu kiến thức (Ngân hàng câu hỏi & đáp án).
- **`vector_store.py`**: Module xử lý dữ liệu (Vector Database & Embeddings).
- **`backend.py`**: API Server (FastAPI) kết nối với AI.
- **`app_pro.py`**: Giao diện người dùng (Streamlit).

---

## 🛠️ Cài Đặt (Installation)

### 1. Yêu cầu hệ thống
- Python 3.8 trở lên.
- [Ollama](https://ollama.com/) (nếu không dùng Cloud LLM)

### 2. Cài đặt thư viện
Chạy lệnh sau để cài tất cả thư viện cần thiết:
```bash
pip install -r requirements.txt
```

### 3. Cài đặt LLM (nếu không dùng Cloud LLM)
Chạy lệnh sau:
```bash
ollama pull qwen3:4b
```
Sau đó khởi động ollama:
```bash
ollama serve
```

### 4. Khởi động Backend
Chạy lệnh sau:
```bash
uvicorn backend:app --reload
```
Chờ đến khi thấy thông báo: Application startup complete.

### 5. Khởi động giao diện
Chạy lệnh sau:
```bash
streamlit run app_pro.py
```

## Lưu ý quan trọng
### Dữ liệu
Để thêm câu hỏi mới, hãy chỉnh sửa file vidu.txt theo đúng định dạng Hỏi: ... Đáp án: ... và khởi động lại Backend.

### Lỗi kết nối
 Nếu App báo lỗi không tìm thấy Server, hãy kiểm tra lại xem Bước 2 (uvicorn) có đang chạy không.
