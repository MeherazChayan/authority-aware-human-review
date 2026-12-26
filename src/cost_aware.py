import numpy as np
from .simulator import enforce

def allocate_cost_aware(observed, score, tie, max_reviews, weights, sensitivity, specificity, penalty):
    observed = np.asarray(observed, dtype=int)
    score = np.asarray(score, dtype=float)
    tie = np.asarray(tie, dtype=float)
    if not (observed.shape == score.shape == tie.shape and observed.ndim == 1):
        raise ValueError("shape mismatch")
    if not (0 <= max_reviews <= len(score) and penalty >= 0 and 0 <= sensitivity <= 1 and 0 <= specificity <= 1):
        raise ValueError("invalid parameters")
    if not (np.isin(observed, [0, 1, 2]).all() and np.isfinite(score).all() and ((score >= 0) & (score <= 1)).all() and np.isfinite(tie).all()):
        raise ValueError("invalid observations")
    mandatory = observed == 2
    w = np.asarray(weights)[observed]
    gain_optional = w * score * sensitivity - penalty * (1-score) * (1-specificity)
    gain_protected = penalty * (1-score) * specificity - w * score * (1-sensitivity)
    gain = np.where(mandatory, gain_protected, gain_optional)
    order = np.lexsort((tie, gain))[::-1]
    chosen = order[gain[order] > 0][:max_reviews]
    review = np.zeros(len(score), bool)
    review[chosen] = True
    return review, mandatory

def evaluate_cost_aware(data, max_reviews, weights, sensitivity, specificity, penalty):
    review, mandatory = allocate_cost_aware(data['observed'], data['score'], data['tie'], max_reviews, weights, sensitivity, specificity, penalty)
    approval = np.where(review, data['proxy_approve'].astype(int), -1)
    execute, veto, hold = enforce(review, mandatory, approval)
    return dict(review=review, mandatory=mandatory, approval=approval, execute=execute, veto=veto, hold=hold)
