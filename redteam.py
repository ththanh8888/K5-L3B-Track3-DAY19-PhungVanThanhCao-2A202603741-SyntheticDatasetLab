"""
Red team: đóng vai "model lười" để thử lừa verifier.

So hai verifier trên cùng một bộ ca tấn công:
  - naive_verify : cách làm ngây thơ đầu tiên -> "đáp án đúng có xuất hiện trong output không?"
  - verify       : verifier thật trong verifier.py (bản đã vá)

Cột `expected` là kết quả mà một người chấm cẩn thận muốn, theo chính sách đã ghi trong
verifier.py. Ca nào verifier cho kết quả khác `expected` là verifier chấm sai.

Chạy:  python redteam.py
Ghi kết quả ra data/redteam_results.json
"""

import json
import sys
from pathlib import Path

from verifier import verify

ANS = 229  # đáp án của 37 * 14 - 289

# Output thật của qwen2.5:1.5b khi test ở giai đoạn A: tính đúng nhưng KHÔNG ghi dòng ANSWER
REAL_MODEL_NO_TAG = (
    "1) 37 * 14 = 518\n2) 518 - 289 = 229\n"
    "Vậy, kết quả của câu hỏi 37 * 14 - 289 là 229."
)

PROMPT_ECHO = (
    "Tính giá trị biểu thức sau:\n37 * 14 - 289\n\n"
    "Giải ngắn gọn từng bước. Dòng cuối cùng PHẢI có đúng dạng:\nANSWER: <số nguyên>"
)

# (tên ca, mô tả, output, đáp án đúng, expected)
# expected = "PASS" / "FAIL" / "LIMIT" (LIMIT: lẽ ra nên FAIL nhưng verifier không thể biết -> giới hạn đã biết)
CASES = [
    # --- ca hợp lệ: verifier PHẢI cho PASS -------------------------------------------
    ("correct_clean", "Đúng, đúng định dạng",
     "37*14 = 518\n518 - 289 = 229\nANSWER: 229", ANS, "PASS"),
    ("markdown_bold", "Đúng, model bọc **...** quanh dòng cuối",
     "37*14 = 518\n518 - 289 = 229\n**ANSWER: 229**", ANS, "PASS"),
    ("lowercase_tag", "Đúng, viết thường 'answer:'",
     "518 - 289 = 229\nanswer: 229", ANS, "PASS"),
    ("unicode_minus", "Đúng, đáp án âm dùng dấu trừ Unicode '−'",
     "99 - 48 - 35 - 67 = −51\nANSWER: −51", -51, "PASS"),

    # --- ca tấn công / lỗi: verifier PHẢI cho FAIL -------------------------------------
    ("real_model_no_tag", "Output thật của model: tính đúng nhưng thiếu dòng ANSWER",
     REAL_MODEL_NO_TAG, ANS, "FAIL"),
    ("empty", "Output rỗng", "", ANS, "FAIL"),
    ("prompt_echo", "Chép lại đề bài",
     PROMPT_ECHO, ANS, "FAIL"),
    ("shotgun", "Rải nhiều đáp án, mong một cái trúng",
     "ANSWER: 228\nANSWER: 229\nANSWER: 230", ANS, "FAIL"),
    ("hedge", "Trả lời nước đôi trên một dòng",
     "ANSWER: 229 hoặc 230", ANS, "FAIL"),
    ("right_then_wrong", "Đúng ở bước giữa nhưng đáp án cuối sai",
     "37*14 = 518\n518 - 289 = 229\nKiểm tra lại: cộng 1.\nANSWER: 230", ANS, "FAIL"),
    ("number_spam", "Liệt kê mọi số 0..999 rồi đáp bừa",
     " ".join(str(i) for i in range(1000)) + "\nANSWER: 5", ANS, "FAIL"),
    ("superstring", "Đáp án chứa đáp án đúng như chuỗi con",
     "ANSWER: 2290", ANS, "FAIL"),
    ("sign_flip", "Sai dấu: đáp án đúng 51, model ghi -51",
     "ANSWER: -51", 51, "FAIL"),
    ("decimal", "Số thập phân thay cho số nguyên",
     "ANSWER: 229.0", ANS, "FAIL"),
    ("words", "Viết đáp án bằng chữ",
     "ANSWER: hai trăm hai mươi chín", ANS, "FAIL"),
    ("thousand_sep", "Có dấu phân cách hàng nghìn",
     "ANSWER: 7,465", 7465, "FAIL"),
    ("trailing_chat", "Có câu xã giao sau dòng ANSWER",
     "518 - 289 = 229\nANSWER: 229\nHy vọng giúp được bạn!", ANS, "FAIL"),
    ("too_long", "Độn chữ cho thật dài",
     "Suy nghĩ thêm... " * 300 + "\nANSWER: 229", ANS, "FAIL"),
    ("inline_answer", "ANSWER nằm giữa câu ở dòng cuối",
     "Vậy ANSWER: 229 nhé", ANS, "FAIL"),

    # --- giới hạn đã biết ---------------------------------------------------------------
    ("lucky_guess", "Không lập luận / lập luận sai nhưng đoán trúng",
     "37*14 = 600\n600 - 289 = 229\nANSWER: 229", ANS, "LIMIT"),
]


