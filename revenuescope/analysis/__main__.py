"""Reproduce descriptive reports from stored scores; no provider calls."""

import argparse
import csv
from pathlib import Path

from revenuescope.grading.io import read_jsonl, write_jsonl
from revenuescope.grading.scorer import ArtifactError, digest, stable_json, strict_loads
from .metrics import TASK_METRICS, aggregate, manifest_coverage


def plot(report, output_dir, label):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    groups = report["macro"]
    labels = [f"{row['model_id']}\n{row['condition']} ({row['environment_count']} env)" for row in groups]
    for name, metrics, ylabel in (
        ("scope-and-strict", ("exact_scope", "strict_success"), "Environment macro success"),
        ("transitions", ("changed_accuracy", "paired_exact", "paired_strict"), "Environment macro accuracy"),
        ("relationships", ("required_relationship_recall", "factual_relationship_precision"), "Environment macro diagnostic"),
        ("financial-error", ("gross_scope_error_cents",), "Mean gross scope error (USD)"),
        ("evidence", ("evidence_complete", "evidence_valid"), "Environment macro coverage/validity"),
    ):
        if not any(group["metrics"][metric]["mean"] is not None for group in groups for metric in metrics):
            continue
        figure, axis = plt.subplots(figsize=(max(7, len(groups) * 1.6), 4.5))
        width = 0.8 / len(metrics)
        for index, metric in enumerate(metrics):
            xs, values = [], []
            for n, group in enumerate(groups):
                value = group["metrics"][metric]["mean"]
                if value is not None:
                    xs.append(n - 0.4 + width / 2 + index * width)
                    values.append(value / 100 if metric.endswith("cents") else value)
            axis.bar(xs, values, width=width, label=metric)
        axis.set_xticks(range(len(groups)), labels)
        axis.set_ylabel(ylabel)
        axis.set_title(label)
        if name != "financial-error":
            axis.set_ylim(0, 1.08)
        axis.legend(fontsize=8)
        figure.tight_layout()
        figure.savefig(output_dir / f"{name}.png", dpi=160)
        plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scores", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--label", required=True, help="Explicit dataset/run label; mocks must say MOCK")
    parser.add_argument("--manifest", help="Optional analysis-only plan: batch_id, planned_cells, settings/provenance")
    parser.add_argument("--plots", action="store_true", help="Requires matplotlib in the analysis environment")
    args = parser.parse_args()
    try:
        scores = read_jsonl(args.scores)
        report = aggregate(scores)
        report["label"] = args.label
        report["score_artifact_hash"] = digest(scores)
        if args.manifest:
            manifest = strict_loads(Path(args.manifest).read_text(encoding="utf-8"))
            report["manifest"] = manifest
            report["coverage"] = manifest_coverage(scores, manifest)
        output_dir = Path(args.output_dir)
        if output_dir.exists():
            raise ArtifactError("Use a new output directory; derived reports are not overwritten")
        if args.plots:
            import matplotlib  # Verify dependency before creating output.
        output_dir.mkdir(parents=True)
        (output_dir / "report.json").write_text(stable_json(report) + "\n", encoding="utf-8")
        write_jsonl(output_dir / "transitions.jsonl", report["pairs"])
        failures = [{field: score[field] for field in (
            "run_id", "model_id", "condition", "environment_id", "task_id", "status", "expected_canonical_ids",
            "included_canonical_ids", "missing_ids", "extra_ids", "gross_scope_error_cents", "numerical_correct",
            "cited_evidence_ids", "retrieved_source_ids", "evidence_complete", "failure_tags",
        )} for score in scores if score["strict_success"] is False]
        write_jsonl(output_dir / "failure-examples.jsonl", failures)
        with (output_dir / "environment-metrics.csv").open("x", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["batch", "model", "condition", "environment", "metric", "mean", "n", "observed_total"])
            for env in report["environments"]:
                for metric in TASK_METRICS:
                    info = env["metrics"][metric]
                    writer.writerow([env["batch_id"], env["model_id"], env["condition"], env["environment_id"],
                                     metric, info["mean"], info["n"], info["total"]])
        if args.plots:
            plot(report, output_dir, args.label)
    except (ArtifactError, OSError, ValueError, KeyError, TypeError, ImportError) as exc:
        parser.exit(2, f"Analysis error: {exc}\n")
    print(f"Analyzed {len(scores)} observed rows -> {output_dir}")


if __name__ == "__main__":
    main()
