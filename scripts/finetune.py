"""Fine-tune a small open model (MiniLM, 22M parameters) to answer the same reading questions, on CPU.

Runs in GitHub Actions (finetune.yml). Trains on data/train_lines.jsonl, which uses TRAIN wording only,
then labels every line of the 30 graded estimates (EVAL wording) and of 30 held-out estimates in
TRAIN wording, so the page can show how much of its score survives new phrasing.

Writes runs/small/eval_run1.jsonl (per-estimate flags and latency), runs/small/train_log.json.
"""

from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader
from transformers import AutoModelForSequenceClassification, AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from estimateqa.generate import line_text, make_estimate  # noqa: E402
from estimateqa.reference import JUDGMENT_LABELS  # noqa: E402

BASE = "sentence-transformers/all-MiniLM-L6-v2"
MAX_LEN, EPOCHS, BATCH, LR, OK_KEEP, SEED = 320, 10, 16, 8e-5, 1800, 13
OUT = ROOT / "runs" / "small"


def seed_all(s: int) -> None:
    random.seed(s), np.random.seed(s), torch.manual_seed(s)


def predict(model, tok, texts: list[str]) -> tuple[list[str], float]:
    model.eval()
    t0 = time.time()
    preds = []
    with torch.no_grad():
        for i in range(0, len(texts), 32):
            enc = tok(texts[i:i + 32], truncation=True, max_length=MAX_LEN, padding=True, return_tensors="pt")
            preds += model(**enc).logits.argmax(-1).tolist()
    return [JUDGMENT_LABELS[p] for p in preds], time.time() - t0


def label_estimates(model, tok, ests: list[dict]) -> list[dict]:
    out = []
    for est in ests:
        texts = [line_text(est, ln) for ln in est["lines"]]
        labels, secs = predict(model, tok, texts)
        flags = {str(ln["line"]): lab for ln, lab in zip(est["lines"], labels) if lab != "ok"}
        out.append({"id": est["id"], "proposal": {"flags": flags, "reasons": {}},
                    "usage": {"model": f"{BASE} fine-tuned", "latency_s": round(secs, 3), "cost_usd": 0.0}})
    return out


def main() -> None:
    seed_all(SEED)
    rows = [json.loads(x) for x in (ROOT / "data" / "train_lines.jsonl").read_text().splitlines()]
    ok = [r for r in rows if r["label"] == "ok"]
    other = [r for r in rows if r["label"] != "ok"]
    train = random.sample(ok, min(OK_KEEP, len(ok))) + other
    random.shuffle(train)

    tok = AutoTokenizer.from_pretrained(BASE)
    model = AutoModelForSequenceClassification.from_pretrained(BASE, num_labels=len(JUDGMENT_LABELS))
    lab_id = {lab: i for i, lab in enumerate(JUDGMENT_LABELS)}

    def collate(batch):
        enc = tok([b["text"] for b in batch], truncation=True, max_length=MAX_LEN, padding=True, return_tensors="pt")
        enc["labels"] = torch.tensor([lab_id[b["label"]] for b in batch])
        return enc

    loader = DataLoader(train, batch_size=BATCH, shuffle=True, collate_fn=collate)
    opt = torch.optim.AdamW(model.parameters(), lr=LR)
    steps = EPOCHS * len(loader)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: max(0.0, 1 - s / steps))
    t0 = time.time()
    losses = []
    model.train()
    for epoch in range(EPOCHS):
        total = 0.0
        for batch in loader:
            loss = model(**batch).loss
            loss.backward()
            opt.step(), sched.step(), opt.zero_grad()
            total += loss.item()
        losses.append(round(total / len(loader), 4))
        print(f"epoch {epoch + 1}: loss {losses[-1]}", flush=True)
    train_secs = time.time() - t0

    OUT.mkdir(parents=True, exist_ok=True)
    cases = [json.loads(x) for x in (ROOT / "data" / "eval_cases.jsonl").read_text().splitlines()]
    graded = [json.loads((ROOT / "data" / "estimates" / f"{c['id']}.json").read_text()) for c in cases]
    rec = label_estimates(model, tok, graded)
    (OUT / "eval_run1.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rec))

    # 30 held-out estimates in the wording it trained on, same plans as the graded set
    from make_cases import EVAL_PLANS  # noqa: E402

    hrng = random.Random(99)
    held = [make_estimate("train", f"HO-{i:02d}", hrng, plan) for i, plan in enumerate(EVAL_PLANS, 1)]
    hrec = label_estimates(model, tok, [h["estimate"] for h in held])
    (OUT / "heldout_train_wording.jsonl").write_text("".join(
        json.dumps({**r, "key": {str(n): k["label"] for n, k in h["key"].items()}}) + "\n" for r, h in zip(hrec, held)))

    n_lines = sum(len(e["lines"]) for e in graded)
    infer = sum(r["usage"]["latency_s"] for r in rec)
    log = {"base_model": BASE, "parameters": int(sum(p.numel() for p in model.parameters())),
           "train_examples": len(train), "label_counts": {lab: sum(1 for r in train if r["label"] == lab) for lab in JUDGMENT_LABELS},
           "epochs": EPOCHS, "batch": BATCH, "lr": LR, "max_len": MAX_LEN, "epoch_loss": losses,
           "train_minutes_cpu": round(train_secs / 60, 1), "eval_lines": n_lines,
           "ms_per_line_cpu": round(1000 * infer / n_lines, 1), "torch": torch.__version__}
    (OUT / "train_log.json").write_text(json.dumps(log, indent=2) + "\n")
    print(json.dumps(log, indent=2))


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "scripts"))
    main()
