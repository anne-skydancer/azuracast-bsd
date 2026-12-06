# M11 PostgreSQL application compatibility — initial installed attempt

Installation succeeded: the expected 75 installed package identities are present. The private server initialized and stopped cleanly using standard installed binaries/libraries and no ICU relocation adapter. The application test phase failed before database assertions because the qualification source export omitted the required empty plugins directory. See installed-phase1-attempt1/REVIEW.md and review.json for exact evidence and a local reproduction/repair precheck.

A guarded layout-only resume is prepared: restore the exact tracked empty plugins/.gitkeep in the dedicated test input, verify existing package/source identities, and rerun unchanged assertions using a new private cluster. No package reinstall, production changes, previous-cluster reinitialization or assertion weakening is involved. Target application compatibility is not yet established.

Queue concurrency, feedback/reconciliation, outage/retry, application setup interruption and complete native bootstrap remain outstanding. Concrete native bootstrap bindings remain a separate M11 installation gate; PostgreSQL/Valkey and application-service ownership remain unchanged. Runtime2 remains a candidate; performance and advisory assessments stay separate.
