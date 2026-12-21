"""One-sided exact binomial upper bound for zero observed events."""
import math

def zero_event_upper_bound(n, confidence=0.95):
    if type(n) is not int or n <= 0:
        raise ValueError("n must be a positive integer")
    if not 0 < confidence < 1:
        raise ValueError("confidence must be between zero and one")
    return -math.expm1(math.log1p(-confidence)/n)
