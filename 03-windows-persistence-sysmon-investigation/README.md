# Persistent Showdown – Windows Persistence & Sysmon Investigation

## Objective
Explore both the offensive and defensive sides of Windows persistence inside a local Active Directory lab. The project covers deploying **Sysmon** centrally via Group Policy (GPO), implementing harmless persistence mechanisms on a domain-joined Windows workstation, and investigating the resulting telemetry to reconstruct an attack timeline.

## Lab Environment & Tools
* **Environment:** Local Active Directory Lab (Domain Controller + domain-joined Windows Workstation)
* **Monitoring & Telemetry:** Microsoft Sysmon (configured and deployed via GPO, inspected via Windows Event Viewer under `Microsoft-Windows-Sysmon/Operational`)
* **Analysis Tools:** Sysinternals Autoruns, Windows Event Logs (`.evtx`)

## Methodology & Workflow
1. **Sysmon Deployment via GPO:** Configured and deployed Sysmon centrally to the domain workstation using Group Policy, verifying service execution and event collection.
2. **Baseline Normal Activity:** Monitored legitimate user and system operations to understand baseline noise in Sysmon logs.
3. **Persistence Implementation:** Created multiple harmless persistence mechanisms (e.g., Registry Run keys, Startup folder, Scheduled Tasks, or Windows Services) configured to automatically generate `C:\Users\Public\Documents\pwned.txt` upon reboot/login.
4. **Log Investigation & Timeline Reconstruction:** Correlated Sysmon events (process creation, file creation, registry/task modifications) to trace the execution chain and build a timestamped attack timeline, including blind analysis of external `.evtx` logs.

## Included Files
* `persistent-showdown-report.pdf` – Full technical report covering GPO deployment, persistence techniques, Sysmon event evidence, attack timeline, external `.evtx` log analysis, and key reflections.
* `sysmon-exported-logs.evtx` – Exported Sysmon Operational event log captured during the lab *(optional – remove this line if not uploaded)*.