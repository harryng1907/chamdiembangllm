import streamlit as st
import requests
import time
import random

# --- CẤU HÌNH ---
BACKEND_URL = "http://127.0.0.1:8000"

st.set_page_config(layout="wide", page_title="Hệ Thống Sát Hạch AI", page_icon=None)

# --- QUẢN LÝ TRẠNG THÁI ---
if 'exam_questions' not in st.session_state:
    st.session_state['exam_questions'] = []
if 'exam_started' not in st.session_state:
    st.session_state['exam_started'] = False

# --- THANH BÊN (SIDEBAR) ---
st.sidebar.header("Bảng Điều Khiển")
st.sidebar.markdown("---")
mode = st.sidebar.radio("Chọn Chế Độ:", ["Luyện Tập", "Bài Kiểm Tra (Sát hạch)"])
st.sidebar.markdown("---")
model = st.sidebar.selectbox("Chọn Mô Hình AI:", ["qwen3:4b"])
st.sidebar.caption(f"Đang chạy: {model}")

if st.sidebar.button("Tải lại dữ liệu"):
    st.session_state.clear()
    st.rerun()

# --- HÀM HỖ TRỢ ---
def get_all_questions():
    try:
        response = requests.get(f"{BACKEND_URL}/questions", timeout=5)
        return response.json() if response.status_code == 200 else []
    except:
        return []

def grade_with_retry(question, answer, max_retries=3):
    for attempt in range(max_retries):
        try:
            payload = {"model": model, "question": question, "student_answer": answer}
            res = requests.post(f"{BACKEND_URL}/grade", json=payload, timeout=300)
            res.raise_for_status()
            return res.json()
        except Exception as e:
            time.sleep(2)
            if attempt == max_retries - 1:
                return {"score": 0, "reason": f"Lỗi hệ thống: {str(e)}"}
    return {"score": 0, "reason": "Lỗi không xác định."}

# --- TẢI DỮ LIỆU ---
questions_data = get_all_questions()

# ==============================================================================
# CHẾ ĐỘ 1: LUYỆN TẬP
# ==============================================================================
if mode == "Luyện Tập":
    st.title("Chế Độ Luyện Tập")
    
    if not questions_data:
        st.error("Lỗi: Không kết nối được Backend hoặc file dữ liệu trống.")
        st.warning("Vui lòng kiểm tra lại 'backend.py' hoặc file 'vidu.txt'.")
        st.stop()

    col1, col2 = st.columns([1, 1])
    with col1:
        st.subheader("Đề bài")
        q_list = [q["q"] for q in questions_data]
        selected_q_text = st.selectbox("Chọn câu hỏi:", q_list)
        selected_data = next((item for item in questions_data if item["q"] == selected_q_text), None)
        st.info(f"Câu hỏi: {selected_q_text}")
        with st.expander("Xem đáp án chuẩn"):
            st.write(selected_data["ground_truth"])

    with col2:
        st.subheader("Bài làm")
        student_ans = st.text_area("Câu trả lời của bạn:", height=150)
        if st.button("Chấm Điểm", type="primary"):
            if not student_ans.strip():
                st.warning("Hãy nhập câu trả lời!")
            else:
                with st.spinner("Đang chấm..."):
                    res = grade_with_retry(selected_q_text, student_ans)
                    
                    # Logic icon theo yêu cầu
                    score = res.get('score', 0)
                    icon = "✅" if score == 1 else "⚠️" if score == 0.5 else "❌"
                    
                    st.write(f"Kết quả: {icon} {score}/1.0")
                    st.write(f"Nhận xét: {res.get('reason')}")

