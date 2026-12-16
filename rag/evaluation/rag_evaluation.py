
import asyncio
import json
from pathlib import Path

from deepeval import evaluate
from deepeval.test_case import LLMTestCase

from rag.evaluation.rag_adapter import RAGAdapter
from rag.evaluation.metrics import get_metrics


BASE_DIR = Path(__file__).resolve().parent
GOLDEN_SET_PATH = BASE_DIR / "goldens" / "dataset.json"

RESULTS_DIR = BASE_DIR / "results"
RESULT_PATH = RESULTS_DIR / "result.json"


def load_golden_dataset() -> list[dict]:
    """Load the golden dataset."""

    with GOLDEN_SET_PATH.open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    if not isinstance(dataset, list):
        raise ValueError("Golden dataset must be a JSON list.")

    required_fields = {"input", "expected_output", "context"}

    for index, record in enumerate(dataset):
        missing = required_fields - record.keys()

        if missing:
            raise ValueError(
                f"Golden record {index} is missing fields: {missing}"
            )

    return dataset


def save_results(results: list[dict]) -> None:
    """Save evaluation results to JSON."""

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    with RESULT_PATH.open("w", encoding="utf-8") as file:
        json.dump(results, file, indent=4, ensure_ascii=False)


async def build_test_cases() -> list[LLMTestCase]:
    """Execute RAG and collect results."""

    golden_dataset = load_golden_dataset()
    adapter = RAGAdapter()

    test_cases = []
    saved_results = []

    for index, golden in enumerate(golden_dataset, start=1):
        query = golden["input"]

        print(f"\nEvaluating {index}/{len(golden_dataset)}")
        print(f"Question: {query}")

        try:
            result = await adapter.evaluate_query(query)

            actual_output = result["actual_output"]
            retrieval_context = result["retrieval_context"]

            if not actual_output:
                raise RuntimeError("No answer generated.")

            test_case = LLMTestCase(
                input=query,
                actual_output=actual_output,
                expected_output=golden["expected_output"],
                context=golden["context"],
                retrieval_context=retrieval_context,
            )

            test_cases.append(test_case)

            saved_results.append({
                "test_case_id": index,
                "input": query,
                "actual_output": actual_output,
                "expected_output": golden["expected_output"],
                "context": golden["context"],
                "retrieval_context": retrieval_context,
                "source_file": golden.get("source_file"),
                "status": "success",
            })

            print(f"Retrieved chunks: {len(retrieval_context)}")
            print(f"Generated answer: {actual_output[:300]}")

        except Exception as exc:
            print(f"Test case failed: {exc}")

            saved_results.append({
                "test_case_id": index,
                "input": query,
                "expected_output": golden["expected_output"],
                "context": golden["context"],
                "source_file": golden.get("source_file"),
                "status": "failed",
                "error": str(exc),
            })

        finally:
            # Save progress after every test case.
            save_results(saved_results)

    return test_cases


async def run_evaluation():
    """Run DeepEval and save metric scores in result.json."""

    test_cases = await build_test_cases()

    if not test_cases:
        raise RuntimeError("No successful test cases to evaluate.")

    # Load existing RAG results.
    with RESULT_PATH.open("r", encoding="utf-8") as file:
        saved_results = json.load(file)

    successful_records = [
        record for record in saved_results
        if record["status"] == "success"
    ]

    metrics = get_metrics()

    overall_scores = {
        metric.__class__.__name__: []
        for metric in metrics
    }

    print("\nStarting DeepEval metrics...")

    for index, (test_case, record) in enumerate(
        zip(test_cases, successful_records), start=1
    ):
        print(f"\nEvaluating metrics: {index}/{len(test_cases)}")

        record["metrics"] = {}

        for metric in metrics:
            metric_name = metric.__class__.__name__

            try:
                metric.measure(test_case)

                score = metric.score
                threshold = metric.threshold
                success = metric.is_successful()

                record["metrics"][metric_name] = {
                    "score": score,
                    "threshold": threshold,
                    "success": success,
                    "reason": metric.reason,
                }

                if score is not None:
                    overall_scores[metric_name].append(score)

                print(f"{metric_name}: {score}")

            except Exception as exc:
                record["metrics"][metric_name] = {
                    "error": str(exc)
                }

        # Save progress after each test case.
        save_results(saved_results)

    # Calculate average metric scores.
    overall_metrics = {}

    for metric_name, scores in overall_scores.items():
        overall_metrics[metric_name] = {
            "average_score": (
                sum(scores) / len(scores) if scores else None
            ),
            "evaluated_test_cases": len(scores),
        }

    final_results = {
        "total_test_cases": len(saved_results),
        "successful_test_cases": len(successful_records),
        "overall_metrics": overall_metrics,
        "test_cases": saved_results,
    }

    save_results(final_results)

    print("\nOverall metrics:")

    for name, result in overall_metrics.items():
        print(f"{name}: {result['average_score']}")

    print(f"\nResults saved to: {RESULT_PATH}")


if __name__ == "__main__":
    asyncio.run(run_evaluation())
