# M11 language and component boundary amendment

User authorization accompanying the M11 brief reaffirms:

- PHP/Symfony is the application backend.
- Rust is the native audio execution/DSP engine.
- Standard Lua 5.4 remains future broadcasting policy; no embedding is authorized in M11.
- SFTPGo is the mandatory SFTP implementation, with administrator-controlled listener enablement.
- Centrifugo is retained for required upstream parity under its architectural assessment.
- Go is a build-time dependency for native executables only. No new Go orchestration service, Go interpreter, or Rust ports of these executables are authorized.

The M10 architecture, accepted implementation/evidence, mandatory SFTP clarification and governing project directive remain in force. M11 implementation and focused native qualification are authorized; production deployment, privilege escalation, system modification without an administrator intervention gate, Lua, M12 and Git push are not authorized.
