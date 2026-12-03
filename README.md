# LAB 19 · Dataset toán số học nhiều bước có verifier

Nhóm `Cao` · L3B · Phùng Văn Thanh Cao (2A202603741) · làm một mình. Đề bài gốc: [ASSIGNMENT.md](ASSIGNMENT.md).

## 1. Task và environment

Model nhận một biểu thức 3–5 phép tính (`+ - *`, số 2–99, 50% có một cặp ngoặc), ví dụ `99 - (55 - 7) - 35 - 67`,
giải từng bước, dòng cuối ghi `ANSWER: <số nguyên>`. Đáp án đúng do code tính, nên chấm hoàn toàn bằng code.
Task đáng làm vì model nhỏ tính sai ở phép nhân và thứ tự ưu tiên, **và** hay quên định dạng: lúc đúng lúc sai.

[`env.py`](env.py): `reset(seed)` sinh task deterministic · `ACTIONS = ["submit_text"]` · `step(output)` ghi output và kết thúc ·
`reference_solve()` tính đáp án bằng cây `ast` (không `eval`). Tự kiểm: `python env.py` → khớp Python trên 1000/1000 seed.

## 2. Verifier kiểm gì ([`verifier.py`](verifier.py))

Kiểm theo thứ tự, gặp lỗi đầu tiên thì FAIL kèm lý do:
`empty_output` → `too_long` (> 3000 ký tự) → `no_answer_line` → `multiple_answer_lines` (> 1 lần `ANSWER:`) →
`answer_not_last_line` → `bad_answer_format` (không phải đúng một số nguyên: `229.0`, `7,465`, `229 hoặc 230`, chữ) → `wrong_answer`.
Chấp nhận: chữ thường `answer:`, markdown `**ANSWER: 229**`, dấu trừ Unicode `−51`. Lọc thêm: bỏ output trùng nhau trong cùng task.

## 3. Tự thử lừa verifier ([`redteam.py`](redteam.py) → [`data/redteam_results.json`](data/redteam_results.json))

20 ca "model lười", chạy trên verifier ngây thơ đầu tiên (`str(answer) in output`) và verifier thật:

| | Chấm sai |
|---|---|
| Verifier ngây thơ | **13/20** ca |
| Verifier thật | **0/19** ca (không tính 1 ca giới hạn) |

Các ca lách được verifier ngây thơ và cách vá:
- `shotgun` (`ANSWER: 228 / 229 / 230`) → vá: chỉ cho **một** `ANSWER:`.
- `superstring` (`2290` chứa `229`), `sign_flip` (`-51` chứa `51`) → vá: parse **nguyên con số**, so bằng `int`.
- `right_then_wrong`, `number_spam`: đáp án đúng xuất hiện ở bước giữa → vá: chỉ đọc **dòng cuối**, giới hạn độ dài.
- `real_model_no_tag`: output thật của model ở lần test đầu, tính đúng 229 nhưng không ghi `ANSWER:` → verifier thật FAIL.
- Ngược lại, verifier ngây thơ **loại oan** `ANSWER: −51` (dấu trừ Unicode) → vá: chuẩn hoá `−` thành `-`.

**Chưa vá được:** ca `lucky_guess` (bước giải sai, `37*14 = 600`, nhưng đáp án cuối trúng) vẫn PASS, vì verifier chỉ kiểm đáp án cuối.

## 4. Số liệu ([`data/stats.json`](data/stats.json))

Model `qwen2.5:1.5b` (Ollama, local), temperature 0.8, `num_predict` 512, seed sinh `= seed×1000 + lượt`.
Chạy thử 10 task × 3 lượt: p = 12/30 = **0.40**, nằm trong khoảng 0.25–0.75 nên giữ nguyên cấu hình cho lần chạy chính.