# ==============================================================================
# CHẾ ĐỘ 2: BÀI KIỂM TRA (SÁT HẠCH)
# ==============================================================================
elif mode == "Bài Kiểm Tra (Sát hạch)":
    st.title("Bài Kiểm Tra Chính Thức")
    st.info("Hệ thống sẽ chấm từng câu một. Yêu cầu đạt trên 3.5 điểm.")
    
    # KIỂM TRA DỮ LIỆU (QUAN TRỌNG ĐỂ KHÔNG BỊ TRẮNG MÀN HÌNH)
    if not questions_data:
        st.error("Lỗi dữ liệu: Không tìm thấy câu hỏi nào.")
        st.stop()

    # TRẠNG THÁI 1: CHƯA BẮT ĐẦU -> HIỆN NÚT BẮT ĐẦU
    if not st.session_state['exam_started']:
        if st.button("Bắt đầu làm bài thi", type="primary"):
            if len(questions_data) < 5:
                st.error(f"Dữ liệu không đủ (chỉ có {len(questions_data)} câu). Cần tối thiểu 5 câu.")
            else:
                st.session_state['exam_questions'] = random.sample(questions_data, 5)
                st.session_state['exam_started'] = True
                st.rerun()

    # TRẠNG THÁI 2: ĐANG LÀM BÀI -> HIỆN ĐỀ THI
    else:
        # Kiểm tra lại lần nữa cho chắc
        if not st.session_state['exam_questions']:
            st.error("Lỗi trạng thái: Đã bắt đầu nhưng không có câu hỏi. Vui lòng tải lại.")
            if st.button("Thử lại"):
                st.session_state['exam_started'] = False
                st.rerun()
            st.stop()

        # FORM LÀM BÀI
        with st.form("exam_form"):
            user_answers = {}
            for i, item in enumerate(st.session_state['exam_questions']):
                st.write(f"**Câu {i+1}:** {item['q']}")
                user_answers[i] = st.text_area(f"Trả lời câu {i+1}", key=f"ans_{i}")
                st.markdown("---")
            
            submitted = st.form_submit_button("Nộp Bài")

        # KHI BẤM NỘP BÀI
        if submitted:
            st.subheader("Kết Quả Đánh Giá")
            result_container = st.container()
            progress_bar = st.progress(0)
            
            total_score = 0
            
            # CHẤM TỪNG CÂU (1-BY-1)
            for i, item in enumerate(st.session_state['exam_questions']):
                q_text = item['q']
                ans_text = user_answers[i]
                
                # Thông báo đang chấm
                with result_container:
                    status = st.empty()
                    status.text(f"Đang chấm câu {i+1}/5...")
                
                # Gọi API
                if not ans_text.strip():
                    res = {"score": 0, "reason": "Không trả lời."}
                else:
                    res = grade_with_retry(q_text, ans_text)
                
                status.empty() # Xóa thông báo
                
                # Hiển thị kết quả câu hiện tại
                with result_container:
                    score = res.get('score', 0)
                    total_score += score
                    
                    # Icon logic (Giữ lại theo yêu cầu)
                    icon = "✅" if score == 1 else "⚠️" if score == 0.5 else "❌"
                    
                    st.write(f"**Câu {i+1}:** {q_text}")
                    st.write(f"{icon} Điểm: {score} | Nhận xét: {res.get('reason')}")
                    st.markdown("---")
                
                progress_bar.progress((i + 1) / 5)
                # time.sleep(0.5) # Bỏ comment nếu muốn chậm lại để nhìn cho sướng

            # TỔNG KẾT (VIỆT HÓA HOÀN TOÀN)
            st.header("KẾT QUẢ CHUNG CUỘC")
            col_final1, col_final2 = st.columns([1, 2])
            
            with col_final1:
                st.metric("TỔNG ĐIỂM", f"{total_score} / 5.0")
            
            with col_final2:
                if total_score >= 4.5:
                    st.success("XUẤT SẮC")
                    st.balloons()
                elif total_score >= 3.5:
                    st.warning("ĐẠT")
                else:
                    st.error("TRƯỢT")

            if st.button("Làm bài kiểm tra mới"):
                st.session_state['exam_started'] = False
                st.session_state['exam_questions'] = []
                st.rerun()