"""Final-layer LoRA on a constrained yes/no language-model task."""
import argparse
import hashlib
import json
from pathlib import Path

import torch
from torch import nn
from safetensors.torch import save_file, load_file
from transformers import AutoModelForCausalLM, AutoTokenizer
from corpus import corpus, LABELS, LEVELS

TASKS = ["cross-site scripting", "SQL injection", "missing authorization"]
REV = "12fd25f77366fa6b3b4b768ec3050bf629380bac"


@torch.no_grad()
def cache(model, tok, task, rows):
    # At the final position only, capture input to down_proj and the residual
    # immediately before final RMSNorm. No earlier layer is updated.
    layer = model.model.layers[-1].mlp.down_proj
    norm = model.model.norm
    inputs, residuals = [], []
    hooks = [module.register_forward_pre_hook(
        lambda _, args, dest=dest: dest.append(args[0][:, -1].float().cpu().clone()))
        for module, dest in [(layer, inputs), (norm, residuals)]]
    try:
        for i in range(0, len(rows), 16):
            prompts = [f"Report: {r['text']}\nDoes this report confirm {task}? Answer yes or no.\nAnswer:"
                       for r in rows[i:i+16]]
            batch = tok(prompts, padding=True, return_tensors="pt").to(model.device)
            model.model(**batch, use_cache=False)
    finally:
        for hook in hooks:
            hook.remove()
    return torch.cat(inputs), torch.cat(residuals)


def metrics(y, pred):
    tp = int((y & pred).sum())
    fp = int((~y & pred).sum())
    fn = int((y & ~pred).sum())
    return dict(tp=tp, fp=fp, fn=fn, tn=len(y)-tp-fp-fn,
                f1=round(2*tp / max(1, 2*tp+fp+fn), 4))


def main(folder, out, reuse, device, balanced):
    if hashlib.sha256((folder / "model.safetensors").read_bytes()).hexdigest() != "5af571cbf074e6d21a03528d2330792e532ca608f24ac70a143f6b369968ab8c":
        raise ValueError("Unexpected SmolLM2 weights")
    torch.set_num_threads(4)
    out.mkdir(parents=True, exist_ok=True)
    tok = AutoTokenizer.from_pretrained(folder, local_files_only=True, padding_side="left")
    tok.pad_token = tok.eos_token
    ids = [tok.encode(t, add_special_tokens=False) for t in (" no", " yes")]
    assert all(len(t) == 1 for t in ids)
    model = AutoModelForCausalLM.from_pretrained(folder, local_files_only=True).eval().requires_grad_(False).to(device)
    norm = model.model.norm
    output = model.lm_head.weight[[t[0] for t in ids]].cpu()
    scale = norm.weight.cpu()
    rows = corpus()
    train, dev, test = [torch.tensor([r["split"] == s for r in rows]) for s in ("train", "dev", "test")]
    report = {"revision": REV, "specialists": {}}
    predictions = []
    for i, task in enumerate(TASKS):
        label = LABELS[i]
        torch.manual_seed(42+i)
        x, h = cache(model, tok, task, rows)
        y = torch.tensor([r["label"] == label for r in rows])
        a = nn.Parameter(torch.randn(8, x.size(1)) * .01)
        b = nn.Parameter(torch.zeros(h.size(1), 8))

        def logits(mask):
            z = h[mask] + (x[mask] @ a.T) @ b.T
            z = z * torch.rsqrt(z.square().mean(-1, keepdim=True) + norm.variance_epsilon)
            return (z * scale) @ output.T

        path = out / (label + ".safetensors")
        weights = torch.tensor([1., 3.]) if balanced else None
        if not reuse:
            opt = torch.optim.AdamW([a, b], lr=.003)
            best = float("inf")
            for step in range(1, 101):
                loss = nn.functional.cross_entropy(logits(train), y[train].long(), weight=weights)
                opt.zero_grad()
                loss.backward()
                opt.step()
                with torch.no_grad():
                    val = nn.functional.cross_entropy(logits(dev), y[dev].long(), weight=weights).item()
                    if val < best:
                        best = val
                        save_file({"A": a.detach(), "B": b.detach(), "step": torch.tensor(step)}, path,
                                  metadata={"revision": REV, "label": label, "target": "model.layers.29.mlp.down_proj"})
        saved = load_file(path)
        with torch.no_grad():
            b.zero_()
            base = logits(test).argmax(1).bool()
            a.copy_(saved["A"])
            b.copy_(saved["B"])
            pred = logits(test).argmax(1).bool()
        # Check cached computation against a real merged transformer forward pass.
        with torch.no_grad():
            layer = model.model.layers[-1].mlp.down_proj
            original = layer.weight.clone()
            layer.weight.add_((b @ a).to(device))
            check = [r for r in rows if r["split"] == "test"]
            _, merged = cache(model, tok, task, check)
            layer.weight.copy_(original)
            merged = merged * torch.rsqrt(merged.square().mean(-1, keepdim=True) + norm.variance_epsilon)
            assert torch.equal(((merged * scale) @ output.T).argmax(1).bool(), pred)
        predictions.append(pred)
        report["specialists"][label] = dict(step=int(saved["step"]), base=metrics(y[test], base),
                                             tuned=metrics(y[test], pred))
        print(label, report["specialists"][label], flush=True)
    results = []
    for row, votes in zip([r for r in rows if r["split"] == "test"], torch.stack(predictions, 1).tolist()):
        route = LABELS[votes.index(True)] if sum(votes) == 1 else "REVIEW"
        results.append(dict(id=row["family"], level=row["level"], expected=row["label"],
                            route=route, votes=votes, correct=route == row["label"] or
                            (row["label"] == "OTHER" and route == "REVIEW")))
    report["correct"] = {level: sum(r["correct"] for r in results if r["level"] == level) for level in LEVELS}
    report["cases"] = results
    (out / "benchmark.json").write_text(json.dumps(report, indent=2)+"\n")
    print(report["correct"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, default=Path("build/smol"))
    parser.add_argument("--out", type=Path, default=Path("build/tuned"))
    parser.add_argument("--device", default="cpu", choices=["cpu", "mps"])
    parser.add_argument("--reuse", action="store_true")
    parser.add_argument("--balanced", action="store_true")
    args = parser.parse_args()
    main(args.model, args.out, args.reuse, args.device, args.balanced)
