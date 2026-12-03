"""
Sinh dữ liệu: cho model làm N task x k lượt trong MathEnv, ghi MỌI lượt vào file .jsonl.

Không chấm ở đây: chấm + lọc nằm ở filter.py (để tách "sinh" và "chấm", ai cũng chấm lại được
từ file raw mà không cần chạy lại model).

Ví dụ:
  # chạy thử nhỏ để đo pass rate
  python generate.py --tasks 10 --k 3 --out data/pilot_raw.jsonl
  # chạy chính
  python generate.py --tasks 40 --k 4 --out data/raw.jsonl
  # bị ngắt giữa chừng -> chạy lại đúng lệnh đó, thêm --resume để bỏ qua lượt đã có
  python generate.py --tasks 40 --k 4 --out data/raw.jsonl --resume
"""

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import ollama

from env import MathEnv


def parse_args():
    p = argparse.ArgumentParser(description="Sinh dữ liệu từ MathEnv bằng model Ollama local.")
    p.add_argument("--model", default="qwen2.5:1.5b")
    p.add_argument("--tasks", type=int, default=40, help="số task N")
    p.add_argument("--k", type=int, default=4, help="số lượt mỗi task")
    p.add_argument("--seed-start", type=int, default=0, help="seed của task đầu tiên")
    p.add_argument("--temperature", type=float, default=0.8)
    p.add_argument("--max-tokens", type=int, default=512, help="giới hạn số token model sinh")
    p.add_argument("--min-ops", type=int, default=3)
    p.add_argument("--max-ops", type=int, default=5)
    p.add_argument("--max-num", type=int, default=99)
    p.add_argument("--out", default="data/raw.jsonl")
    p.add_argument("--resume", action="store_true", help="bỏ qua các (task, lượt) đã có trong --out")
    return p.parse_args()


def load_done(path: Path) -> set:
    done = set()
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                done.add((r["task_id"], r["attempt"]))
    return done


def main():
    args = parse_args()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    if out.exists() and not args.resume:
        sys.exit(f"{out} đã tồn tại. Thêm --resume để chạy tiếp, hoặc đổi --out / xoá file cũ.")
    done = load_done(out) if args.resume else set()

    env = MathEnv(min_ops=args.min_ops, max_ops=args.max_ops, max_num=args.max_num)

    # Ghi cấu hình để người khác chạy lại được
    config = {k: v for k, v in vars(args).items()}
    config["started_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    config["ollama_python"] = getattr(ollama, "__version__", "unknown")
    out.with_name(out.stem + "_config.json").write_text(
        json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")

    total = args.tasks * args.k
    n_new = n_err = 0
    t0 = time.time()

    with out.open("a", encoding="utf-8") as f:
        for seed in range(args.seed_start, args.seed_start + args.tasks):
            for attempt in range(args.k):
                obs = env.reset(seed)                      # task giống nhau cho mọi lượt
                if (obs["task_id"], attempt) in done:
                    continue

                gen_seed = seed * 1000 + attempt           # seed sinh của model: lượt khác nhau -> output khác nhau
                rec = {
                    "task_id": obs["task_id"], "seed": seed, "attempt": attempt,
                    "n_ops": env.state["n_ops"], "expr": env.state["expr"],
                    "answer": env.state["answer"],         # để filter.py chấm; model KHÔNG thấy
                    "model": args.model, "temperature": args.temperature, "gen_seed": gen_seed,
                    "prompt": obs["prompt"],
                }
                t1 = time.time()
                try:
                    resp = ollama.generate(
                        model=args.model,
                        prompt=obs["prompt"],
                        options={"temperature": args.temperature, "seed": gen_seed,
                                 "num_predict": args.max_tokens},
                    )
                    output = resp["response"]
                    rec["eval_tokens"] = resp.get("eval_count")
                    rec["error"] = None
                except Exception as e:                     # lỗi gọi model: vẫn ghi lại, không bỏ qua
                    output = None
                    rec["error"] = f"{type(e).__name__}: {e}"
                    n_err += 1

                env.step(output if output is not None else "")
                rec["output"] = output
                rec["latency_s"] = round(time.time() - t1, 2)
                rec["timestamp"] = datetime.now(timezone.utc).isoformat(timespec="seconds")

                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f.flush()                                  # Ctrl+C không làm mất lượt đã chạy
                n_new += 1

                done_now = len(done) + n_new
                print(f"[{done_now:>4}/{total}] {rec['task_id']} lượt {attempt}  "
                      f"{rec['latency_s']:>5.1f}s  {'LỖI ' + rec['error'] if rec['error'] else ''}",
                      flush=True)

    mins = (time.time() - t0) / 60
    print(f"\nXong: ghi thêm {n_new} lượt vào {out} ({n_err} lỗi gọi model) trong {mins:.1f} phút.")
    print(f"Tiếp theo: python filter.py --raw {out}")


if __name__ == "__main__":
    main()