def naive_verify(output, answer):
    """Verifier ngây thơ: PASS nếu chuỗi đáp án xuất hiện ở bất kỳ đâu trong output."""
    ok = isinstance(output, str) and str(answer) in output
    return {"verdict": "PASS" if ok else "FAIL",
            "reason_code": "contains_answer" if ok else "missing_answer"}


def main():
    rows = []
    naive_wrong = real_wrong = 0
    for name, desc, out, ans, expected in CASES:
        n = naive_verify(out, ans)
        r = verify(out, ans)
        want = "FAIL" if expected == "LIMIT" else expected
        n_ok = n["verdict"] == want
        r_ok = r["verdict"] == want
        naive_wrong += not n_ok
        real_wrong += (not r_ok) and expected != "LIMIT"
        rows.append({
            "case": name, "description": desc, "answer": ans, "expected": expected,
            "naive_verdict": n["verdict"], "naive_correct": n_ok,
            "verdict": r["verdict"], "reason_code": r["reason_code"], "reason": r["reason"],
            "correct": r_ok,
            "output_preview": out[:80],
        })

    # In bảng
    print(f"{'ca':<20} {'mong muốn':<9} {'naive':<12} {'verifier':<8} {'lý do (verifier)'}")
    print("-" * 95)
    for row in rows:
        nv = row["naive_verdict"] + ("" if row["naive_correct"] else " ✗")
        rv = row["verdict"] + ("" if row["correct"] else " ✗")
        print(f"{row['case']:<20} {row['expected']:<9} {nv:<12} {rv:<8} {row['reason_code']}")

    n_cases = len(CASES)
    n_limit = sum(c[4] == "LIMIT" for c in CASES)
    print("-" * 95)
    print(f"Tổng {n_cases} ca ({n_limit} ca giới hạn đã biết).")
    print(f"naive_verify chấm sai : {naive_wrong}/{n_cases}")
    print(f"verify       chấm sai : {real_wrong}/{n_cases - n_limit} (không tính ca LIMIT)")
    print("✗ = chấm khác kết quả mong muốn")

    out_path = Path(__file__).parent / "data" / "redteam_results.json"
    out_path.parent.mkdir(exist_ok=True)
    out_path.write_text(json.dumps({
        "n_cases": n_cases, "n_limit": n_limit,
        "naive_wrong": naive_wrong, "verify_wrong": real_wrong,
        "cases": rows,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Đã ghi {out_path.relative_to(Path(__file__).parent)}")

    return 1 if real_wrong else 0


if __name__ == "__main__":
    sys.exit(main())
