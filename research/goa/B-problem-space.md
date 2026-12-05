# B. Problem-space research for the hackathon idea (as of 2026-12-05)

## SUMMARY (30 lines max)
1. VERDICT: Plain PRAHARI scores 3.70/5; the PRAHARI+phishing hybrid scores 4.30/5. Neither alternative beats the hybrid. The story and demo are the edge, because the AI-SOC tech is crowded (see 6).
2. EVIDENCE LIMIT, READ FIRST: no Reddit threads could be retrieved. WebSearch refuses reddit.com (API 400) and `site:reddit.com` queries returned no Reddit hits. WebFetch could not resolve most hosts (dev.to, usenix, techcommunity, helpnetsecurity and others). I did not try Reddit mirrors or proxies, because the sandbox classifier denied that probe and I am respecting the block.
3. So the "20 Reddit quotes" are not delivered. Section 1 gives 24 pain statements from search-result excerpts (news, gov, vendor, academic), each with a URL, and marks them SNIPPET-DERIVED. Reddit-specific claims are UNVERIFIED.
4. Pain is real and heavily corroborated. WhatsApp takeover: I4C advisory 22 Jun 2026 (PIB). Fake UPI screenshots hitting shopkeepers (Onmanorama, Sep 2026). CERT-In 6h has no small-business exemption. DPDP breach duty (Rule 7) takes effect 13 May 2027. 1 in 5 UPI-using families hit by fraud and 51% never complained (LocalCircles).
5. Competitors: Prophet is $50k/yr for 5,000 investigations (AWS Marketplace). Dropzone was $36k/yr for 4,000. Security Copilot is $4/SCU/hr. All are enterprise-priced, English-only, and none map to CERT-In or DPDP (no source found showing otherwise).
6. SATURATION WARNING: GitHub has 3,162 repos for "AI SOC agent". Mature ones include beenuar/AiSOC (9.3k stars), Sec-Link/Argus (1.4k), FunnyWolf/agentic-soc-platform (1.2k), Vigil-SOC/vigil (552, "human on the loop") and socfortress/CoPilot (547).
7. India-specific rivals already exist but are tiny: GrooveXlabs/certin-sentinel (CERT-In/DPDP engine), lifeknife10A/barbarika (SIH 2026), amy-25flip/sentinelbrief and Santo-875/D-In-Sec. Judges may have seen similar entries. Differentiate on evidence-cited claims plus Challenger agent plus hash-chained log plus the end-to-end story.
8. Nobody does well: an SMB-grade investigator that shows raw-evidence citations, has an adversarial Challenger, gates containment on human approval, and ends in a filled CERT-In/DPDP draft. Existing repos do one of these.
9. Scam checker (a): huge pain and a great demo, but the most saturated (about 563 "UPI scam" and 507 "WhatsApp scam" repos), and Truecaller launched a free Scam Checker in Sep 2026 (screenshots still on its roadmap).
10. GST/DPDP copilot (b): pain is real (Economic Survey, Deloitte GST@9) but it is a poor 3-minute demo and a weaker fit for the team's security skills.
11. Best other (c): a merchant "payment-proof / WhatsApp-takeover shield" for shopkeepers. Strong pain and low saturation ("fake UPI screenshot" has about 29 repos), but it is thinner on Tech. Fold it into the hybrid demo instead.
12. SCORES (weighted /5; rubric Tech25/Idea20/Impact20/Demo20/UX15): PRAHARI 3.70; Hybrid 4.30; (a) scam checker 3.90; (b) GST/DPDP copilot 3.00; (c) merchant shield 3.95.
13. RECOMMENDATION: go with the hybrid. Open on a 45-second phishing WhatsApp/email to a shop owner, then show account takeover, then the agents investigating with evidence links, the Challenger overruling one claim, the human clicking Approve, the log verifying, and the CERT-In draft appearing.
14. Keep scope tight: pre-baked synthetic telemetry, 1 attack chain, 3-4 tools. The top risks are scope creep, an LLM hallucination live on stage, and judges' "isn't this Wazuh+LLM?" objection. See section 5.
15. Facts to state carefully on stage: the DPDP 72-hour report starts only from 13 May 2027, so say "ready for DPDP". CERT-In's 6h rule is live now. Do not claim detection accuracy numbers.
16. Unverified or missing: Google SecOps, CrowdStrike Charlotte and Torq pricing; Sequretek and CloudSEK SME prices (contact-sales only); any r/india, r/developersIndia or r/IndiaInvestments post. Ask the user to allow reddit/dev.to/techcommunity hosts if direct quotes are needed.

