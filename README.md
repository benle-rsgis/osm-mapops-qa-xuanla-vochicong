[Tiếng Việt](README.md) | [English](README.en.md)

# OpenStreetMap Map Ops & QA/QC — Khu vực Xuân La – Võ Chí Công – Ngoại Giao Đoàn, Hà Nội

Dự án thực hành quy trình biên tập, chuẩn hóa thuộc tính định tuyến và tự động hóa kiểm soát chất lượng (QA/QC) dữ liệu bản đồ **OpenStreetMap (OSM)** sử dụng **JOSM**, **Mapillary**, **Esri World Imagery**, **OSMCha**, **Python (Overpass/GeoPandas)**, **PostGIS** và **QGIS** tại khu vực hành lang Võ Chí Công – Xuân La – Nguyễn Hoàng Tôn và Khu đô thị Ngoại Giao Đoàn (Hà Nội).

- **Tài khoản đóng góp OSM:** [LeVanBen_GIS](https://www.openstreetmap.org/user/LeVanBen_GIS)
- **Ngày thực hiện:** 30–31/12/2026
- **Tổng hợp khối lượng thay đổi:** 4 changesets | 5 tạo mới | 44 chỉnh sửa | 0 xóa
> **Giai đoạn 2 — Kiểm thử trên Routing Engine (Valhalla):** Để xem các chỉnh sửa OSM và luật cấm rẽ trên vận hành thực tế trong bộ định tuyến đa phương tiện và khớp tuyến GPS (HMM Map-Matching `Meili`), xem repo tiếp nối: [`valhalla-routing-mapmatch-hanoi`](https://github.com/benle-rsgis/valhalla-routing-mapmatch-hanoi).
> 
## 1. Danh mục Changeset đã kiểm chứng

| STT | Changeset | Liên kết kiểm tra | Nội dung kỹ thuật | Tạo / Sửa / Xóa |
| :-: | :--- | :--- | :--- | :---: |
| 1 | `#194016818` | [OSM](https://www.openstreetmap.org/changeset/194016818) · [OSMCha](https://osmcha.org/changesets/194016818) | Vá lỗi đứt nút đồ thị (dangling topology nodes) và dọn thẻ sai/thừa quanh nút giao Võ Chí Công – Xuân La. | 0 / 10 / 0 |
| 2 | `#194021263` | [OSM](https://www.openstreetmap.org/changeset/194021263) · [OSMCha](https://osmcha.org/changesets/194021263) | Chuẩn hóa thuộc tính `lanes`, `surface`, `oneway` trên các trục đường đã hoàn thiện tại Ngoại Giao Đoàn. | 0 / 20 / 0 |
| 3 | `#194032968` | [OSM](https://www.openstreetmap.org/changeset/194032968) · [OSMCha](https://osmcha.org/changesets/194032968) | Bổ sung `no_left_turn` (ngoại lệ xe buýt và xe 2 bánh) trên cả 2 chiều nhánh `primary`, gỡ thẻ `motorcar=no` xung đột với `maxspeed:motorcar=60`, tách nút rẽ phải và chuẩn hóa `turn:lanes`. | 3 / 10 / 0 |
| 4 | `#194063759` | [OSM](https://www.openstreetmap.org/changeset/194063759) · [OSMCha](https://osmcha.org/changesets/194063759) | Sửa lỗi phình `lanes=5` trên `way/980632900` và `trunk_link`, gỡ xung đột `motorcar=no` / `maxspeed:motorcar=60`, thêm `turn:lanes` nhánh `trunk` và bổ sung 2 quan hệ `no_left_turn` (ngoại lệ xe buýt và xe 2 bánh) tại nút giao Võ Chí Công – Nguyễn Hoàng Tôn. | 2 / 4 / 0 |

<p align="center">
  <img src="images/osmcha_changesets.png" alt="Tổng hợp 4 changeset đã kiểm chứng trên OSMCha" width="420">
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

## 4. Pipeline QA/QC tự động & Mở rộng nút giao Võ Chí Công – Nguyễn Hoàng Tôn

Bên cạnh quy trình biên tập thủ công trên JOSM, dự án bổ sung pipeline tự động hóa kiểm lỗi bằng Python (`scripts/qa_overpass.py`), bộ rule SQL tương đương cho PostGIS (`scripts/postgis_qa_rules.sql`) và trực quan hóa không gian trên QGIS trong phạm vi bbox `(21.058, 105.792, 21.073, 105.812)` (bao trọn hành lang Võ Chí Công – Xuân La – Nguyễn Hoàng Tôn – Ngoại Giao Đoàn).

### Changeset #4 — Chuẩn hóa nút giao Võ Chí Công – Nguyễn Hoàng Tôn
- **Changeset:** [`#194063759`](https://www.openstreetmap.org/changeset/194063759) (`+2` tạo mới, `4` chỉnh sửa, `0` xóa)
- **Các lỗi đã xử lý theo khảo sát thực địa (hướng về Bưởi):**
  - Sửa lỗi phình mặt cắt `lanes=5` kèm `turn:lanes` 6 ô sai trên đoạn đường hỗn hợp 2 làn (`way/980632900`) và nhánh nối `trunk_link` (dữ liệu cũ sót lại sau đợt revert `#192499500`).
  - Gỡ mâu thuẫn thuộc tính `motorcar=no` / `maxspeed:motorcar=60` trên đoạn hỗn hợp `way/1448367792` (`highway=primary`) theo hiện trạng cho phép ô tô đi thẳng qua nút giao.
  - Bổ sung thẻ chỉ dẫn phân làn `turn:lanes=left|left;through|through|through` cho nhánh 4 làn ô tô riêng (`highway=trunk`).
  - Tạo bổ sung 2 quan hệ `type=restriction` (`restriction=no_left_turn`, `except=bicycle;motorcycle;mofa;moped;bus`) trên cả 2 nhánh song song (`primary` và `trunk`) để bịt triệt để *dual-branch routing leak*.

### Bảng đối chiếu QA Trước → Sau & Tinh chỉnh Rule (False-Positive Reduction)

| Chỉ số QA | Chạy lần đầu (Baseline) | Sau Changeset `#194063759` | Sau tinh chỉnh Rule (`construction`) |
| :--- | :---: | :---: | :---: |
| Số đoạn đường đang khai thác (`trunk`–`service`) | 943 | 943 | 943 |
| Quan hệ cấm rẽ (`Restrictions fetched`) | 18 | **20** | **20** |
| `high`: `TURN_LANES_COUNT_MISMATCH` | 1 | **0** | **0** |
| `high`: `ACCESS_SPEED_CONFLICT` | 1 | **0** | **0** |
| `warning`: `DANGLING_ENDPOINT` | 2 | 2 | **0** |
| `medium`: `MISSING_CORE_TAGS` | 98 | 98 | 98 |
| **Tổng cảnh báo (`Total QA issues`)** | **102** | **100** | **98** |

- **Xử lý cảnh báo giả (`DANGLING_ENDPOINT`):** Lần chạy đầu gắn cờ 2 đầu mút đường cấp `tertiary` (`way/1576520487`, `way/1576520614`). Kiểm tra thực tế cho thấy cả 2 đầu mút đều nối liền vào các đoạn đang thi công (`highway=construction`). Thay vì gắn sai thẻ `noexit=yes` lên OSM, `scripts/qa_overpass.py` được tinh chỉnh để tải bổ sung nhóm `construction`/`proposed` làm ngữ cảnh kiểm tra liên thông nút (`CONTEXT_HIGHWAYS`), giúp hạ cảnh báo giả từ `2 → 0` mà không làm sai lệch số lượng đường khai thác hay bộ đếm thiếu thẻ.

### Trực quan hóa kết quả QA trên QGIS

![Bản đồ tổng quan QA/QC trên QGIS](images/qgis_qa_overview.png)
*Chú giải: **Đường xanh dương** = 943 đoạn đường đang khai thác trong bbox; **Hình thoi đỏ** = 20 quan hệ cấm rẽ hợp lệ dọc trục Võ Chí Công và khu vực lân cận; **Chấm cam** = 98 điểm `MISSING_CORE_TAGS` mức `medium` (backlog bổ sung thuộc tính nền — sạch hoàn toàn lỗi `high` và `warning`).*

## 5. Nguồn dữ liệu & Công cụ

- **Biên tập & Kiểm lỗi thủ công:** JOSM (Map Paint Style: *Lane and road attributes*), JOSM Validator, OSMCha.
- **Tự động hóa QA/QC & Trực quan hóa:** Python 3 (`Overpass API`, `GeoPandas`, `Shapely`, `Pandas`), PostGIS SQL (`scripts/postgis_qa_rules.sql`), QGIS (`GeoPackage`).
- **Tham chiếu thực địa:** Ảnh thực địa Mapillary, ảnh vệ tinh Esri World Imagery, khảo sát thực địa các nút giao Võ Chí Công – Xuân La, Võ Chí Công – Nguyễn Hoàng Tôn và KĐT Ngoại Giao Đoàn.

---

## Tác giả

**Lê Văn Bền (Ben Le)** — GIS & Map Operations / OSM QA/QC<br>
GitHub: [@benle-rsgis](https://github.com/benle-rsgis) | OSM: [`LeVanBen_GIS`](https://www.openstreetmap.org/user/LeVanBen_GIS) | Email: `benle.rsgis@gmail.com`
