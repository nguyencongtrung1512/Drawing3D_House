# Drawing3D_House

Mô hình 3D nhà 3 tầng có sân thượng, dựng từ bản vẽ tay.

## Cấu trúc

- `banvenhao.jfif` — bản vẽ đối chiếu
- `house3d/config.yaml` — số đo và tùy chọn
- `house3d/build.py` — dựng mô hình, xuất `.blend`, `.glb`, ảnh render
- `house3d/chi_tiet.py` — vật liệu, nội thất, lan can, ký hiệu mặt bằng
- `house3d/output/` — kết quả build
- `house3d/ban_giao/` — trang xem thử
- `house3d/chot_v1/` — snapshot chốt thiết kế v1 (2026-12-21)

## Dựng lại

Dùng Python trong `house3d/.venv` (không đưa `.venv` lên git):

```
.\house3d\.venv\Scripts\python.exe house3d\build.py
```

Bỏ render:

```
.\house3d\.venv\Scripts\python.exe house3d\build.py --no-render
```

Tổng diện tích sàn 3 tầng: 204,00 m².

## Xem thử trên Vercel

Trang tĩnh nằm tại `house3d/ban_giao/`. Khi import repo trên Vercel:

- Framework Preset: Other
- Root Directory: `./`
- Build Command: để trống
- Output Directory: để trống

Sau khi deploy, mở `/` sẽ chuyển tới trang xem thử.
