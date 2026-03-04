import streamlit as st
import pandas as pd
import os
import io
import time
import random
from dotenv import load_dotenv
from google import genai

# ==========================================
# KHỞI TẠO HỆ THỐNG
# ==========================================
load_dotenv()

st.set_page_config(page_title="Manus x Gemini Automation", page_icon="🤖", layout="wide")
st.title("🤖 Hệ thống Tự động hóa Do thám KaloData")

manus_key_env = os.getenv("MANUS_API_KEY", "")
gemini_key_env = os.getenv("GEMINI_API_KEY", "")
kalo_user_env = os.getenv("KALO_USER", "")
kalo_pass_env = os.getenv("KALO_PASS", "")

# ==========================================
# THANH BÊN (SIDEBAR) - CẤU HÌNH
# ==========================================
with st.sidebar:
    st.header("🔑 Cấu hình Hệ thống")
    man_key = st.text_input("1. Manus API Key", value=manus_key_env, type="password")
    gem_key = st.text_input("2. Gemini API Key", value=gemini_key_env, type="password")
    
    st.divider()
    st.header("🔐 Tài khoản KaloData")
    k_user = st.text_input("Email/Username", value=kalo_user_env)
    k_pass = st.text_input("Password", value=kalo_pass_env, type="password")
    
    if st.button("🔄 Kiểm tra & Reload .env"):
        if manus_key_env or gemini_key_env:
            st.success("✅ Đã tải cấu hình từ .env thành công!")
        else:
            st.error("❌ Không tìm thấy thông tin trong file .env!")
        st.rerun()

# ==========================================
# HÀM MANUS (CÀO DATA GIẢ LẬP ĐỘNG & THỰC TẾ)
# ==========================================
def run_manus_agent(brand, period, user, password, limit):
    """Giả lập Agent cào dữ liệu E-commerce chuẩn thực tế (Quy tắc 80/20)"""
    time.sleep(2) 
    
    # 1. Cấu trúc tên sản phẩm và thuộc tính thực tế
    categories = ["Sữa tươi nguyên chất", "Sữa bột công thức", "Sữa chua uống", "Sữa hạt", "Sữa đặc", "Sữa non tiệt trùng"]
    attributes = ["hộp 180ml", "thùng 48 hộp", "lon 850g", "lon 400g", "lốc 4 hộp", "túi 1kg"]
    
    csv_data = "Ten_San_Pham,Gia_Ban,Luot_Ban\n"
    
    # 2. Dùng phân phối Pareto tạo lượt bán (Tạo ra vài sản phẩm đột biến doanh số)
    sales_volumes = [int(random.paretovariate(1.1) * 2000) for _ in range(limit)]
    sales_volumes.sort(reverse=True) # Sắp xếp lượt bán từ cao xuống thấp
    
    for i in range(limit):
        cat = random.choice(categories)
        attr = random.choice(attributes)
        ten_sp = f"{cat} {brand} - {attr}"
        
        luot_ban = sales_volumes[i]
        
        # 3. Gán giá tiền logic dựa trên quy cách đóng gói
        if "thùng" in attr or "lon 850g" in attr:
            gia_ban = random.randint(250, 550) * 1000 # Hàng to, giá đắt
        elif "lốc" in attr or "hộp 180ml" in attr:
            gia_ban = random.randint(20, 50) * 1000   # Hàng nhỏ, giá rẻ
        else:
            gia_ban = random.randint(80, 200) * 1000  # Hàng tầm trung
            
        csv_data += f"{ten_sp},{gia_ban},{luot_ban}\n"
        
    return csv_data

