# SYNTELIO — Known Limitations and Buyer Risk Register

**Prepared:** 12 December 2026  
**Purpose:** candid pre-NDA teaser/diligence reference; entries are not exhaustive and must be revalidated against the final release SHA.

| Domain | Current verified state | Risk / buyer impact | Required disposition |
|---|---|---|---|
| Clinical intended use | Not defined/approved by a qualified clinical governance group | Product cannot be used for patient-care decisions | Buyer defines intended use and obtains qualified clinical approval |
| E8 patient-input mapping | NOT APPROVED | Stored patient context must not feed the AI clinical draft route | Buyer-led clinician mapping, terminology/units, freshness and missing/conflict rules |
| Clinical rules | Rule infrastructure exists; execution blocked; no approved pack/thresholds | No patient-care rule output | Buyer authors/approves content through clinical governance |
| Evidence corpus | Synthetic fixtures only; no approved clinical guideline corpus/third-party source rights | No clinical guideline authority is conveyed | Buyer acquires/licences approved sources and documents rights |
| AI draft | Fixed `SYNTH-CASE-001`; patient link `not_linked`; live model unavailable in fallback demo | Not patient-specific and not a live clinical AI product | Buyer performs model/provider evaluation and clinical validation |
| Model benchmark | Recorded synthetic adversarial run 8/9; `POS-CTRL-001` failed | Not clinical accuracy or safety evidence | Buyer designs and clinically adjudicates intended-use benchmark |
| Identity/MFA | OIDC boundary and tests exist; live Keycloak/MFA/ACR not verified | Institutional authentication setup remains | Buyer configures and tests identity provider and assurance lifecycle |
| EHR integration | Read-only FHIR adapter/interfaces; no production feed connected | No operational customer interoperability | Buyer maps/tests customer FHIR/HIS integration and CDS Hooks if needed |
| Audit/integrity | API audit/lineage tests exist; browser demo uses synthetic stored-hash window check | Browser demonstration is not database integrity certification | Buyer validates deployment-level audit controls and independent assurance |
| Tenant isolation | PostgreSQL 16 RLS/restricted-role CI passed | CI evidence does not prove every customer deployment | Buyer verifies deployed DB roles/config and independently tests isolation |
| Security | Automated scans passed within tested scope; no independent penetration test, SOC 2 or ISO 27001 | Security assurance programme remains | Buyer commissions independent assessment and certification if required |
| Backup/recovery | Encrypted physical backup/restore proven on disposable CI host | No target-site RTO/RPO or SLA | Buyer performs target-host restore drill and defines operational recovery objectives |
| Performance | Single synthetic target-PC benchmark: 20/20 at concurrency 2; p95 7.01 s; CPU mean 92.1%; min free RAM 511 MB | No repeatability, capacity or production performance claim | Buyer repeats representative workload on target hardware and load profile |
| Dependencies/licences | Direct pins/npm lock and 108-component SBOM reviewed; 37 blank SBOM fields classified; upstream CI action licences and Gitleaks Action EULA inspected; M10 is adding a full installed Python licence report | Full transitive report reconciliation, shipped notices, asset provenance and legal review remain | Review the Python report, resolve unknowns, prepare shipped-file notices and counsel-review third-party terms |
| IP title/provenance | Proprietary root licence and owner statement exist; 58 Claude author / 59 Claude committer metadata records | Title/assignment cannot be concluded from Git metadata alone | Owner/counsel classify AI-assisted commits, contributors, employment/contract obligations |
| Brand/domain | SYNTELIO is current product name; trademark/domain clearance not done | No trademark/domain exclusivity represented | Counsel performs clearance; include rights only if evidenced |
| Commercial traction | No paying customers, revenue or authorised pilots represented | No revenue multiple or customer traction can be claimed | Buyer values engineering/IP fit and cost-to-complete, not invented ARR |
| Release reproducibility | Immutable snapshot `4867ca6` verified locally: 423 files, 70 directories, exact manifest match, archive SHA-256 `9afdca3f16762fcb672899e7ae622e2953caffc1fd8706ff66a889568e2458ab`; clean API/web install, tests and build passed | Snapshot is provisional, not a published tag/release; final same-SHA CI and tag/Release still required | Freeze one acquisition candidate, rerun API/M10/M11/Gitleaks on that exact SHA, then publish tag/Release and attach manifest/checksums |

## Release and evidence controls

- All claims must be rechecked against the actual final release SHA.
- A passed automated scan is not a clinical approval, independent audit or licence clearance.
- Do not transfer credentials, real patient data or non-transferable service accounts.
- Do not use demo animations/labels as proof of live integrations or live authentication.

*This register is a risk disclosure, not a warranty or complete legal/clinical risk assessment.*
