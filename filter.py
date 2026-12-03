"""
Chấm + lọc + thống kê: đọc file raw do generate.py sinh, chấm từng lượt bằng verifier.py.

Quy tắc giữ:
  - verifier trả PASS
  - không trùng lặp: trong cùng một task, output giống hệt nhau (bỏ khoảng trắng thừa) chỉ giữ bản đầu
  - lượt lỗi gọi model (error != null) -> loại với lý do gen_error

Đầu ra (mặc định trong data/, có thể thêm --prefix, vd pilot_):
  kept.jsonl            các lượt được giữ (prompt + output, dùng được cho SFT)
  rejected.jsonl        các lượt bị loại, kèm reason_code + reason
  stats.json            mọi con số trong README đều lấy từ file này
  rejected_samples.md   1 mẫu bị loại cho mỗi lý do, để đọc nhanh

Chạy:  python filter.py --raw data/raw.jsonl
       python filter.py --raw data/pilot_raw.jsonl --prefix pilot_
Chạy lại bao nhiêu lần cũng ra cùng kết quả (không gọi model).
"""

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from verifier import verify

# Đọc "khoan dung": lấy số nguyên sau lần "ANSWER:" CUỐI CÙNG ở bất kỳ đâu.
# KHÔNG dùng để giữ/loại; chỉ để đếm bao nhiêu lượt bị loại vì định dạng dù con số đúng.
_LENIENT = re.compile(r"answer\s*[:：]\s*\**\s*([-−]?\d+)(?![\d.,])", re.IGNORECASE)


def lenient_correct(output, answer) -> bool:
    found = _LENIENT.findall(output or "")
    return bool(found) and int(found[-1].replace("−", "-")) == answer


