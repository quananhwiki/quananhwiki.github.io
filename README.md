# Quần Anh Wiki

Wiki do người chơi Tam Quốc Quần Anh lập: tướng, trang phục, Cổ Vật, thần thú, yêu linh, báu vật, cẩm nang, ngọc tỷ và những món sắp ra mắt.

**Đây không phải trang chính thức của game.** Hình ảnh, giọng nói và dữ liệu game thuộc về chủ sở hữu của trò chơi. Nếu bạn là chủ sở hữu và muốn gỡ nội dung nào, hãy mở một Issue. Một phần nội dung lấy từ tài liệu của Quang Anh.

## Cách trang tự cập nhật

GitHub chạy `dung.py` mỗi giờ: đọc tệp dữ liệu công khai của game, so với lần trước, có gì mới thì dựng lại trang và đăng. Không cần đăng nhập game, không cần AI.

- `sapramat/`: đọc dữ liệu, vẽ mô hình, ghép từng món.
- `sapramat/ten_rieng.json`: tên và hình bổ sung cho món game chưa đặt tên. Khi game có tên thật, trang tự dùng tên của game.
- `sapramat/web/index.html`: giao diện.
- `sapramat/du_lieu/so.json`: lịch sử thay đổi. Đừng xoá.

## Chạy trên máy

```
pip install -r requirements.txt
python dung.py --luon-dung
python -m http.server -d _site
```

## Sự kiện máy chủ gửi

GitHub không tự lấy được phần này. Trên máy có ứng dụng, lịch Windows "QuanAnhWiki gom su kien" chạy 3 ngày một lần:

```
py -X utf8 tu_gom.py <thư mục ứng dụng>
```

Script gom sự kiện mới, dựng lại, khoá rồi đẩy lên. Nhật ký ở `sapramat/du_lieu/tu_gom.log`.
