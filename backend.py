from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import requests
import json
import re
from vector_store import KnowledgeBase
app = FastAPI(title="AI Grading Microservice", version="2.0 Enterprise")
kb = KnowledgeBase("vidu.txt")

OLLAMA_URL = "http://localhost:11434/api/chat"

class GradingRequest(BaseModel):
    model: str
    question: str 
    student_answer: str

def clean_json(text):
    text = re.sub(r"```json\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"```", "", text)
    start, end = text.find("{"), text.rfind("}") + 1
    return text[start:end] if start != -1 and end != -1 else text

@app.get("/questions")
def get_questions():
    return kb.get_all_questions()


@app.post("/grade")
def grade_answer(request: GradingRequest):
    print(f"📨 Received Grading Request for: {request.question[:30]}...")
    context = kb.search(request.question)
    
    if not context:
        raise HTTPException(status_code=404, detail="Knowledge retrieval failed. Question not in database.")

    ground_truth = context['ground_truth']
    matched_q = context['matched_question']

    print(f"🔍 RAG Match: '{matched_q}'")

    prompt = f"""
    Bạn là Giám Khảo AI Chuyên Nghiệp.
    
    ### DỮ LIỆU CẦN XỬ LÝ:
    1. ĐÁP ÁN CHUẨN (Ground Truth): "{ground_truth}"
    2. TRẢ LỜI CỦA HỌC SINH: "{request.student_answer}"
    
    ### QUY TRÌNH CHẤM ĐIỂM (Chain of Thought):
    Bước 1: Tự động trích xuất các "Từ Khóa Quan Trọng" (Key Points) từ ĐÁP ÁN CHUẨN.
    Bước 2: Kiểm tra xem câu trả lời của học sinh có chứa các ý của từ khóa đó không (chấp nhận từ đồng nghĩa).
    Bước 3: Quyết định điểm số.
    
    ### THANG ĐIỂM:
    - 1.0: Có đủ các ý chính quan trọng.
    - 0.5: Thiếu một vài ý quan trọng hoặc diễn đạt quá sơ sài.
    - 0.0: Sai hoàn toàn.

    OUTPUT JSON ONLY:
    {{
        "key_points_extracted": ["ý 1", "ý 2", "ý 3"], 
        "score": 0.5, 
        "reason": "Giải thích: Học sinh đã nêu được ý 1 (tốc độ) nhưng thiếu ý 2 (tiết kiệm pin)." 
    }}
    """

    payload = {
        "model": request.model,
        "messages": [{"role": "user", "content": prompt}],
        "format": "json",
        "stream": False,
        "options": {"temperature": 0.0}
    }

    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=300)
        response.raise_for_status()
        
        data = response.json()
        raw_text = data.get('message', {}).get('content', '') or data.get('response', '')

        result = json.loads(clean_json(raw_text))
        return result

    except requests.exceptions.Timeout:
        raise HTTPException(status_code=504, detail="Model timeout.")
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
