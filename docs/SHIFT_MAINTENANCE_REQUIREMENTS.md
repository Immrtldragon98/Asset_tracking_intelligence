# Confirmed operational rules
- Supervisors and shift in-charges report breakdowns and LLF abnormalities.
- Maintenance engineers and administrators schedule maintenance.
- Maintenance engineers and shift in-charges close resolved problems.
- LLF inspections every shift; record normal inspections as well as abnormalities.
- Automatically carry unresolved problems into subsequent shifts, preserving original identity and history.
- Record actual breakdown start/restoration and production loss in tonnes; unknown loss is not zero.
- Select personnel from registered employee list, linked to authenticated accounts for privileged actions.
- Closure requires completed linked maintenance, corrective action, registered resolver and authenticated authorized verifier.
## Implementation constraints
Separate operational permissions from existing admin/operator accounts. Deny privileged actions unless explicitly assigned. Do not grant roles automatically to existing accounts. Shift timings and roster must be configurable; no assumed shift boundaries. Preserve historical records and use additive migrations.
