"""Measure top-1 retrieval against known facts in the synthetic handbook."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from rag_engine import extract_pages, retrieve, split_passages


ROOT = Path(__file__).resolve().parents[1]
QUESTIONS = [
    ("How long does a customer have to request a refund?", "14 calendar days"),
    ("How many days does standard delivery take in the Central region?", "three to five business days"),
    ("How long is the limited warranty for portable lights?", "12-month limited warranty"),
    ("What is the first response target for support?", "four business hours"),
    ("How long are support tickets retained?", "24 months"),
    ("What service level does inventory planning target?", "95 percent service level"),
    ("Who approves discounts above ten percent?", "commercial lead"),
    ("When should a safety complaint be escalated?", "immediately to the operations lead"),
]


def main() -> None:
    output_dir = ROOT / "outputs"
    output_dir.mkdir(parents=True, exist_ok=True)
    corpus = ROOT / "data" / "company_handbook.txt"
    pages = extract_pages(corpus.read_bytes(), corpus.name)
    passages = split_passages(pages, corpus.name)
    results = []
    for question, expected_phrase in QUESTIONS:
        best = retrieve(question, passages, top_k=1)[0]
        passage = best["passage"]
        results.append(
            {
                "question": question,
                "top1_similarity": best["score"],
                "top1_hit": expected_phrase.casefold() in passage.text.casefold(),
                "source_passage": passage.index,
            }
        )
    report = pd.DataFrame(results)
    report.to_csv(output_dir / "retrieval_benchmark.csv", index=False)
    hit_rate = report["top1_hit"].mean()

    figure, axis = plt.subplots(figsize=(10, 4.8))
    colors = ["#157347" if hit else "#b45309" for hit in report["top1_hit"]]
    positions = range(len(report))
    axis.bar(positions, report["top1_similarity"], color=colors)
    axis.set_xticks(list(positions), [f"Q{index + 1}" for index in positions])
    axis.set(title=f"Top-1 evidence retrieval: {hit_rate:.0%} benchmark hit rate", xlabel="Benchmark question", ylabel="TF-IDF cosine similarity")
    axis.spines[["top", "right"]].set_visible(False)
    figure.tight_layout()
    figure.savefig(output_dir / "retrieval_quality.png", dpi=180, bbox_inches="tight")
    plt.close(figure)
    print(f"Benchmark questions: {len(report)}; top-1 hit rate: {hit_rate:.1%}; mean similarity: {report['top1_similarity'].mean():.3f}.")


if __name__ == "__main__":
    main()
