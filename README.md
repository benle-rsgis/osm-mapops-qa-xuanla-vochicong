[Tiếng Việt](README.md) | [English](README.en.md)

# OpenStreetMap Map Ops & QA/QC — Khu vực Xuân La – Võ Chí Công – Ngoại Giao Đoàn, Hà Nội

Dự án thực hành quy trình biên tập, chuẩn hóa thuộc tính định tuyến và kiểm soát chất lượng (QA/QC) dữ liệu bản đồ **OpenStreetMap (OSM)** sử dụng **JOSM**, **Mapillary**, **Esri World Imagery** và **OSMCha** tại khu vực nút giao Võ Chí Công – Xuân La và Khu đô thị Ngoại Giao Đoàn (Hà Nội).

- **Tài khoản đóng góp OSM:** [LeVanBen_GIS](https://www.openstreetmap.org/user/LeVanBen_GIS)
- **Ngày thực hiện:** 30/12/2026
- **Tổng hợp khối lượng thay đổi:** 3 changesets | 3 tạo mới | 40 chỉnh sửa | 0 xóa

## 1. Danh mục Changeset đã kiểm chứng

| STT | Changeset | Liên kết kiểm tra | Nội dung kỹ thuật | Tạo / Sửa / Xóa |
| :-: | :--- | :--- | :--- | :---: |
| 1 | `#194016818` | [OSM](https://www.openstreetmap.org/changeset/194016818) · [OSMCha](https://osmcha.org/changesets/194016818) | Vá lỗi đứt nút đồ thị (dangling topology nodes) và dọn thẻ sai/thừa quanh nút giao Võ Chí Công – Xuân La. | 0 / 10 / 0 |
| 2 | `#194021263` | [OSM](https://www.openstreetmap.org/changeset/194021263) · [OSMCha](https://osmcha.org/changesets/194021263) | Chuẩn hóa thuộc tính `lanes`, `surface`, `oneway` trên các trục đường đã hoàn thiện tại Ngoại Giao Đoàn. | 0 / 20 / 0 |
| 3 | `#194032968` | [OSM](https://www.openstreetmap.org/changeset/194032968) · [OSMCha](https://osmcha.org/changesets/194032968) | Bổ sung `no_left_turn` (ngoại lệ xe buýt và xe 2 bánh) trên cả 2 chiều nhánh `primary`, gỡ thẻ `motorcar=no` xung đột với `maxspeed:motorcar=60`, tách nút rẽ phải và chuẩn hóa `turn:lanes`. | 3 / 10 / 0 |
<p align="center">
  <img src="osmcha_changesets.png" alt="Tổng hợp 3 changeset trên OSMCha" width="420">
</p>

## 2. Quy trình QA/QC 3 lớp áp dụng

1. **Lớp Hình học & Topology:**
   - Tách bạch mặt cắt đường đôi đại lộ Võ Chí Công: làn lõi ô tô (`highway=trunk`), đường gom/hỗn hợp (`highway=primary`) và nhánh chuyển làn (`highway=trunk_link`).
   - Vá các điểm nút đứt gãy (dangling nodes) và chạy **JOSM Validator** trước khi upload để loại bỏ lỗi cấu trúc `Errors` và đảm bảo không phá vỡ relation tuyến xe buýt/`Ring Road 2`.
2. **Lớp Thuộc tính định tuyến (Routing Attributes):**
   - Bổ sung đồng bộ `lanes`, `oneway`, `surface` trên các trục đường đã hoàn thiện (phân tách rõ mặt cắt `lanes=3` cho làn ô tô và `lanes=2` cho đường gom/hỗn hợp).
   - Phát hiện và gỡ bỏ lỗi mâu thuẫn ngữ nghĩa trên nhánh `primary` chiều về Bưởi (`way` dài `17.78 m`): gắn đồng thời `motorcar=no` và `maxspeed:motorcar=60`, khiến bộ định tuyến chặn nhầm cả hướng đi thẳng của ô tô.
3. **Lớp Luật cấm rẽ & Chỉ dẫn phân làn (Turn Restrictions & Lane Guidance):**
   - Phát hiện "lỗ hổng định tuyến" (*routing leak*): nhánh phụ `trunk_link` đã khóa rẽ trái, nhưng nhánh chính `primary` song song lại thiếu relation `no_left_turn` trên cả 2 chiều đi Cầu Nhật Tân và về Bưởi.
   - Tạo relation `type=restriction` (`from` – `via` – `to`) với `restriction=no_left_turn` và `except=bicycle;motorcycle;bus;mofa;moped` cho cả hai chiều.
   - Tách đoạn đường ngay tại nút tách lối rẽ phải để cô lập phạm vi áp dụng thẻ `turn:lanes=left;through|right` (chỉ gắn trước lối rẽ phải, gỡ các giá trị `|right` thừa sau điểm tách và trong lòng nút giao).

## 3. Bảng quy chiếu thực địa (QCVN 41:2024/BGTVT) sang thẻ OSM

Đối chiếu theo **QCVN 41:2024/BGTVT** (ban hành kèm Thông tư 51/2024/TT-BGTVT, có hiệu lực từ 01/01/2025), xác thực bằng ảnh Mapillary và khảo sát thực tế:

| Yếu tố thực địa | Cấu trúc thẻ / Relation OSM | Lý do kỹ thuật |
| :--- | :--- | :--- |
| Biển **P.123a** (*Cấm rẽ trái*) kèm biển phụ ô tô và biển chữ miễn trừ xe buýt/xe 2 bánh | `type=restriction`<br>`restriction=no_left_turn`<br>`except=bicycle;motorcycle;bus;mofa;moped` | Chặn ô tô rẽ trái nhưng giữ nguyên quyền rẽ trái cho xe buýt, xe máy, xe gắn máy và xe đạp; không dùng `motorcar=no` để tránh chặn hướng đi thẳng. |
| **Vạch 4.4** (*Vạch kẻ kiểu mắt võng* vàng báo không dừng xe) kèm mũi tên chỉ hướng trên làn sát phải trước lối rẽ phải và làn trái đi thẳng/rẽ trái | `lanes=2`<br>`turn:lanes=left;through\|right` | Phản ánh chính xác hướng đi trước điểm tách nhánh; tách `way` bằng phím `P` để đoạn sau lối rẽ phải không mang giá trị `\|right` sai hình học. |
| Đoạn sau lối rẽ phải / trong lòng nút giao không có mũi tên phân làn mới | Giữ `lanes=2`, bỏ trống `turn:lanes` | Tuân thủ nguyên tắc *on-the-ground rule*, tránh ép sai chỉ dẫn làn trên các bộ định tuyến. |

## 4. Nguồn dữ liệu & Công cụ

- **Biên tập & Kiểm lỗi:** JOSM (Map Paint Style: *Lane and road attributes*), JOSM Validator, OSMCha.
- **Tham chiếu:** Ảnh thực địa Mapillary, ảnh vệ tinh Esri World Imagery, khảo sát thực địa nút giao Xuân La – Võ Chí Công.
