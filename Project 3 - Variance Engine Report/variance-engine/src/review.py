"""Human review gate: write the queue, read analyst decisions, produce the final approved commentary."""
import csv

FIELDS = ["id", "line_item", "effect", "amount", "draft", "source", "grounded", "decision", "edited_text", "reviewer_note"]


def write_queue(items, path):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        for it in items:
            w.writerow(dict(id=it["fact"]["id"], line_item=it["fact"]["line_item"], effect=it["fact"]["effect"],
                            amount=round(it["driver"]["amount"]), draft=it["gen"]["text"], source=it["gen"]["source"],
                            grounded=it["gen"]["grounded"], decision="pending", edited_text="", reviewer_note=""))


def finalize(path):
    """decision in {approve, edit, reject, pending}. Only approve and edit are published."""
    out, skipped = [], []
    with open(path) as fh:
        for r in csv.DictReader(fh):
            d = r["decision"].strip().lower()
            if d == "approve":
                out.append((r["id"], r["line_item"], r["draft"]))
            elif d == "edit" and r["edited_text"].strip():
                out.append((r["id"], r["line_item"], r["edited_text"].strip()))
            else:
                skipped.append((r["id"], d or "pending"))
    return out, skipped
