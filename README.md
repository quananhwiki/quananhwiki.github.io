# Quần Anh Wiki

Wiki do người chơi Tam Quốc Quần Anh lập: tướng, trang phục, Cổ Vật, thần thú, yêu linh, báu vật, cẩm nang, ngọc tỷ và những món sắp ra mắt.

**Đây không phải trang chính thức của game.** Hình ảnh, giọng nói và dữ liệu game thuộc về chủ sở hữu của trò chơi. Nếu bạn là chủ sở hữu và muốn gỡ nội dung nào, hãy mở một Issue. Một phần nội dung lấy từ tài liệu của Quang Anh.

## Cách trang tự cập nhật

2h sáng mỗi ngày GitHub quét sự kiện, 3 ngày một lần quét thêm phiên bản game (`dung.py`): đọc tệp dữ liệu công khai của game, so với lần trước, có gì mới thì dựng lại trang và đăng. Không cần đăng nhập game, không cần AI.

- `sapramat/`: đọc dữ liệu, vẽ mô hình, ghép từng món.
- `sapramat/ten_rieng.json`: tên và hình bổ sung cho món game chưa đặt tên. Khi game có tên thật, trang tự dùng tên của game.
- `sapramat/web/index.html`: giao diện.
- Trước khi đăng, mọi hình được mở thử (`soat_tep`): hỏng hoặc trống thì lấy lại, vẫn hỏng thì bỏ trống. Hình tạm mà game dùng chung cho hàng loạt món cũng bị bỏ.
- `sapramat/du_lieu/so.json`: lịch sử thay đổi. Đừng xoá.

## Chạy trên máy

```
pip install -r requirements.txt
python dung.py --luon-dung
python -m http.server -d _site
```

## Sự kiện máy chủ gửi

- GitHub tự vào game bằng một nick phụ mỗi ngày (`thu_game.py gom`), nghe sự kiện rồi thoát. Cần mục bí mật `PHIEN_GAME`; hết hạn thì lượt chạy báo đỏ, chạy `lay_phien.bat` trên máy để lấy mã mới.
- Máy có ứng dụng chạy thêm `tu_gom.py` theo lịch Windows "QuanAnhWiki gom su kien". Nhật ký ở `sapramat/du_lieu/tu_gom.log`.
- Quét ngay: bấm nút trên wiki rồi **Run workflow**, hoặc trên máy chạy `tu_gom.py <thư mục ứng dụng> --ngay`.
- Hai bên ghép chung qua `sapramat/may_goc.kin` (đã khoá).
