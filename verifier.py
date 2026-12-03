"""
Verifier: đọc output của model, trả PASS/FAIL kèm lý do. Chỉ dùng code, không dùng LLM.

Quy tắc (theo thứ tự kiểm, gặp lỗi đầu tiên thì dừng):
  1. empty_output          output rỗng / không phải chuỗi
  2. too_long              output dài hơn MAX_CHARS (chặn spam)
  3. no_answer_line        không có dòng "ANSWER:" nào
  4. multiple_answer_lines có từ 2 chữ "ANSWER:" trở lên (chặn rải nhiều đáp án)
  5. answer_not_last_line  dòng cuối (khác rỗng) không phải dòng ANSWER
  6. bad_answer_format     dòng ANSWER không phải đúng một số nguyên
                           (từ chối "229.0", "7,465", "229 hoặc 230", chữ viết...)
  7. wrong_answer          số nguyên đó khác đáp án đúng
  -> PASS

Chấp nhận (khoan dung, không phải gian lận):
  - chữ hoa/thường: "Answer: 229"
  - markdown bao quanh dòng cuối: "**ANSWER: 229**", "`ANSWER: 229`"
  - dấu trừ Unicode "−51" (U+2212) được đổi thành "-51"

Giới hạn đã biết: verifier CHỈ kiểm đáp án cuối, KHÔNG kiểm các bước lập luận.
Một output đoán đúng mà lập luận sai vẫn PASS (xem redteam.py, ca `lucky_guess`).
"""

import re

MAX_CHARS = 3000

# Đếm mọi lần xuất hiện "ANSWER:" (kể cả dấu hai chấm full-width)
_ANSWER_TAG = re.compile(r"answer\s*[:：]", re.IGNORECASE)
# Dòng cuối hợp lệ: ANSWER: <số nguyên có thể âm>
_FINAL_LINE = re.compile(r"^answer\s*[:：]\s*(-?\d+)$", re.IGNORECASE)

_MARKDOWN_WRAP = "*_`# \t"


def _clean_last_line(line: str) -> str:
    line = line.strip().strip(_MARKDOWN_WRAP).strip()
    return line.replace("−", "-")  # dấu trừ Unicode -> ASCII


def _result(verdict: str, reason_code: str, detail: str, parsed=None) -> dict:
    return {"verdict": verdict, "reason_code": reason_code, "reason": detail, "parsed": parsed}


def verify(output, answer: int) -> dict:
    """Chấm một output so với đáp án đúng. Trả dict {verdict, reason_code, reason, parsed}."""
    # 1. rỗng
    if not isinstance(output, str) or not output.strip():
        return _result("FAIL", "empty_output", "Output rỗng.")

    # 2. quá dài
    if len(output) > MAX_CHARS:
        return _result("FAIL", "too_long", f"Output dài {len(output)} ký tự > giới hạn {MAX_CHARS}.")

    # 3 + 4. đếm số dòng ANSWER
    n_tags = len(_ANSWER_TAG.findall(output))
    if n_tags == 0:
        return _result("FAIL", "no_answer_line", "Không có dòng 'ANSWER: <số>'.")
    if n_tags > 1:
        return _result("FAIL", "multiple_answer_lines",
                       f"Có {n_tags} lần 'ANSWER:' (chỉ được 1).")

    # 5. dòng ANSWER phải là dòng cuối cùng khác rỗng
    lines = [ln for ln in output.splitlines() if ln.strip()]
    last = _clean_last_line(lines[-1])
    if not _ANSWER_TAG.search(last):
        return _result("FAIL", "answer_not_last_line",
                       f"Dòng cuối không phải dòng ANSWER: {lines[-1].strip()[:60]!r}")

    # 6. đúng một số nguyên
    m = _FINAL_LINE.match(last)
    if not m:
        return _result("FAIL", "bad_answer_format",
                       f"Dòng ANSWER không phải một số nguyên: {last[:60]!r}")
    got = int(m.group(1))

    # 7. so đáp án
    if got != answer:
        return _result("FAIL", "wrong_answer", f"Sai đáp án: model={got}, đúng={answer}.", got)

    return _result("PASS", "ok", f"Đúng đáp án {answer}.", got)


def verify_state(state: dict) -> dict:
    """Tiện cho env: chấm state sau khi env.step(output)."""
    return verify(state.get("output"), state["answer"])


if __name__ == "__main__":
    # Ví dụ nhanh; bộ test đầy đủ ở redteam.py
    print(verify("37*14 = 518\n518 - 289 = 229\nANSWER: 229", 229))
    print(verify("Kết quả là 229.", 229))