| Chạy chính: 40 task (seed 0–39) × 4 lượt | |
|---|---|
| Số lượt sinh | **160** (0 lỗi gọi model) |
| PASS = **giữ** ([`kept.jsonl`](data/kept.jsonl)) | **47** (p = 0.294), trùng lặp: 0 |
| **Loại** ([`rejected.jsonl`](data/rejected.jsonl)) | **113** = `wrong_answer` 51 · `no_answer_line` 38 · `bad_answer_format` 16 · `answer_not_last_line` 5 · `multiple_answer_lines` 3 |
| Task toàn PASS / toàn FAIL / có cả hai | 0 / 14 / **26** (quan sát 0.65; công thức `1−pᵏ−(1−p)ᵏ` cho 0.74) |
| Pass rate theo số phép tính | 3 phép: 23/56 = 0.41 · 4 phép: 15/40 = 0.38 · 5 phép: 9/64 = 0.14 |
| Cặp PASS/FAIL cùng task (ghép DPO được) | 91 |

**Tính lại** (không gọi model, sha256 của `raw.jsonl` được in ra để đối chiếu):
```bash
pip install -r requirements.txt        # chỉ cần cho generate.py
python redteam.py                      # 20 ca thử lừa
python filter.py --raw data/raw.jsonl  # in ra đúng các số trên
python filter.py --raw data/pilot_raw.jsonl --prefix pilot_
# Sinh lại từ đầu (cần Ollama + qwen2.5:1.5b, ~20 phút): python generate.py --tasks 40 --k 4 --out data/raw_new.jsonl
```

## 5. Mẫu bị loại (đầy đủ hơn: [`data/rejected_samples.md`](data/rejected_samples.md))

| Task | Đáp án | Dòng cuối của model | Verifier |
|---|---|---|---|
| math-0000 lượt 3 | -51 | `Vậy, đáp án là: -54` | `no_answer_line` (vừa sai số vừa quên định dạng) |
| math-0003 lượt 1 | 4585 | `ANSWER: 4545` | `wrong_answer` (`77*71` tính thành 5427) |
| math-0001 lượt 2 | 129 | `Vậy, đáp án cuối cùng là: ANSWER: 129` | `bad_answer_format` (**số đúng**, sai định dạng) |
| math-0005 lượt 1 | 12932 | `Hãy để cho tôi biết nếu bạn cần thêm…` | `answer_not_last_line` |
| math-0007 lượt 2 | 2789 | `Vậy giải pháp cuối cùng là: ANSWER: 2789` | `multiple_answer_lines` (đã viết `ANSWER:` ở trên) |

## 6. Giới hạn và những gì còn thiếu

- **Verifier nghiêm nên loại cả số đúng:** 11/113 lượt bị loại có số sau `ANSWER:` cuối cùng là đúng, chỉ sai định dạng (`stats.json → rejected_but_number_correct`).
  Nếu chấm khoan dung, p là 58/160 = 0.36. Mình chọn giữ nghiêm vì làm đúng định dạng là một phần của task. Các lượt `no_answer_line` có số đúng trong câu văn thì **không đếm được**.
- **Phạm vi hẹp:** chỉ `+ - *` và số nguyên, không có chia, số thập phân hay đề dạng lời văn; prompt chỉ bằng tiếng Việt; chỉ một model với một temperature.
- **Cỡ mẫu nhỏ:** 40 task, nên các tỉ lệ theo số phép tính có sai số lớn. Chạy thử (p = 0.40) và chạy chính (p = 0.29) lệch nhau vì chạy thử chỉ có 6 lượt cho task 5 phép.
  Chạy thử dùng lại seed 0–9, tức là trùng task với chạy chính, nên **không** gộp hai bộ dữ liệu này.
- **Không phải 100% tái lập bit-by-bit:** Ollama có seed nhưng output vẫn có thể khác giữa máy và phiên bản. Vì vậy `raw.jsonl` được commit và mọi số liệu đều tính từ file đó.
- 14/40 task model chưa giải được lần nào. Ở mọi task, `reference_solve` đều ra đáp án, nên lỗi nằm ở model chứ không ở task.

## 7. Cấu trúc thư mục

`env.py` environment · `verifier.py` verifier · `redteam.py` thử lừa verifier · `generate.py` sinh dữ liệu · `filter.py` chấm, lọc, thống kê ·
`data/` gồm `raw.jsonl` (mọi lượt), `kept.jsonl`, `rejected.jsonl`, `stats.json`, `rejected_samples.md`, `redteam_results.json`, `pilot_*` (chạy thử).

**Có dùng AI** (Claude Code) để hỗ trợ giải thích và hỗ trợ trong quá trình làm. 
