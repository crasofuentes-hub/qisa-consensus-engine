from qisa import make_policy_operator, run_fixpoint, verify_trace
from qisa.profiles import make_perspective

sources = [
    make_perspective("Warehouse", 12, 0.8),
    make_perspective("Logistics", 14, 0.9),
    make_perspective("Planning", 18, 0.7),
]
result = run_fixpoint(
    run_id="delivery",
    initial_state={"x": 10},
    operator=make_policy_operator(sources, method="median"),
)
print(result.final_state["x"], result.steps, result.converged)
print(result.trace_hash)
print(verify_trace(result.trace))
