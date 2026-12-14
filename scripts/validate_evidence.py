#!/usr/bin/env python3
"""Validate a page outline against a paper fact inventory.

Checks (structural, deterministic):
  1. every page has page_no, title, claim and >=1 evidence entry;
  2. every Fig.N / Table N / Eq.N referenced on a page exists in the inventory;
  3. a result-type page must not lean on a `schematic` as its only figure;
  4. page count does not exceed --page-limit;
  5. page_no values are unique.

It does NOT certify scientific correctness: number/unit fidelity is checked by
the agent against fact_inventory key_results (see references/02-evidence-rules.md).

Usage:
  python validate_evidence.py --outline outline.json --inventory fact_inventory.json [--page-limit N]
"""
import argparse
import json
import re
import sys


def normalize(ref):
    return re.sub(r"\s+", " ", str(ref)).strip().lower()


NUM_RE = re.compile(r"\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")


def inventory_refs(inv):
    refs = set()
    for f in inv.get("figures_tables", []):
        r = f.get("ref")
        if r:
            refs.add(normalize(r))
    return refs


def number_set(text):
    """Return the set of numeric tokens (as canonical strings) in a text.

    Rough and mechanical: it catches grossly re-typed numbers (e.g. 12.3 vs 12.30
    is a miss, 12.3 vs 12.4 is a miss) but cannot judge semantic equivalence, so
    it reports warnings, not errors.
    """
    return set(NUM_RE.findall(text or ""))


def inventory_numbers(inv):
    nums = set()
    for k in inv.get("key_results", []):
        nums |= number_set(k.get("text", ""))
    for f in inv.get("figures_tables", []):
        nums |= number_set(f.get("caption", ""))
    return nums


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outline", required=True)
    ap.add_argument("--inventory", required=True)
    ap.add_argument("--page-limit", type=int)
    args = ap.parse_args()

    with open(args.outline, "r", encoding="utf-8-sig") as f:
        outline = json.load(f)
    with open(args.inventory, "r", encoding="utf-8-sig") as f:
        inv = json.load(f)

    refs = inventory_refs(inv)
    inv_nums = inventory_numbers(inv)
    errors, warnings = [], []
    pages = outline.get("pages", [])
    seen = set()
    result_layouts = {"content", "comparison", "conclusion"}

    if not pages:
        errors.append("outline has no pages")

    for p in pages:
        pn = p.get("page_no")
        if pn is None:
            errors.append("a page is missing page_no")
            continue
        if pn in seen:
            errors.append(f"duplicate page_no {pn}")
        seen.add(pn)
        for field in ("title", "claim"):
            if not p.get(field):
                errors.append(f"page {pn} missing '{field}'")
        if not p.get("evidence"):
            errors.append(f"page {pn} has no evidence entry")

        figs = p.get("figures", [])
        kinds = {f.get("kind") for f in figs}
        for f in figs:
            ref = f.get("ref", "")
            nref = normalize(ref)
            if nref and nref not in refs:
                errors.append(f"page {pn} references missing figure/table '{ref}'")
        # A schematic alone cannot carry a data result.
        if p.get("layout") in result_layouts and kinds and "schematic" in kinds and not (kinds & {"data", "table"}):
            warnings.append(f"page {pn} leans on schematic figure(s) without a data/table figure")

        # Numbers on the page absent from the paper inventory may have been
        # re-typed. Report as warnings; the agent must confirm by hand. Small
        # integers (likely page numbers / counts) and 4-digit years are skipped.
        page_text = " ".join([str(p.get(k, "")) for k in ("title", "claim")] + [str(b) for b in p.get("bullets", [])])
        for n in sorted(number_set(page_text)):
            if n in inv_nums:
                continue
            if "." in n or "e" in n.lower():
                warnings.append(f"page {pn} number '{n}' not in inventory; verify it against the paper")
            elif len(n) >= 3 and len(n) != 4:
                warnings.append(f"page {pn} number '{n}' not in inventory; verify it against the paper")

    if args.page_limit and len(pages) > args.page_limit:
        errors.append(f"page count {len(pages)} exceeds limit {args.page_limit}")

    print(f"outline: {len(pages)} pages, inventory refs: {len(refs)}")
    for w in warnings:
        print(f"  WARN: {w}")
    for e in errors:
        print(f"  ERROR: {e}")
    if errors:
        print("validate_evidence: FAILED")
        return 1
    print("validate_evidence: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
