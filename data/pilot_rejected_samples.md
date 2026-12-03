# Mẫu bị loại (data/pilot_raw.jsonl)

Mỗi lý do một mẫu (mẫu đầu tiên theo thứ tự trong file raw).

## `bad_answer_format` · math-0001 lượt 2

- Biểu thức: `74 + (99 - 10) - 34` = **129**
- Verifier: Dòng ANSWER không phải một số nguyên: 'Vậy, đáp án cuối cùng là: ANSWER: 129'

4 dòng cuối của output:

```text

3. Kết quả cuối cùng là 129.

Vậy, đáp án cuối cùng là: ANSWER: 129
```

## `wrong_answer` · math-0002 lượt 0

- Biểu thức: `(13 * 12) * 48 - 23` = **7465**
- Verifier: Sai đáp án: model=7305, đúng=7465.

4 dòng cuối của output:

```text

Vậy, giá trị biểu thức là:

ANSWER: 7305
```

## `answer_not_last_line` · math-0005 lượt 1

- Biểu thức: `34 * (96 + 47) - 90 + 96 * 85` = **12932**
- Verifier: Dòng cuối không phải dòng ANSWER: 'Hãy để cho tôi biết nếu bạn cần thêm thông tin hoặc hướng dẫ'

4 dòng cuối của output:

```text

Vậy, kết quả cuối cùng của biểu thức là 3890.

Hãy để cho tôi biết nếu bạn cần thêm thông tin hoặc hướng dẫn về cách giải quyết các bài toán tương tự.
```

## `multiple_answer_lines` · math-0007 lượt 2

- Biểu thức: `21 * (52 + 85) - 8 * 11` = **2789**
- Verifier: Có 2 lần 'ANSWER:' (chỉ được 1).

4 dòng cuối của output:

```text
   Vậy:
   2877 - 88 = 2789

Vậy giải pháp cuối cùng là: ANSWER: 2789
```

## `no_answer_line` · math-0008 lượt 0

- Biểu thức: `49 * 50 + (18 + 26)` = **2494**
- Verifier: Không có dòng 'ANSWER: <số>'.

4 dòng cuối của output:

```text

Vậy, giá trị biểu thức (49 * 50) + (18 + 26) là 2504.

Đáp án: 2504
```