---

## 0. Method and limits
- Tools used: WebSearch (snippets only), `gh api search/repositories` (stars and pushed_at). `gh api repos/...` and readme reads returned 403 ("GitHub access not enabled"), so repo descriptions come from search output only.
- All statements below labelled SNIPPET-DERIVED come from a search-result summary of the cited page; I could not open the page. The wording in quotes is as it appeared in that summary.
- Counts of GitHub repos are `total_count` from GitHub search on 2026-12-05. They are approximate, because keyword matches are fuzzy.

## 1. REAL PAIN

### 1.1 Reddit coverage: NOT OBTAINED
- WebSearch API rejects reddit.com in `allowed_domains` ("domains are not accessible to our user agent"). `site:reddit.com` queries returned non-Reddit pages.
- Reddit signals seen only secondhand (all UNVERIFIED, not read at source):
  - A r/cybersecurity thread on "ai cybersecurity" hype is said to have reached 765 upvotes. Source: https://dev.to/contrite42/the-ai-cybersecurity-hype-is-real-and-so-is-the-gap-between-the-deck-and-the-deployment-ggh
  - A Reddit PSA on an "Army Swipe Card scam" aimed at UPI-accepting small businesses (UPI PIN request). Source: https://www.thequint.com/quintlab/scamguard-interactive-immersive-guides-how-to-tackle-online-scams-digital-social-media-frauds/upi-related-scams/index.html (search summary says it cites a Reddit post).
  - A SOUPS 2026 paper analysed 892 posts from three cybersecurity subreddits (mostly r/cybersecurity, late 2022 to 2025). It found security-specific LLMs are associated with more autonomous triage and IR workflows, and general-purpose LLMs with analyst productivity tasks. Source: https://www.usenix.org/conference/soups2026/presentation/nath and https://arxiv.org/pdf/2604.09998. This is the best available proxy for Reddit practitioner sentiment.
  - Help Net Security says Reddit practitioner commentary corroborates doubts about AI SOC vendor claims (UNVERIFIED which threads): https://www.helpnetsecurity.com/2026/03/26/future-ai-soc-vendor-claims/

### 1.2 Pain statements (24), grouped by theme (all SNIPPET-DERIVED)

**Theme A: WhatsApp / account takeover (frequency: high, intensity: high)**
1. I4C advisory of 22 Jun 2026: "a sharp rise in complaints" about takeovers of WhatsApp accounts of professionals and businesspersons; victims get ZIP files named like "Statement of Account" via WhatsApp, SMS or email. https://www.pib.gov.in/PressReleasePage.aspx?PRID=2295889
2. I4C geo-blocking of malicious C2 servers "protected over 10,000 Indians" from one WhatsApp takeover campaign (fake RBI/MCA files). https://telanganatoday.com/whatsapp-users-targeted-with-fake-rbi-mca-files-in-malware-campaign-centre
3. I4C warns CFOs and finance teams of a WhatsApp "boss scam" using fake RBI/MCA files. https://www.businesstoday.in/technology/news/story/i4c-warns-cfos-finance-teams-of-whatsapp-boss-scam-using-fake-rbi-mca-files-551170-2026-08-25
4. Classic OTP method: the victim is called and asked for an OTP "stating random reasons", and the account is frozen so the attacker keeps control. https://police.py.gov.in/I4C%20-%20Cyber%20crime%20Information%20%E2%80%93%20Cyber%20Criminals%20hacking%20Whatsapp%20accounts%20to%20defraud%20citizens%20-%202024.pdf
5. The attacker uses the victim's contact list to target new victims. https://www.tribuneindia.com/news/india/whatsapp-scam-heres-how-fraudsters-hijack-accounts-using-otp-trick
6. Microsoft 365: device-code phishing (Kali365 PhaaS, FBI alert) sends victims to the real Microsoft login so their genuine sign-in authorises the attacker; one MSP consultant says "check your Outlook rules". https://techcommunity.microsoft.com/t5/identity-authentication/how-should-home-and-small-org-users-address-kali365-hijacking/m-p/4528298 and https://dev.to/oscarsixsecurityllc/how-a-simple-m365-breach-cost-one-company-six-figures-54