def norm(text: str) -> str:
    return " ".join((text or "").split())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw.jsonl")
    ap.add_argument("--outdir", default="data")
    ap.add_argument("--prefix", default="")
    args = ap.parse_args()

    raw_path = Path(args.raw)
    raw_bytes = raw_path.read_bytes()
    records = [json.loads(l) for l in raw_bytes.decode("utf-8").splitlines() if l.strip()]

    kept, rejected = [], []
    seen = set()                                   # (task_id, output đã chuẩn hoá) đã giữ
    per_task = defaultdict(lambda: {"pass": 0, "fail": 0, "n_ops": None})

    for r in records:
        if r.get("error"):
            v = {"verdict": "FAIL", "reason_code": "gen_error", "reason": r["error"], "parsed": None}
        else:
            v = verify(r["output"], r["answer"])

        t = per_task[r["task_id"]]
        t["n_ops"] = r["n_ops"]
        t["pass" if v["verdict"] == "PASS" else "fail"] += 1

        row = {
            "task_id": r["task_id"], "seed": r["seed"], "attempt": r["attempt"],
            "n_ops": r["n_ops"], "expr": r["expr"], "answer": r["answer"],
            "model": r["model"], "temperature": r["temperature"], "gen_seed": r["gen_seed"],
            "prompt": r["prompt"], "output": r["output"],
            "verdict": v["verdict"], "reason_code": v["reason_code"], "reason": v["reason"],
            "parsed_answer": v["parsed"],
        }

        if v["verdict"] == "PASS":
            key = (r["task_id"], norm(r["output"]))
            if key in seen:
                row["verdict"], row["reason_code"] = "FAIL", "duplicate"
                row["reason"] = "PASS nhưng trùng output với một lượt đã giữ của cùng task."
                rejected.append(row)
            else:
                seen.add(key)
                kept.append(row)
        else:
            rejected.append(row)

    # ---------------- thống kê ----------------
    n = len(records)
    n_pass = sum(1 for r in kept) + sum(1 for r in rejected if r["reason_code"] == "duplicate")
    tasks = per_task.values()
    all_pass = sum(1 for t in tasks if t["fail"] == 0)
    all_fail = sum(1 for t in tasks if t["pass"] == 0)
    mixed = len(per_task) - all_pass - all_fail
    p = n_pass / n if n else 0.0
    k_counts = Counter(t["pass"] + t["fail"] for t in tasks)
    k = max(k_counts) if k_counts else 0

    by_ops = defaultdict(lambda: [0, 0])           # n_ops -> [pass, total]
    for t in tasks:
        by_ops[t["n_ops"]][0] += t["pass"]
        by_ops[t["n_ops"]][1] += t["pass"] + t["fail"]

    stats = {
        "raw_file": str(raw_path).replace("\\", "/"),
        "raw_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "model": sorted({r["model"] for r in records}),
        "temperature": sorted({r["temperature"] for r in records}),
        "n_runs": n,
        "n_tasks": len(per_task),
        "runs_per_task": dict(sorted(k_counts.items())),
        "n_pass": n_pass,
        "n_kept": len(kept),
        "n_rejected": len(rejected),
        "pass_rate": round(p, 4),
        "reject_reasons": dict(Counter(r["reason_code"] for r in rejected).most_common()),
        "tasks_all_pass": all_pass,
        "tasks_all_fail": all_fail,
        "tasks_mixed_pass_fail": mixed,
        "tasks_with_any_pass": len(per_task) - all_fail,
        "mixed_fraction_observed": round(mixed / len(per_task), 4) if per_task else 0,
        "mixed_fraction_expected_1-p^k-(1-p)^k": round(1 - p**k - (1 - p)**k, 4) if k else 0,
        "dpo_pairs_possible": sum(t["pass"] * t["fail"] for t in tasks),
        "rejected_but_number_correct": dict(Counter(
            r["reason_code"] for r in rejected
            if r["reason_code"] not in ("duplicate", "gen_error", "wrong_answer")
            and lenient_correct(r["output"], r["answer"])).most_common()),
        "pass_rate_by_n_ops": {str(o): {"pass": a, "runs": b, "rate": round(a / b, 3)}
                               for o, (a, b) in sorted(by_ops.items())},
    }

    # ---------------- ghi file ----------------
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)
    pre = args.prefix

    def dump_jsonl(name, rows):
        with (out / f"{pre}{name}").open("w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")

    dump_jsonl("kept.jsonl", kept)
    dump_jsonl("rejected.jsonl", rejected)
    (out / f"{pre}stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")

    # 1 mẫu bị loại cho mỗi lý do
    md = [f"# Mẫu bị loại ({stats['raw_file']})", "",
          "Mỗi lý do một mẫu (mẫu đầu tiên theo thứ tự trong file raw).", ""]
    shown = set()
    for row in rejected:
        if row["reason_code"] in shown:
            continue
        shown.add(row["reason_code"])
        tail = "\n".join((row["output"] or "").strip().splitlines()[-4:])
        md += [f"## `{row['reason_code']}` · {row['task_id']} lượt {row['attempt']}", "",
               f"- Biểu thức: `{row['expr']}` = **{row['answer']}**",
               f"- Verifier: {row['reason']}", "",
               "4 dòng cuối của output:", "", "```text", tail, "```", ""]
    (out / f"{pre}rejected_samples.md").write_text("\n".join(md), encoding="utf-8")

    # ---------------- in tóm tắt ----------------
    print(f"File raw            : {stats['raw_file']}  (sha256 {stats['raw_sha256'][:12]}…)")
    print(f"Số lượt sinh        : {n}  ({len(per_task)} task × {k} lượt)")
    print(f"PASS verifier       : {n_pass}  (pass rate {p:.3f})")
    print(f"Giữ                 : {len(kept)}")
    print(f"Loại                : {len(rejected)}")
    for code, c in stats["reject_reasons"].items():
        print(f"   - {code:<22}: {c}")
    print(f"Task toàn PASS      : {all_pass}")
    print(f"Task toàn FAIL      : {all_fail}")
    print(f"Task có cả PASS/FAIL: {mixed}  (quan sát {stats['mixed_fraction_observed']:.2f}, "
          f"lý thuyết 1-p^k-(1-p)^k = {stats['mixed_fraction_expected_1-p^k-(1-p)^k']:.2f})")
    print(f"Cặp DPO có thể ghép : {stats['dpo_pairs_possible']}")
    rb = stats["rejected_but_number_correct"]
    print(f"Bị loại vì định dạng nhưng số đúng: {sum(rb.values())}  {rb}")
    print("Pass rate theo số phép tính:")
    for o, s in stats["pass_rate_by_n_ops"].items():
        print(f"   {o} phép: {s['pass']}/{s['runs']} = {s['rate']:.2f}")
    print(f"\nĐã ghi: {pre}kept.jsonl, {pre}rejected.jsonl, {pre}stats.json, {pre}rejected_samples.md trong {out}/")


if __name__ == "__main__":
    main()
