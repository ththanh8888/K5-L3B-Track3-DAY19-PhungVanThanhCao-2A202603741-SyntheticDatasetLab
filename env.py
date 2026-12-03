"""
Environment: bài toán số học nhiều bước có đáp án là số nguyên.

Bốn phần của một environment:
  reset(seed)   -> tạo task + state đầu. Cùng seed -> cùng task (deterministic).
  actions       -> model chỉ có 1 hành động: nộp một đoạn text trả lời.
  step(output)  -> ghi output vào state, kết thúc episode.
  verify(state) -> nằm ở verifier.py (tách riêng để red team độc lập).

Độ khó chỉnh bằng n_ops (số phép tính) và max_num (độ lớn các số).
"""

import ast
import operator
import random

PROMPT_TEMPLATE = (
    "Tính giá trị biểu thức sau (theo thứ tự ưu tiên phép tính thông thường):\n"
    "{expr}\n\n"
    "Giải ngắn gọn từng bước. Dòng cuối cùng PHẢI có đúng dạng:\n"
    "ANSWER: <số nguyên>"
)

OPS = ["+", "-", "*"]


# ---------------------------------------------------------------------------
# Lời giải tham chiếu: tự tính đáp án bằng cây cú pháp (không dùng eval).
# ---------------------------------------------------------------------------
_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
}


def reference_solve(expr: str) -> int:
    """Tính biểu thức chỉ gồm số nguyên, + - * và ngoặc. Lỗi nếu có thứ khác."""

    def _eval(node):
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, int):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
            return _BIN_OPS[type(node.op)](_eval(node.left), _eval(node.right))
        raise ValueError(f"Biểu thức chứa thành phần không hợp lệ: {ast.dump(node)}")

    return _eval(ast.parse(expr, mode="eval"))


# ---------------------------------------------------------------------------
# Sinh biểu thức
# ---------------------------------------------------------------------------
def _make_expr(rng: random.Random, n_ops: int, max_num: int) -> str:
    """Sinh biểu thức có n_ops phép tính, đôi khi có một cặp ngoặc."""
    nums = [rng.randint(2, max_num) for _ in range(n_ops + 1)]
    ops = [rng.choice(OPS) for _ in range(n_ops)]
    # Giới hạn số phép nhân để đáp án không quá lớn
    while ops.count("*") > 2:
        ops[ops.index("*")] = rng.choice(["+", "-"])

    tokens = [str(nums[0])]
    for op, n in zip(ops, nums[1:]):
        tokens += [op, str(n)]

    # 50%: bọc ngoặc quanh một phép tính con (vd "(12 + 7)") để thử thứ tự ưu tiên
    if n_ops >= 2 and rng.random() < 0.5:
        i = rng.randrange(n_ops)          # bọc nums[i] op nums[i+1]
        a, b = 2 * i, 2 * i + 2
        tokens[a] = "(" + tokens[a]
        tokens[b] = tokens[b] + ")"

    return " ".join(tokens)


# ---------------------------------------------------------------------------
# Environment
# ---------------------------------------------------------------------------
class MathEnv:
    ACTIONS = ["submit_text"]  # model chỉ được nộp một đoạn trả lời

    def __init__(self, min_ops: int = 3, max_ops: int = 5, max_num: int = 99):
        self.min_ops = min_ops
        self.max_ops = max_ops
        self.max_num = max_num
        self.state = None

    def reset(self, seed: int) -> dict:
        rng = random.Random(seed)
        n_ops = rng.randint(self.min_ops, self.max_ops)
        expr = _make_expr(rng, n_ops, self.max_num)
        self.state = {
            "task_id": f"math-{seed:04d}",
            "seed": seed,
            "n_ops": n_ops,
            "expr": expr,
            "prompt": PROMPT_TEMPLATE.format(expr=expr),
            "answer": reference_solve(expr),   # ẩn với model, chỉ verifier dùng
            "output": None,
            "done": False,
        }
        return self.observation()

    def observation(self) -> dict:
        """Những gì model được thấy: KHÔNG có đáp án."""
        return {"task_id": self.state["task_id"], "prompt": self.state["prompt"]}

    def step(self, output: str) -> dict:
        if self.state is None:
            raise RuntimeError("Gọi reset(seed) trước step().")
        if self.state["done"]:
            raise RuntimeError("Episode đã kết thúc, gọi reset(seed) để làm task mới.")
        self.state["output"] = output if isinstance(output, str) else str(output)
        self.state["done"] = True
        return self.state


# ---------------------------------------------------------------------------
# Tự kiểm: chạy `python env.py`
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    env = MathEnv()

    # 1) Deterministic: cùng seed -> cùng task
    a = env.reset(7)["prompt"]
    b = env.reset(7)["prompt"]
    assert a == b, "reset(seed) không deterministic!"

    # 2) Lời giải tham chiếu khớp với Python trên 1000 seed
    for s in range(1000):
        env.reset(s)
        expr = env.state["expr"]
        assert reference_solve(expr) == eval(expr, {"__builtins__": {}}), expr  # chỉ eval chuỗi do ta tự sinh

    # 3) In vài task mẫu
    for s in range(5):
        env.reset(s)
        print(f"{env.state['task_id']}  n_ops={env.state['n_ops']}  "
              f"{env.state['expr']:<35} = {env.state['answer']}")
    print("\nOK: deterministic + reference_solve khớp 1000/1000 seed.")