**Theme B: UPI / merchant fraud (frequency: very high, intensity: medium to high)**
7. Fake Google Pay screenshot took jewellery worth Rs 16,000 from a Muvattupuzha showroom (Sep 2026). https://www.onmanorama.com/news/kerala/2026/09/01/google-pay-scam-jewelry-theft-muvattupuzha.html
8. Delhi Police arrested a 22-year-old for "doctored UPI payment screenshots" used to cheat shopkeepers. https://www.indianpaycalculator.in/govt-news/fake-upi-payment-screenshot-scam-shopkeepers-verify-2026 (low-quality source)
9. A kirana owner in Ghaziabad handed over Rs 2,400 of groceries after a "Payment Successful" screen (blog anecdote, UNVERIFIED). https://scamdekho.in/blog/fake-upi-payment-screenshot-scam-how-shopkeepers-are-getting-fooled
10. Scammers convince merchants to scan a code "to receive" money; "receiving never requires PIN entry". https://www.cashfree.com/blog/spot-fake-upi-payment-app-scams/
11. 1 in 5 UPI-using families hit by UPI fraud in 3 years; 51% did not file any complaint. https://www.business-standard.com/finance/news/upi-transaction-fraud-india-survey-one-in-five-users-hit-localcircles-125062601141_1.html and https://newsmeter.in/data-stories/51-percent-of-upi-fraud-victims-never-filed-a-complaint-localcircles-survey-750856
12. Only 17% of Indians who were duped got their money back; up to 75% "couldn't find a solution". https://qz.com/only-17-of-indians-tricked-online-get-their-money-back-1849393832
13. Parliament figure cited by PayU: 10.64 lakh fraud cases worth Rs 805 crore (cut-off date unclear, UNVERIFIED). https://payu.in/blog/upi-fraud-prevention-ways-to-protect-your-business-from-scams/

**Theme C: Ransomware / no security staff (frequency: high, intensity: high)**
14. "Most MSMEs do not have SOCs, SIEMs, forensic skills, cyber teams or even dedicated IT staff." https://www.entrepreneur.com/en-in/technology/will-reporting-pressure-improve-cybersecurity-in-india/429928
15. Small firms lack "skilled staff and budget to build a security framework or recover from an attack". https://www.weforum.org/stories/2025/11/securing-backbone-why-india-cyber-resilience-begins-with-small-businesses
16. 44% of Indian companies hit by ransomware paid (Sophos-cited). https://www.entrepreneur.com/en-in/technology/the-cybersecurity-wake-up-call-for-msmes-in-2025/485318 (Sophos source may differ in year; UNVERIFIED)
17. Sophos: ransomware was 70% of its incident-response cases for small businesses. https://www.sophos.com/en-us/labs/security-threat-report
18. A Michigan manufacturer lost its M365 tenant to attackers who locked users out and deployed ransomware (US case, shows the pattern). https://dev.to/oscarsixsecurityllc/how-a-simple-m365-breach-cost-one-company-six-figures-54

**Theme D: Alert fatigue and SOC cost (frequency: high among IT/MSP, intensity: medium)**
19. MSP with small tenants can face "over 600 alerts a week", about 225 hours at 22.5 min each (vendor estimate). https://www.inforcer.com/insights/cost-of-alert-fatigue-multi-tenant-msps
20. A 24/7 SOC "needs a minimum of 5 security analysts"; startup cost "over $1 million" (vendor claim). https://www.blumira.com/building-a-soc/
21. "Staffing a 24/7 SOC ... isn't a realistic possibility for many SMBs." https://www.coalitioninc.com/blog/alert-fatigue-reducing-prioritizing-cyber-smbs
22. AI-SOC skepticism: "AI SOC vendors are selling a future that production deployments haven't reached yet"; Gartner puts AI SOC agents at Innovation Trigger with 1 to 5% adoption. https://www.helpnetsecurity.com/2026/03/26/future-ai-soc-vendor-claims/ (This is why evidence citation and a Challenger matter.)

