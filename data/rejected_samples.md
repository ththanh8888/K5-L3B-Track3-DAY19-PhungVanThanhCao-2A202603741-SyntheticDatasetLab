# Mẫu bị loại (data/raw.jsonl)

Mỗi lý do một mẫu (mẫu đầu tiên theo thứ tự trong file raw).

## `no_answer_line` · math-0000 lượt 3

- Biểu thức: `99 - (55 - 7) - 35 - 67` = **-51**
- Verifier: Không có dòng 'ANSWER: <số>'.

4 dòng cuối của output:

```text

Vậy, kết quả cuối cùng là: 48 - 35 - 67 = -54

Vậy, đáp án là: -54
```

## `bad_answer_format` · math-0001 lượt 2

- Biểu thức: `74 + (99 - 10) - 34` = **129**
- Verifier: Dòng ANSWER không phải một số nguyên: 'Vậy, đáp án cuối cùng là: ANSWER: 129'

4 dòng cuối của output:

```text

3. Kết quả cuối cùng là 129.

Vậy, đáp án cuối cùng là: ANSWER: 129
```

## `wrong_answer` · math-0003 lượt 1

- Biểu thức: `77 * 71 - 18 * 49` = **4585**
- Verifier: Sai đáp án: model=4545, đúng=4585.

4 dòng cuối của output:

```text
5427 - 882 = 4545

Vậy câu trả lời cuối cùng là:
ANSWER: 4545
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
