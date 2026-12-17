import asyncio
import json
from pathlib import Path

from deepeval import evaluate
from deepeval.metrics import (AnswerRelevancyMetric, ContextualPrecisionMetric,
                              ContextualRecallMetric,
                              ContextualRelevancyMetric, FaithfulnessMetric)
from deepeval.test_case import LLMTestCase

from rag.naive.pipeline import NaiveRAGPipeline


def get_metrics():
    return [
        AnswerRelevancyMetric(threshold=0.7),
        FaithfulnessMetric(threshold=0.7),
        ContextualRelevancyMetric(threshold=0.7),
        ContextualPrecisionMetric(threshold=0.7),
        ContextualRecallMetric(threshold=0.7),
    ]


DATASET_PATH = Path(__file__).parent / "goldens" / "dataset.json"


async def run_evaluation():

    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        dataset = json.load(file)

    pipeline = NaiveRAGPipeline()

    test_cases = []

    for golden_case in dataset:
        question = golden_case["input"]
        expected_output = golden_case["expected_output"]

        evaluation_data = {}

        answer_parts = []

        # Invoke existing generate() method
        async for token, metadata in pipeline.generate(
            query=question,
            config={
                "configurable": {
                    "thread_id": f"eval-{len(test_cases)}",
                    "user_id": "evaluation",
                }
            },
        ):
            if isinstance(token.content, str):
                answer_parts.append(token.content)

        actual_output = "".join(answer_parts)

        test_cases.append(
            LLMTestCase(
                input=question,
                actual_output=actual_output,
                expected_output=expected_output,
                evaluation_data=evaluation_data,
            )
        )

    evaluate(
        test_cases=test_cases,
        metrics=get_metrics(),
    )


if __name__ == "__main__":
    asyncio.run(run_evaluation())