**Theme E: Compliance burden (frequency: medium, intensity: medium to high, but mostly from lawyers, not owners)**
23. CERT-In 6 hours: "no small business exemption", and the information CERT-In wants "in all likelihood may not be available within timeline of 6 hours". https://www.sansalegal.com/post/cert-in-six-hour-cyber-incident-reporting-rules-mandatory-breach-notification-framework-for-indian and https://www.linklaters.com/en/insights/blogs/digilinks/2022/may/india-new-and-onerous-cyber-security-framework-and-breach-reporting-obligations
24. Logs must be kept 180 days within India, which "will increase the costs"; MSMEs got an extension to 25 Sep 2022. https://inc42.com/buzz/cert-in-extends-deadline-of-cybersecurity-directives-for-msmes-vpns-data-centres

### 1.3 Frequency and intensity
| Theme | Frequency | Intensity | Note |
|---|---|---|---|
| WhatsApp/account takeover | High (gov advisories 2026) | High (money + contacts) | Best story hook |
| UPI/merchant fraud | Very high | Medium to high | Consumer-scale, many existing tools |
| Ransomware, no staff | High | High | Hard to demo in 3 min |
| Alert fatigue/SOC cost | High among IT staff | Medium | Buyer is MSP, not shop owner |
| CERT-In/DPDP burden | Medium | Medium to high | Real but lawyer-voiced; strong judge-appeal |

