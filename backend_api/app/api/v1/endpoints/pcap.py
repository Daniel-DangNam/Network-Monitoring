import os
import shutil
from fastapi import APIRouter, UploadFile, File, HTTPException
from app.schemas.pcap import PcapSummaryResponse
from app.services.pcap_service import pcap_service

router = APIRouter()

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/upload-async")
async def upload_pcap_async(file: UploadFile = File(...)):
    if not file.filename.endswith((".pcap", ".pcapng", ".cap")):
        raise HTTPException(status_code=400, detail="Chỉ hỗ trợ tệp định dạng .pcap hoặc .pcapng!")

    file_path = os.path.join(UPLOAD_DIR, file.filename)
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        job_id = pcap_service.start_parse_job(file_path, file.filename)
        return {"job_id": job_id, "filename": file.filename}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi khi khởi tạo phân tích PCAP: {str(e)}")


@router.get("/progress/{job_id}")
async def get_pcap_progress(job_id: str):
    job = pcap_service.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Không tìm thấy tiến trình phân tích!")
    return job


@router.post("/upload", response_model=PcapSummaryResponse)
async def upload_pcap(file: UploadFile = File(...)):
    if not file.filename.endswith((".pcap", ".pcapng", ".cap")):
        raise HTTPException(status_code=400, detail="Chỉ hỗ trợ tệp định dạng .pcap hoặc .pcapng!")
    
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        result = pcap_service.parse_pcap_file(file_path)
        result["filename"] = file.filename
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi khi xử lý file PCAP: {str(e)}")

