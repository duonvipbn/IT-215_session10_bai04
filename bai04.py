'''

2. Thuật toán xử lý tuần tự
Quy trình nghiệp vụ của API được thực thi qua các bước sau:

Xác thực dữ liệu: FastAPI tự động kiểm tra định dạng dữ liệu đầu vào dựa trên kiểu khai báo của tham số shipment_id.

Mở kết nối: API sử dụng Dependency để mở một phiên làm việc (Session) an toàn với MySQL.

Kiểm tra thực trạng dữ liệu (SELECT): Truy vấn trong bảng shipments xem có tồn tại bản ghi khớp với shipment_id do Client truyền lên hay không.

Xử lý rẽ nhánh:

Nếu đã tồn tại: Trả về thông tin vận đơn khớp với yêu cầu cùng mã trạng thái 200 OK.

Nếu chưa tồn tại: Ngắt tiến trình và trả về lỗi 404 Not Found kèm thông báo chi tiết.

Đóng kết nối: Tự động giải phóng Session sau khi hoàn thành request.

Phần 2: So sánh và Lựa chọn giải pháp
Giải pháp 1 Sử dụng .all() và lọc bằng Python Hệ thống gửi lệnh SELECT lấy toàn bộ 100.000 bản ghi từ database lên RAM Server rồi mới lọc. Cách này xử lý rất chậm, tiêu tốn cực kỳ nhiều bộ nhớ RAM và dễ gây nghẽn CPU của Application Server khi dữ liệu phình to.

Giải pháp 2 Sử dụng .first() trực tiếp từ DB Hệ thống biên dịch câu lệnh SQL có kèm điều kiện WHERE và giới hạn LIMIT 1. Database sẽ dừng tìm kiếm ngay khi thấy bản ghi khớp đầu tiên, chỉ kéo đúng 1 bản ghi duy nhất lên RAM, giúp tốc độ phản hồi tức thời.

lựa chọn: Sử dụng Giải pháp 2 trực tiếp từ Database để tối ưu hóa tài nguyên phần cứng, giảm thiểu băng thông đường truyền và ngăn chặn triệt để nguy cơ tràn bộ nhớ RAM Server.

Phần 3: 
'''

from fastapi import FastAPI, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

DATABASE_URL = "mysql+pymysql://root:19112006@localhost:3306/connect_db"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

class ShipmentModel(Base):
    __tablename__ = "shipments"

    id = Column(Integer, primary_key=True, index=True)
    shipment_code = Column(String(50), unique=True, nullable=False)
    status = Column(String(50), nullable=False)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class ShipmentResponse(BaseModel):
    id: int
    shipment_code: str
    status: str

    class Config:
        from_attributes = True

app = FastAPI()

@app.get("/shipments/{shipment_id}", response_model=ShipmentResponse, status_code=status.HTTP_200_OK)
def get_shipment(shipment_id: int, db: Session = Depends(get_db)):
    shipment = db.query(ShipmentModel).filter(ShipmentModel.id == shipment_id).first()

    if not shipment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy thông tin vận đơn yêu cầu"
        )

    return shipment