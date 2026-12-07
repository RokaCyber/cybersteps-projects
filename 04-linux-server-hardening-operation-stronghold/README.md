# Operation Stronghold – Linux Server Hardening & Security Audit

## Objective
Transform a default Kali Linux VM (`systech-srv`) into a hardened, production-ready corporate server for **SysTech Solutions** supporting three departments (Engineering, HR, and Finance), and deliver a comprehensive technical handoff report verified through adversarial self-auditing.

## Environment & Security Controls
* **Target System:** Kali Linux (`systech-srv`)
* **Identity & Access Management (IAM):** Departmental user accounts, role-based groups, siloed directory permissions following the Principle of Least Privilege, and granular `sudo` policies
* **Service & Remote Access Hardening:** Attack surface reduction via `systemd` service management (disabling/masking unnecessary services) and key-based SSH authentication on a custom port with `root` login disabled
* **Mandatory Access Control & Logging:** **AppArmor** profiles in enforcing mode and persistent `systemd-journald` logging

## Methodology & Workflow
1. **Environment & Identity Provisioning:** Built the organizational user/group hierarchy and siloed directory permissions for Engineering, HR, and Finance.
2. **Hardened Remote Access:** Disabled unnecessary services and transitioned SSH to public-key authentication on a hardened non-standard port.
3. **Defensive Controls & Monitoring:** Enforced AppArmor profiles on critical services and configured persistent system journal logging across reboots.
4. **Security Stress Test & Self-Audit:** Verified defenses against unauthorized SSH logins, cross-department directory traversal, privilege escalation (`sudo`), persistence after reboot, and log capture completeness (plus offensive validation scenarios such as service enumeration, SUID/cron/SSH key audits, and brute-force resistance).

## Included Files
* `operation-stronghold-handoff-report.pdf` – Complete production handoff report containing server overview, user/group and services inventory, permission rationale, SSH & AppArmor configurations, journal log evidence, audit results, and security recommendations.