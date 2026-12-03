# Compliance facts: resolution of PLAN section 12 V2-V5

Status date 2026-12-03. **Caveat:** government hosts (cert-in.org.in, meity.gov.in, pib.gov.in) were unreachable from the build session; findings rest on search results and law-firm/reproduction sites. A human must open the primary PDFs listed in `backend/prahari/compliance/SOURCES.md` before 6 Dec. Not legal advice.

| Item | Claim | Verdict | Notes / what to write on the slide |
|---|---|---|---|
| V2 | DPDP breach-notification and security-safeguard duties apply from ~13 May 2027 | **Verified as arithmetic (secondary), with a caveat** | Rules notified mid-Nov 2025 (13 or 14 Nov; sources differ); Rule 1(4) brings rules 3, 5-16, 22, 23 into force 18 months later, so 13/14 May 2027. The date is not printed in the Rules. Say "from about May 2027 (18 months after notification)". Rule 6 (safeguards) and Rule 7 (breach) are in that tranche. **Important for the demo:** the Kesar case is dated 14 Jan 2027, i.e. before commencement; the DPDP draft prints a "readiness exercise, not yet a statutory filing" banner. |
| V3 | DPDP penalty up to Rs 250 crore | **Verified (secondary)**, with a nuance | Schedule: up to Rs 250 cr for failure to take reasonable security safeguards (s.8(5)). Failure to notify the Board/Data Principals of a breach (s.8(6)) is up to **Rs 200 cr**. These are ceilings set by the Board after inquiry. |
| V4 | CERT-In 6-hour directions, 28 Apr 2022, exact citation | **Verified (secondary)** | "Directions under sub-section (6) of section 70B of the IT Act, 2000 relating to information security practices, procedure, prevention, response and reporting of cyber incidents for Safe & Trusted Internet", No. 20(3)/2022-CERT-In, 28 Apr 2022 (file number from memory; confirm on PDF). Report within 6 h of noticing; Annexure I has 20 incident types; logs kept rolling 180 days. Reporting address incident@cert-in.org.in **could not be verified** in-session. Effective date is disputed (28 Apr vs 27/28 Jun 2022): cite the issue date only. |
| V5 | CERT-In ~29.44 lakh incidents in 2025 (22.68 lakh in 2024) | **2025 verified (secondary); 2024 could not verify** | 29,44,248 in 2025 (14,02,809 in 2021), per Lok Sabha reply reported by PTI (Mar 2026) and PIB (Jan 2026). 22.68 lakh for 2024 appeared nowhere; check Lok Sabha AU4482 table or drop the comparison. |

Detailed contents and sources: `backend/prahari/compliance/SOURCES.md`.

## Update: PIB backgrounder (17 Nov 2025), primary government source

File: `research/sources/PIB-backgrounder-DPDP-Rules-2025-17Nov2025.pdf` (PIB Backgrounders, "DPDP Rules, 2025 Notified"). This is a press summary, not the legal text.

| Claim | Status after PIB | Quote (page) |
|---|---|---|
| DPDP Rules notified | **14 Nov 2025 (confirmed)** | "The Government of India notified the Digital Personal Data Protection (DPDP) Rules, 2025 on 14 November 2025." (p1) |
| Duties start ~May 2027 | **18-month phased compliance confirmed; exact date not stated.** Arithmetic gives **~14 May 2027** (not 13 May). Deck wording: "from about May 2027". | "The Rules introduce an eighteen-month period for phased compliance." (p3) |
| ₹250 cr penalty | **Confirmed** (security-safeguard failure) | "The highest penalty up to ₹250 crore applies to failure of a Data Fiduciary to maintain reasonable security safeguards." (p2) |
| ₹200 cr penalty | **Confirmed** (not notifying the Board or affected individuals of a breach; also children's obligations) | "Not notifying the Board or affected individuals of a personal data breach ... can each attract penalties of up to ₹200 crore." (p2) |
| ₹50 cr other violations | New, confirmed | "Any other violation ... may attract penalties up to ₹50 crore." (p2) |
| Notify affected individuals | **Confirmed: "without delay", in plain language, covering what happened, the likely impact, the steps taken and contact details** | p3 |
| 72-hour detailed report to the Board | **Not in PIB.** Still secondary-sourced; check against the Rules PDF (MeitY link p7) | n/a |
| CERT-In items (6 h, Annexure I, 180 days, email) | **Not covered by this document** | n/a |

Code updated: `backend/prahari/compliance/dpdp.py` commencement is now 14 May 2027 with the PIB citation.
