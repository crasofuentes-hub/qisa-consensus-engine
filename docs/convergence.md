# Convergence

An iteration is stable when its next state equals its current state under Python mapping equality. A change resets the stable count to zero. The default requires two consecutive stable transitions. A run stops at max_steps even when it cycles. The policy last returns a result marked converged false. The policy raise raises NonConvergentError with the final state and number of steps.

A workbench case uses fixed inputs. It takes two transitions on abstention or if the selected value already equals the initial value, and three otherwise. The limit is four. A general operator can depend on the index and may change again later. Stability over a finite window alone gives no universal convergence guarantee. Restarting from a stable state can shorten the trace compared with starting elsewhere.
