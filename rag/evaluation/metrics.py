from deepeval.metrics import (AnswerRelevancyMetric, ContextualPrecisionMetric,
                              ContextualRecallMetric,
                              ContextualRelevancyMetric, FaithfulnessMetric)


def get_metrics():
    return [
        AnswerRelevancyMetric(
            threshold=0.7,
            include_reason=True,
        ),
        FaithfulnessMetric(
            threshold=0.7,
            include_reason=True,
        ),
        ContextualRelevancyMetric(
            threshold=0.7,
            include_reason=True,
        ),
        ContextualPrecisionMetric(
            threshold=0.7,
            include_reason=True,
        ),
        ContextualRecallMetric(
            threshold=0.7,
            include_reason=True,
        ),
    ]
