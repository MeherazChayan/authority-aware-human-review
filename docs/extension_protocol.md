# Journal extension: missed-deadline cost and review load

Protocol written before execution of the extension. It is an internal design document, not external preregistration. This extends the existing synthetic workload while preserving the original studies.

## Questions
1. For a fixed quota of protected reviews, can low-risk-first be justified without simulation? Derive an exchange argument assuming calibrated probabilities, constant severity weight within the protected class, common reviewer accuracy, and identical review cost.
2. Does a cost-aware allocation rule provide a useful loss/completion trade-off under a review deadline? Compare the existing Risk-ranked, Mandatory random, Bounded, and Release-aware rules against a decision-theoretic alternative.

## Design
Use 40 new seed indices (3001 through 3040). Retain all five operating conditions and all five domain profiles of the original configuration. Multiply the odds of a critical proposal by 0.5, 1, or 2 within each profile, preserving the relative probabilities of the other two classes. Generate batches of 1,000, 2,000, or 4,000 proposals (200, 400, or 800 per domain) and keep the per-batch review capacity at 400 proposals. Reuse the same draw for all compared policies, conditions permitting the same generator random streams. All outcomes remain synthetic.

Every action either executes, is held at the deadline, or is vetoed. Evaluate cost J = (100/N) [weighted unsafe executions + lambda * number of true safe proposals not executed]. The second term is a stylised missed-deadline/noncompletion penalty, not measured waiting duration or economic cost. Lambda is in {0.5, 2, 5}. Treat a safe veto and safe hold equally in this primary cost measure, while reporting them separately. Do not interpret these values as empirical.

Under the observed consequence class, the cost-aware policy estimates a marginal expected reduction in J when reviewing a proposal. For an optional action, the gain is w*s*u - lambda*(1-s)*(1-t); for a mandatory action, it is lambda*(1-s)*t - w*s*(1-u). Here u is the assumed reviewer sensitivity and t is specificity, w the observed class weight, s the estimated unsafe probability. It selects up to 400 positive-gain proposals, prioritised by descending gain, with a fixed outcome-independent tie key. No mandatory action can execute without approval. Original policies may use all 400 slots; cost-aware is allowed to leave slots idle. It is not required to prioritise mandatory proposals over optional ones. Review cost is equal across actions. Evaluate all metrics against true outcomes and weights, not estimated ones.

## Reporting
Primary comparison: nominal regime, 2,000 proposals, original critical mix, lambda=2, cost-aware versus Release-aware. Report paired differences in cost, weighted unsafe loss and safe completion over 40 seeds with descriptive 95% t intervals; interpret the trade-off even if total cost falls while safety or completion worsens. Report per-condition averages across all 45 regime/loading/mix combinations for each lambda with comparisons against each original policy. Report review use and held safe actions. No confirmatory claims outside the stated primary comparison. Report full seed-level data, summaries, protocol and tests. Do not count repeated windows as independent observations.

External validation remains separate; real reviewer accuracy and waiting costs have not been measured.