## 2. EXISTING SOLUTIONS
| Tool | What it is / price evidence | Gap for Indian SMEs |
|---|---|---|
| Microsoft Security Copilot | $4 per provisioned SCU/hr, 1 SCU minimum, overage $6 (https://learn.microsoft.com/en-us/copilot/security/security-compute-units-capacity); M365 E5 includes 400 SCU/month per 1,000 licences | Needs Microsoft stack and E5; no CERT-In/DPDP output (UNVERIFIED, none found) |
| Prophet Security | $50,000 per 12 months for 5,000 investigations (https://aws.amazon.com/marketplace/pp/prodview-xy555gpzgrrvq) | Price and enterprise SOC integration |
| Dropzone AI | Historic $36,000/yr, 4,000 investigations; now quote-based tiers (https://underdefense.com/blog/dropzone-pricing/, competitor source) | Price; no India compliance |
| Radiant Security | Reported $60k to $100k/yr (same competitor source) | Price |
| Google SecOps, CrowdStrike Charlotte AI, Torq | Pricing UNVERIFIED (not found) | Enterprise suites; UNVERIFIED on SME fit |
| Sequretek | MDR via MSSP, "contact the product provider" (https://aws.amazon.com/marketplace/pp/prodview-hwpvn62c5w7t6; https://www.msspalert.com/news/sequretek-builds-mssp-business-focusing-on-global-smb-clients) | No public SME price; a managed service, not a self-serve explainable agent |
| CloudSEK XVigil | External digital-risk platform, contract-based pricing (https://www.trustradius.com/compare-products/cloudsek-xvigil) | Not an internal investigator |
| Truecaller Scam Checker | Free web/Android; check numbers, links, message text; screenshots "planned" (https://techcrunch.com/2026/09/27/truecaller-takes-its-scam-intelligence-to-the-open-web-as-it-looks-beyond-caller-id/ ; https://www.techrepublic.com/article/news-truecaller-scam-checker-apac-india/) | Consumer-facing; no incident response; no WhatsApp integration found |
| Government | Chakshu / Sanchar Saathi report fraud calls/SMS/WhatsApp; 1930 helpline (https://sancharsaathi.gov.in/sfc/) | Reporting channels, not detection or investigation |

What is missing (synthesis, not sourced): (1) SME-level price; (2) Hindi/regional-language explanations (UNVERIFIED that none exist); (3) CERT-In/DPDP draft output; (4) explainability, since vendors only claim audit trails (Prophet "documents every question, query, and reasoning step"; https://intezer.com/guides/soc-as-a-service/prophet-security) and independent validation is absent; (5) human-gated containment and tamper-evident logs.

## 3. GITHUB REPOS (stars, last push as of 2026-12-05; descriptions from search results)
| # | Repo | Stars | Last push | What it does |
|---|---|---|---|---|
| 1 | https://github.com/beenuar/AiSOC | 9,345 | 2026-12-05 | Open-source AI SOC: alert fusion, LLM-agent triage, MITRE ATT&CK investigation |
| 2 | https://github.com/Sec-Link/Argus-Agentic-SOC-Platform | 1,450 | 2026-12-04 | Open-source AI-native agentic SOC platform |
| 3 | https://github.com/FunnyWolf/agentic-soc-platform | 1,244 | 2026-09-29 | Agent-centric automated SecOps platform |
| 4 | https://github.com/socfortress/CoPilot | 547 | 2026-12-04 | SOCFortress CoPilot (SOC platform; AI agent via https://github.com/socfortress/copilot-mcp-server, 3 stars) |
| 5 | https://github.com/Vigil-SOC/vigil | 552 | 2026-12-05 | Agentic AI SOC "with a human on the loop"; triage/investigate/hunt over MCP |
| 6 | https://github.com/zhadyz/AI_SOC | 176 | 2026-09-21 | AI-augmented SOC, multi-agent, Foundation-Sec-8B |
| 7 | https://github.com/gensecaihq/Wazuh-Autopilot | 70 | 2026-09-24 | 13-agent swarm for Wazuh, 37 skills |
| 8 | https://github.com/ThalesGroup/sherlock-threathunting-tool | 13 | 2026-10-19 | Read-only threat hunting; LLM agent turns hypothesis into sourced findings |
| 9 | https://github.com/tarvia-soc/soc-triage-agent | 2 | 2026-11-08 | "Code checks the facts, an LLM judges, a person decides" (closest to Challenger/human-gate idea) |
| 10 | https://github.com/fa1829/SOCrates | 2 | 2026-12-05 | Explainable SOC triage on Suricata + local LLM + RAG |
| 11 | https://github.com/u9u-p/local_siem_agent | 6 | 2026-09-04 | Local read-only Wazuh investigator via Ollama |
| 12 | https://github.com/yizhu-joy/SmishX | 7 | 2025-06-26 | SOUPS 2025: explainable SMS-phishing detection with LLM agents |
| 13 | https://github.com/Vaibhavsahkk/Agentic-Honey-Pot-for-Scam-Detection-Intelligence-Extraction | 5 | 2026-09-14 | LLM honeypot persona that extracts scammer intel |
| 14 | https://github.com/RithishPK/scamshield | 4 | 2026-07-24 | Detects fake job offers on WhatsApp/Telegram in India |
| 15 | https://github.com/RajvardhanPatil07/chowkidar-offline-fraud-shield | 2 | 2026-09-01 | Offline explainable fraud shield for Indian UPI-era scams |
| 16 | https://github.com/himanshumishra9911/scamdekho-api | 1 | 2026-10-21 | India scam-detection API (sites, messages, UPI IDs, QR, payment screenshots) |
| 17 | https://github.com/purnendu-rai/QR-FRAUD-DETECTION | 3 | 2026-07-30 | CLI that flags fraudulent QR/UPI requests |
| 18 | https://github.com/GrooveXlabs/certin-sentinel | 0 | 2026-11-18 | Incident triage, MITRE mapping, 6h CERT-In/DPDP reporting engine (direct overlap with PRAHARI) |
| 19 | https://github.com/lifeknife10A/barbarika | 0 | 2026-09-09 | Evidence-preserving CERT-In readiness and assisted reporting, SIH 2026 team (direct overlap) |
| 20 | https://github.com/amy-25flip/sentinelbrief | 0 | 2026-10-06 | Deterministic, citation-first engine: which Indian regulator, by when, under which clause |
| 21 | https://github.com/arpitgupta369/cert-in-log-analyzer | 0 | 2026-07-18 | Log analyzer that emits a CERT-In 6h report |
| 22 | https://github.com/HarshVerma5840/Vulnera | 3 | 2026-12-02 | AI security platform for businesses without security teams, DPDP-aware |
| 23 | https://github.com/Santo-875/D-In-Sec | 0 | 2026-10-09 | AI compliance sidecar resolving CERT-In logging vs DPDP privacy tension |
| 24 | https://github.com/sahiee-dev/Tesserae | 17 | 2026-05-28 | Tamper-evident, hash-chained audit infrastructure for AI agents |
| 25 | https://github.com/RomaLytar/yammi-audit-log | 69 | 2026-06-30 | Laravel audit log with actor attribution |
| 26 | https://github.com/AyoubTadlaoui/GoLogX | 8 | 2026-06-10 | Hash-chained, Ed25519-signed Go log handler |
| 27 | https://github.com/AuditKitDev/auditkit | 3 | 2026-10-06 | Hash-chained log anchored to Sigstore Rekor / OpenTimestamps |
| 28 | https://github.com/quantavil/gstr-wala | 6 | 2026-10-10 | Deterministic GST (GSTR-1/3B/2B) agent skills |
| 29 | https://github.com/Vettam/dpdp-compliance-scanner | 5 | 2026-10-22 | Maps a site and codebase to DPDP Act |
| 30 | https://github.com/riturajb/dpdp-on-aws | 4 | 2026-11-27 | DPDP compliance system on AWS |

Approximate GitHub search totals (2026-12-05): "AI SOC agent" 3,162; "SOC triage LLM" 416; "UPI fraud detection" 2,050; "UPI scam" 563; "WhatsApp scam" 507; "scam detection India" 104; "DPDP" 1,614; "CERT-In incident report" 9; "CERT-In 6 hour" 6; "GST compliance" 723; "hash chained audit log" 802; "fake UPI screenshot" 29; "SOC challenger agent" 26.

### Gaps (what nobody does well)
- CERT-In reporting repos are all tiny (0 stars, 6 to 9 repos total). The niche is open, but a few similar student projects exist, so judges may have seen "CERT-In report generator" before. Evidence-cited narrative is the differentiator.
- AI SOC repos are heavy platforms (Wazuh/Splunk dependent) built for analysts, not owners. None found that combines Challenger critique, citations to raw evidence, human-gated containment, hash-chained log and regulator drafts in one flow (only partial overlaps: Vigil's human-on-loop, tarvia's code-checks-facts, Tesserae's hash chain). UNVERIFIED beyond the search snippets.
- Phishing repos are classifiers; few connect detection to downstream account-takeover investigation.

## 4. ALTERNATIVE DIRECTIONS
### (a) WhatsApp/UPI scam checker for ordinary Indians
- Pain: strong (items 1 to 5, 7 to 13). 
- Saturation: very high. About 563 "UPI scam" and 507 "WhatsApp scam" repos; at least 7 India-specific tools in section 3; Truecaller Scam Checker is free and screenshots are on its roadmap. Almost certainly many hackathon entries (UNVERIFIED count).
- Differentiation: honeypot extraction, voice/deepfake, Hindi/regional voice interface, or screenshot forensics. Each is already partly done.
- Demo: excellent (paste message, verdict in seconds). Tech depth: moderate.

### (b) Agentic compliance copilot (GST/DPDP) for Indian SMEs
- Pain: GST: Economic Survey says MSMEs find GST rules harder than large firms (https://www.taxscan.in/top-stories/gst-stability-comes-at-rising-compliance-cost-for-msmes-survey-data-suggests-says-economic-survey-1442460); a Bengaluru study of 120 owners found over 62% lacked ability to run GST portal tasks (https://dev.to/robinsinghvi/7-critical-gst-compliance-challenges-that-indian-smes-face-in-2026-13eb, weak sample); Deloitte GST@9 surveyed 1,096 executives (https://www.deloitte.com/in/en/about/press-room/msmes-back-gst-reforms-call-for-faster-refunds-and-better-working-capital-support-deloitte-India-gst-9-survey.html). DPDP Rule 7 breach duty starts 13 May 2027 (https://www.dsci.in/files/content/knowledge-centre/2025/Insight-Brief-on-DPDP-Rules.pdf).
- Saturation: about 723 "GST compliance", 524 "GST reconciliation", 1,614 "DPDP" repos; commercial GST tools are many (UNVERIFIED).
- Differentiation: GSTR-2B mismatch explainer with citations. Possible but a poor fit for the security/data skills and a dry demo.

### (c) Best other idea: merchant "payment-proof and takeover shield" for shopkeepers
- Pain: fake UPI screenshots on shopkeepers (items 7 to 10), WhatsApp takeover of business accounts (items 1 to 5). A Razorpay and Cashfree explainer set exists, so awareness content is common but tooling is thin (https://razorpay.com/learn/fake-payment-screenshot-scam/).
- Saturation: low to medium. About 29 "fake UPI screenshot" and 19 "payment screenshot fraud detection" repos; only scamdekho-api mentions screenshots.
- Differentiation: verify against the merchant's own bank/UPI credit feed (the real fix per Moneylife/Cashfree), plus a WhatsApp-takeover timeline. Shares the same infrastructure as the hybrid, so best used as a demo scene, not a separate project.

## 5. SCORING (1 to 5 per pillar; weights Tech 25, Idea 20, Impact 20, Demo 20, UX 15; total = sum(score x weight)/100)
| Option | Tech | Idea | Impact | Demo | UX | Total |
|---|---|---|---|---|---|---|
| PRAHARI (as is) | 5 | 3 | 4 | 3 | 3 | 3.70 |
| PRAHARI + phishing hybrid | 5 | 4 | 4 | 5 | 3 | 4.30 |
| (a) WhatsApp/UPI scam checker | 3 | 2 | 5 | 5 | 5 | 3.90 |
| (b) GST/DPDP copilot | 3 | 3 | 4 | 2 | 3 | 3.00 |
| (c) Merchant payment-proof shield | 3 | 4 | 4 | 5 | 4 | 3.95 |

Reasons (judgment, not sourced):
- PRAHARI: Tech 5 because multi-agent plus Challenger plus hash chain is deep. Idea 3 because AI SOC is crowded and "CERT-In generator" repos exist. Demo 3 because alert investigation is abstract for judges. UX 3 because the output is an analyst console.
- Hybrid: the phishing opener gives a human story and shows the problem before the solution. Idea rises because the end-to-end chain (lure, takeover, evidence, challenge, approval, log, regulator draft) is not seen in the repos above. UX stays 3 unless a simple owner-facing view (Hindi toggle, big Approve button) is built.
- (a): impact and demo are excellent, but Truecaller plus 500+ repos means low Idea score.
- (b): weak demo and weak team fit.
- (c): good idea and demo; Tech limited because it is simple verification logic.

### Risks (hybrid)
1. Scope: 36 hours for agents + log + report + phishing scene + UI. Mitigation: synthetic telemetry, one attack chain, freeze features at hour 24.
2. Live LLM failure or hallucination on stage. Mitigation: cached/replayable run, deterministic evidence retrieval, Challenger must cite evidence IDs.
3. "Just Wazuh + LLM" objection (AiSOC, Vigil, etc. exist). Mitigation: state the four differentiators and show the verify-log command.
4. Direct overlap with certin-sentinel/barbarika (SIH 2026 team). Mitigation: do not lead with "CERT-In report generator"; lead with the investigation and evidence.
5. Legal accuracy: DPDP breach-report timing starts 13 May 2027 and sources disagree on penalties (Rs 200 vs 250 crore, UNVERIFIED). Mitigation: label drafts "for review", cite the clause, avoid penalty figures.
6. Claim risk: never claim accuracy or "replaces SOC"; Gartner puts AI SOC at 1 to 5% adoption.
7. Phishing realism/ethics: use fictional brands and numbers; do not use real bank logos or real victims.
8. Evidence gap: no Reddit corroboration was possible; pitch with government and survey sources (PIB, LocalCircles, Sophos) instead of "Reddit says".

## 6. Next steps if more evidence is wanted
- Allow reddit.com and techcommunity/dev.to hosts in the session network settings, then pull the quotes in 1.1 directly.
- Verify Google SecOps, Charlotte AI and Torq pricing on vendor sites.
- Open the top five overlapping repos (certin-sentinel, barbarika, sentinelbrief, Vigil, tarvia) to check feature overlap; `gh api repos/...` was blocked here.
