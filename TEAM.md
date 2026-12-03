# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm (`TenNhom`, không dấu, không khoảng trắng): Cao
- Lớp: `L3B`
- Nơi nộp (repo, notebook hoặc thư mục; hình thức tự do, miễn người khác mở ra và hiểu được): https://github.com/ththanh8888/K5-L3B-Track3-DAY19-PhungVanThanhCao-2A202603741-SyntheticDatasetLab
- Task nhóm chọn: Toán số học nhiều bước (3–5 phép tính `+ - *`, có ngoặc), đáp án là số nguyên; verifier so đáp án bằng code

## Thành viên

Họ tên đầy đủ và MSSV của mọi thành viên. Nhóm một người chỉ điền dòng 1; nhóm hai người để trống dòng 3.

Vai do nhóm tự chia theo hai phần của lab:

- **Environment:** task, `reset` / action / `step`, chỗ model làm việc.
- **Verifier:** code trả PASS hoặc FAIL kèm lý do, và một ca đã thử lừa verifier (kết quả, và cách vá nếu lách được).
- **Dataset và README:** số lượt sinh, số giữ, vài mẫu bị loại kèm lý do, giới hạn còn thiếu.

| STT | Họ và tên | MSSV | Vai |
| --: | --------- | ---- | --- |
|   1 | Phùng Văn Thanh Cao | 2A202603741 | Cả 3 vai (làm một mình): Environment (`env.py`), Verifier (`verifier.py`, `redteam.py`), Dataset và README (`generate.py`, `filter.py`, `data/`, `README.md`) |


## Cá nhân

Mỗi thành viên tự viết một mục bên dưới (chép mẫu, đổi tiêu đề thành họ tên không dấu và MSSV, ví dụ `## NguyenVanAn-20241234`).

## PhungVanThanhCao-2A202603741

### Phần việc phụ trách

Làm một mình nên phụ trách cả hai phần:
- Phần 1 (environment, verifier): `env.py`, `verifier.py`, `redteam.py`
- Phần 2 (sinh, chấm, lọc): `generate.py`, `filter.py`, `data/`, `README.md`

### Đóng góp cụ thể

- **Task:** tính biểu thức 3–5 phép tính `+ - *` (số 2–99, có thể có ngoặc), trả lời dòng cuối `ANSWER: <số nguyên>`. `reset(seed)` cho kết quả deterministic, đáp án do `reference_solve` tính bằng `ast` (khớp 1000/1000 seed).
- **Verifier kiểm:** output không rỗng, không quá 3000 ký tự, có đúng một `ANSWER:`, dòng đó nằm cuối, là một số nguyên, và bằng đáp án. Mỗi FAIL có `reason_code` và lý do.
- **Ca đã thử lừa:** 20 ca trong `redteam.py`. Verifier ngây thơ (`str(answer) in output`) bị lừa 13/20, ví dụ `ANSWER: 228 / 229 / 230` (shotgun) hay `ANSWER: 2290` (chứa `229`). Cách vá: chỉ cho một `ANSWER:`, chỉ đọc dòng cuối, so bằng `int`. Verifier thật chấm sai 0/19. Còn một ca chưa vá: `lucky_guess` (bước giải sai nhưng đáp án cuối trúng) vẫn PASS.
- **Dataset:** chạy thử 10×3 được p = 0.40, nên giữ nguyên cấu hình. Chạy chính 40 task × 4 lượt = **160 lượt sinh, 47 giữ, 113 loại**. Lý do loại: `wrong_answer` 51, `no_answer_line` 38, `bad_answer_format` 16, `answer_not_last_line` 5, `multiple_answer_lines` 3. Trong 113 lượt bị loại có 11 lượt có số đúng nhưng sai định dạng, đã ghi trong README.
**Có dùng AI** (Claude Code) để hỗ trợ giải thích và hỗ trợ trong quá trình làm. 
### Bằng chứng

- Commit: `36f60cf` (setup + environment), `00164a1` (verifier + red team), `733dad4` (sinh + lọc dữ liệu).
- File: [`data/raw.jsonl`](data/raw.jsonl) (160 lượt), [`data/stats.json`](data/stats.json), [`data/redteam_results.json`](data/redteam_results.json).
- Tính lại (không cần gọi model):
  ```bash
  python redteam.py                      # naive sai 13/20, verifier sai 0/19
  python filter.py --raw data/raw.jsonl  # 160 sinh, 47 giữ, 113 loại
  ```

