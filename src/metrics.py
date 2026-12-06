"""Small, pure functions used to score the pipeline. Each one is unit tested."""
import math

from text_processing import normalize


def fact_in_text(fact, text):
    return normalize(fact) in normalize(text)


def reciprocal_rank(is_relevant_flags):
    """1 / position of the first True (positions start at 1), or 0 when there is none."""
    for position, flag in enumerate(is_relevant_flags, start=1):
        if flag:
            return 1 / position
    return 0.0


def wilson_interval(successes, total, z=1.96):
    """95% interval for a proportion. Better than the normal formula when n is small."""
    if total == 0:
        return (0.0, 0.0)
    p = successes / total
    denominator = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / denominator
    margin = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return (max(0.0, centre - margin), min(1.0, centre + margin))


def balanced_accuracy(answered_when_answerable, total_answerable, abstained_when_not, total_not):
    """Average of 'answers the answerable' and 'refuses the unanswerable'."""
    answer_rate = answered_when_answerable / total_answerable if total_answerable else 0.0
    refuse_rate = abstained_when_not / total_not if total_not else 0.0
    return (answer_rate + refuse_rate) / 2


def auc(positive_scores, negative_scores):
    """Probability that a random positive scores higher than a random negative (ties count half)."""
    if not positive_scores or not negative_scores:
        return float("nan")
    wins = sum((p > n) + 0.5 * (p == n) for p in positive_scores for n in negative_scores)
    return wins / (len(positive_scores) * len(negative_scores))
