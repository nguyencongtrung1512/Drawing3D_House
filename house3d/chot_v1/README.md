# Nhà 3 tầng — phiên bản v1

- **Phiên bản:** v1, chốt thiết kế
- **Ngày:** 2026-12-21
- **Nguồn đối chiếu:** `banvenhao.jfif`
- **Tổng diện tích sàn 3 tầng:** 204,00 m²

## Danh sách file

### `chot_v1/src/` (mã nguồn lúc chốt)

- `config.yaml` — số đo và cờ tùy chọn
- `build.py` — dựng mô hình, xuất `.blend`, `.glb`, ảnh render
- `chi_tiet.py` — vật liệu, nội thất, lan can, ký hiệu mặt bằng

### `chot_v1/output/` (snapshot `output/` sau kiểm tra `--no-render`, trước lần dựng đầy đủ)

- `house.blend`, `house.blend1`, `house.glb`
- `isometric.png`, `phoi_canh_mat_tien.png`
- `top_view.png`, `top_view_tang1.png`, `top_view_tang2.png`, `top_view_tang3.png`
- `cat_tang1.png`, `cat_tang2.png`, `cat_tang3.png`

### `chot_v1/ban_giao_truoc_dong_bo/` (sao lưu trang xem thử trước khi đồng bộ)

- `index.html`, `house.glb`, `img/`

### Kết quả dựng đầy đủ (sau chốt)

- `house3d/output/` — `.blend`, `.glb` và ảnh render mới
- `house3d/ban_giao/` — trang xem thử: `index.html`, `house.glb`, `img/`

## Số đo chính trong `config.yaml`

Đơn vị: mét. Không đổi số đo khi chốt v1.

| Mục | Giá trị |
|---|---|
| Chiều rộng nhà | 5,0 |
| Cao tầng (giả định) | 3,3 |
| Dày tường ngoài / trong | 0,2 / 0,1 |
| Dày sàn | 0,12 |
| Cao lan can | 1,1 |
| Nền cao hơn sân (giả định) | 0,3 |
| Cao tường rào | 1,2 |
| Sân trước trái / phải | 5,95 / 5,78 |
| Phòng khách | 4,0 |
| Bếp | 6,5 |
| Sân sau | 3,0 |
| Tổng nhà ghi trên bản vẽ | 10,5 |
| WC sau (sâu × rộng) | 2,5 × 1,5 |
| Bậc thềm | rộng 2,0, sâu 0,85 |
| Ô cạnh thang | 0,8 × 0,55 |
| Tầng 2: ban công | 1,5 |
| Tầng 2: PN1 / P.SHC / PN2 | 5,0 / 3,5 / 5,0 |
| Tầng 2: ô góc | 2,0 × 1,5 (`o_goc_la_wc: true`) |
| Tầng 3: PT / kho / PNd / giặt | 2,0 / 1,5 / 5,0 / 2,0 |
| Rộng PT+kho | 2,0 |
| Sảnh có mái | false |
| Cầu thang: rộng / dài vùng | 1,0 / 5,0 |
| Mặt bậc / số bậc dẫn / dài bậc dẫn / chiếu nghỉ | 0,28 / 3 / 0,7 / 1,1 |
| Nội thất, xe ô tô, lan can kính | true, true, true |

## Diện tích từng tầng

Đo theo mép ngoài và tim tường. Sân không tính vào sàn.

| Tầng | Sàn (m²) | Trong đó ngoài trời (m²) |
|---|---|---|
| Tầng 1 | 54,00 | 0,00 |
| Tầng 2 | 75,00 | 7,50 |
| Tầng 3 | 75,00 | 39,10 |
| **Tổng 3 tầng** | **204,00** | **46,60** |

Chi tiết:

- Tầng 1: PK 20,00; Bếp 24,25; WC 3,75; Cầu thang 6,00. Gara/sân trước 29,33; sân sau 13,50.
- Tầng 2: Ban công 7,50; PN1 25,00; P.SHC 16,00; PN2 17,50; WC 3,00; Cầu thang 6,00.
- Tầng 3: Sân thượng 30,10; Giặt 2,40; PT 4,00; Kho 3,00; Sảnh 9,00; PNd 20,50; Cầu thang 6,00.

## Cần xác nhận

1. Tầng 2 và 3 đua ra ngoài tầng 1, khoảng 2,5 m phía trước và 2 m phía sau. Cần kiểm tra kết cấu đỡ.
2. Cầu thang chiếu tới quá thấp, khoảng 0,26 m (nên từ 0,8 m trở lên). Cần đo lại vùng thang.
3. Sân trước có hai cạnh lệch nhau 0,17 m, mô hình dựng thành hình thang.
4. Ban công 1,5 m đặt ở mặt tiền tầng 2 (bản vẽ ghi "BC").
5. WC tầng 2 không có trên bản vẽ, đặt tạm ở ô 2 × 1,5 m.
6. Sảnh tầng 3 để không có mái theo mô tả, bản vẽ không ghi.
7. Kho tầng 3 bản vẽ ghi 1,5 m, mô hình dùng 1,5 m.
8. Cửa đi, cửa sổ, tường rào, bậc thềm là vị trí ước lượng, chưa có trên bản vẽ.
9. Chiều cao tầng 3,3 m, độ dày tường 0,2 m ngoài và 0,1 m trong, là giả định.
10. Ô nhỏ cạnh chân cầu thang (khoảng 0,8 × 0,55 m) chưa rõ công năng, đang dựng thành tủ thấp.
11. Vạch ngắn trong PT được giả định là bàn thờ.
12. Ô 2 × 1,5 m ở tầng 2 được giả định là WC.
13. Nền nhà cao hơn sân 0,3 m là giả định.
14. Nội thất, xe, cây, lan can kính là minh họa, không có trên bản vẽ.
15. Chiếu tới cầu thang chỉ 0,26 m, quá thấp, cần đo lại hoặc đổi phương án.

Cảnh báo lúc dựng (nguyên văn log):

- Sân trước: 2 cạnh lệch nhau 0.17m -> dựng thành hình thang (cần xác nhận)
- Tầng 2, 3 đua ra trước mặt tiền tầng 1 2.50m (cần xác nhận; cần kết cấu đỡ)
- Tầng 2, 3 đua ra sau tường bếp 2.00m (cần xác nhận)
- Chiếu tới cầu thang chỉ còn 0.26m (nên >= 0.8m) - kiểm tra tại công trường

## Cách dựng lại

Từ thư mục `z:\test 3d`:

```
.\house3d\.venv\Scripts\python.exe house3d\build.py
```

Kết quả ghi vào `house3d\output\`.
