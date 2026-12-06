"""Westgard multirule QC evaluation (page 24). Pure functions, no database access."""
from decimal import Decimal

PASS, WARN, REJECT = 'PASS', 'WARN', 'REJECT'


def z_score(value, mean, sd):
    sd = Decimal(str(sd))
    if sd == 0:
        raise ValueError('Standard deviation cannot be zero.')
    return ((Decimal(str(value)) - Decimal(str(mean))) / sd).quantize(Decimal('0.01'))


def evaluate(z, previous):
    """z: current z-score. previous: earlier z-scores, newest first. Returns (status, text)."""
    z = Decimal(str(z))
    prev = [Decimal(str(p)) for p in previous]
    if abs(z) > 3:
        return REJECT, '1_3s violated (beyond 3 SD)'
    if prev and abs(z) > 2 and abs(prev[0]) > 2 and (z > 0) == (prev[0] > 0):
        return REJECT, '2_2s violated (two consecutive beyond 2 SD, same side)'
    if prev and ((z > 2 and prev[0] < -2) or (z < -2 and prev[0] > 2)):
        return REJECT, 'R_4s violated (range between consecutive results over 4 SD)'
    if len(prev) >= 3:
        last4 = [z] + prev[:3]
        if all(v > 1 for v in last4) or all(v < -1 for v in last4):
            return REJECT, '4_1s violated (four consecutive beyond 1 SD, same side)'
    if len(prev) >= 9:
        last10 = [z] + prev[:9]
        if all(v > 0 for v in last10) or all(v < 0 for v in last10):
            return REJECT, '10_x violated (ten consecutive on one side of the mean)'
    if abs(z) > 2:
        return WARN, '1_2s warning (beyond 2 SD), inspect before next run'
    return PASS, 'All rules passed'