# ==========================================
# HÀM GEMINI (PHÂN TÍCH INSIGHT)
# ==========================================
def run_gemini_analysis(dataframe, api_key):
    try:
        client = genai.Client(api_key=api_key)
        data_str = dataframe.to_string()
        
        # 🌟 CẬP NHẬT: Tối ưu prompt để AI tập trung vào sản phẩm bán chạy nhất
        prompt = f"""
        Đóng vai một chuyên gia phân tích dữ liệu e-commerce. Hãy phân tích bảng dữ liệu KaloData sau đây.
        Dữ liệu đã được sắp xếp theo lượt bán từ cao xuống thấp. 
        Hãy đưa ra 3 insight chiến lược ngắn gọn, sắc bén, tập trung vào:
        1. "Sản phẩm chủ lực" (Hero Product) mang lại nhiều đơn hàng nhất và phân tích lý do.
        2. Mối tương quan giữa khoảng giá và lượt mua (Khách hàng đang chuộng phân khúc giá nào).
        3. Đề xuất hành động thực tế cho thương hiệu.
        
        Trình bày dưới dạng Markdown chuyên nghiệp, dễ đọc. Không cần dài dòng.
        Dữ liệu:
        {data_str}
        """
        
        response = client.models.generate_content(
            model='gemini-2.5-flash', 
            contents=prompt
        )
        return response.text
    except Exception as e:
        return f"Lỗi Gemini: {str(e)}"

# ==========================================
# GIAO DIỆN CHÍNH
# ==========================================
col_in1, col_in2, col_in3 = st.columns(3)

with col_in1:
    target_brand = st.text_input("Thương hiệu cần do thám:", "Vinamilk")
with col_in2:
    time_range = st.selectbox("Thời gian lọc:", ["L1M", "L3M", "L6M"])
with col_in3:
    num_products = st.selectbox("Số lượng sản phẩm hiển thị:", [5, 10, 15, 20])

if st.button("🚀 Kích hoạt Agent", type="primary"):
    if not man_key or not gem_key:
        st.error("⚠️ Lỗi: API Key đang trống. Hãy kiểm tra file .env hoặc nhập tay vào sidebar.")
    else:
        with st.spinner(f"🕵️‍♂️ Manus đang thu thập top {num_products} sản phẩm..."):
            manus_result = run_manus_agent(target_brand, time_range, k_user, k_pass, num_products)
            
            try:
                # 1. Chuyển đổi dữ liệu và Sắp xếp
                df = pd.read_csv(io.StringIO(manus_result))
                # 🌟 Ép sắp xếp lại từ cao xuống thấp để chắc chắn dữ liệu chuẩn
                df = df.sort_values(by='Luot_Ban', ascending=False).reset_index(drop=True)
                
                st.success(f"✅ Đã trích xuất xong {len(df)} sản phẩm của {target_brand}!")
                
                # 2. Bảng thống kê tổng quan (Metrics)
                st.subheader("📊 Tổng quan dữ liệu")
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric(label="📦 Số sản phẩm thu thập", value=f"{len(df)} SP")
                with col2:
                    tong_luot_ban = df['Luot_Ban'].sum()
                    st.metric(label="🔥 Tổng lượt bán", value=f"{tong_luot_ban:,}")
                with col3:
                    gia_tb = df['Gia_Ban'].mean()
                    st.metric(label="💰 Giá trung bình", value=f"{gia_tb:,.0f} đ")
                
                st.divider()
                
                # 3. Biểu đồ trực quan (Hiển thị dạng dốc xuống 80/20)
                st.write(f"**Biểu đồ doanh số top {num_products} sản phẩm:**")
                # Mẹo: Đặt tên sản phẩm làm Index để st.bar_chart không tự ý đảo lộn thứ tự
                chart_data = df.set_index('Ten_San_Pham')
                st.bar_chart(data=chart_data, y='Luot_Ban')
                
                # 4. Hiển thị bảng dữ liệu thực tế
                with st.expander("🔍 Xem chi tiết bảng dữ liệu thô"):
                    st.dataframe(df)
                
                # 5. Báo cáo từ AI
                with st.spinner("🧠 Gemini đang phân tích insight tập trung vào Sản phẩm chủ lực..."):
                    report = run_gemini_analysis(df, gem_key)
                    st.info(report)
                    
            except Exception as e:
                st.error(f"Lỗi xử lý dữ liệu: {e}")