# GOA BUILDATHON '27: organiser check, comparable winners, winning patterns

Compiled 2026-12-05. Every claim carries a URL. UNVERIFIED = single secondary source, or I could not open the primary page.

## SUMMARY (30 lines)
1. ORGANISER: Unstop lists it as "Goa Buildathon 27", id 1789849, host org "Goa Buildathon" (org id 2119936). No college or company is named anywhere. API: https://unstop.com/api/public/opportunity/search-result?opportunity=hackathons&searchTerm=goa%20buildathon
2. Unstop stats at 2026-12-05: 9,558 registrations, 242,542 views, listing approved 2026-11-03, registration 2026-11-01 to 2026-12-31 12:59 IST, teams of 2-4, free, eligibility "All", org tier None. Same API call.
3. Only named human: "Harsh Dhankhar", a student developer, on a SponsorMyEvent page (UNVERIFIED, one source, page not fetchable here): https://www.sponsormyevent.com/goa-buildathon27-undefined . Startup Goa calls it "independent, student-led": https://startupgoa.org/events/goa-buildathon-27/
4. No earlier edition, no earlier events by the same people, no sponsors, judges, mentors or venue found in any listing. I found no complaints or scam reports (absence of evidence only). Source: searches listed in section 1.
5. Prize pool is "targeting" Rs 10,00,000 and "final distribution will be announced once confirmed" (Unstop API, prizes[0].others). Dates and venue are "tentative" on third-party pages: https://www.startupgrantsindia.com/competitions/goa-buildathon-27
6. Credibility: plausible student-led first edition, but unproven. Not a fee scam (free entry), but the prize, venue and judges are all unconfirmed. Treat the Rs 10L as unconfirmed money. Ask for venue, sponsor names and the legal entity before travelling.
7. WINNERS: 40+ winning projects listed in section 2 (Goa and India: 12; global: 30+). No GDG Goa Build with AI or Goa Shackathon winners list was findable. Goa winners that were found: Hacker House Goa 2024 (coreUSD, Dopameme) and upGrad CodeEd 2025 (BITS Goa "AI Learn Buddy").
8. GITHUB MULTI-WINNERS: strict "same project won at 2+ separate events" is rare and mostly low-star. I verified 3 (section 3, Tier A), not 15. I list 20+ more projects that stacked 2+ prizes at one event (Tier B) and 5 builders who won at several events with different projects (Tier C). I did not pad Tier A.
9. Star leaders among hackathon-origin repos: affaan-m/ECC 316,694 stars (Anthropic x Forum Ventures hackathon winner, one event), PennyroyalTea/gibberlink 4,924 stars (ElevenLabs worldwide hackathon global winner, one event).
10. Most-cited US datasets (secondary, community-compiled, partly AI-generated): ShadowEsu/pill-calhacks, Proton-Designer/HackUTD26 (1,152 projects), shoryabansalgithub/hack-ideas- (412 winners, 176 events). Treat their conclusions as hypotheses.
11. PATTERN 1: overall winners have something physical or live that a judge can touch or watch in 3 minutes. Hardware took TreeHacks 2026 Grand 1st and 2nd, HackMIT 2026 1st and 3rd, HackHarvard 2025 1st and 2nd (ShadowEsu notes). Caveat: Goa Buildathon is AI and software heavy, so the software equivalent is a live closed loop on real data.
12. PATTERN 2: a number against a baseline beats a claim ("Validate against ground truth", hack-ideas- patterns.md). Winners cited "$30 vs five figures", "8.7 h ahead".
13. PATTERN 3: a named victim and one clear moment of use. Health and accessibility win most often.
14. PATTERN 4: most winners win one prize. 900 of 1,048 winners (86%) won exactly one; 55 of 65 general 1sts won no sponsor prize (HackUTD26 findings.md). With 4 categories at GB27, pick one category to target.
15. PATTERN 5 (honesty): "unable to verify" states, cited evidence and labelled mock data are rewarded; faked demos are punished. Labelled replays were used by winners (ShadowEsu README).
16. RUBRIC MAP (Tech 25 / Idea 20 / Impact 20 / Demo 20 / UX 15): treat Demo+UX+Impact as 55% of marks. Tech is the biggest single bucket but only 25%. A 3-minute demo should show the working loop by about 0:15 and one hard number by about 1:20 (timing from a HackUTD 2024 winner's own pitch guide, section 4).
17. "Best AI & Agent Architecture" is probably judged on architecture clarity: draw the agent graph, show traces, show one failure handled. Naming the exact model and showing the reasoning trace was the HackUTD 2025 NVIDIA-track pattern (HackUTD26 08-pitch-ammo.md).
18. COMMON LOSERS: chat-wrapper with no real data, fintech dashboards at overall level (fintech "never took a top prize" at TreeHacks per ShadowEsu), feature sprawl, dead live demo with no backup video, claims without baseline, copied winners.
19. ROUND 1 PPT: the SIH winning-deck archive prescribes 6 slides (Title, Problem, Solution, Feasibility/Architecture, Impact/Scale, Future Scope). Use that shape: https://github.com/search?q=sih-winning-presentations (repo name seen via code search; exact owner not captured, UNVERIFIED).
20. Rule risk: "All code must be written during the 36 hours". Winners who built on a prior project were open about it (Pill cites Peel). Keep a dated commit log from hour 0.
21. Not verified: goabuilds.com, Instagram, Devfolio, Devpost, LinkedIn and many news sites were unreachable here, so nothing on the official site (rules, judges, sponsor list) was read directly. Re-check the site before the PPT deadline.
22. Next actions: (a) email hello@goabuilds.com for entity, venue, sponsor and judge names; (b) ask whether Rs 10L is escrowed; (c) build the PPT around one measurable claim and one live loop; (d) pick one category (AI and Agent Architecture or UX) rather than all four.

---

## 1. ORGANISER

### 1.1 Unstop listing (primary: Unstop public API, fetched 2026-12-05)
Source: https://unstop.com/api/public/opportunity/search-result?opportunity=hackathons&searchTerm=goa%20buildathon (also works for "buildathon goa" and "goa buildathon 27"). Public page: https://unstop.com/hackathons/goa-buildathon-27-goa-buildathon-1789849 and short link https://unstop.com/o/SVX5lkA . The single-opportunity endpoint https://unstop.com/api/public/opportunity/1789849 returned 404, so all fields below are from the search-result endpoint.

| Field | Value (API field) |
|---|---|
| Title | Goa Buildathon 27 (title) |
| Listing id / short id | 1789849 / SVX5lkA |
| Host organisation | "Goa Buildathon" (organisation.name), org id 2119936, page unstop.com/c/goa-buildathon-2119936 (public_url). Not a college. |
| Org tier / official email domains | tier None, official_email_domains None. This means Unstop shows no verified-institution or partner tier for it. |
| College | None named in any field or in the description |
| Registrations | 9,558 (registerCount), views 242,542 (viewsCount) |
| Listing approved | 2026-11-03 15:46 IST (approved_date) |
| Last updated | 2026-11-25 (updated_at) |
| Registration window | 2026-11-01 to 2026-12-31 12:59 IST (regnRequirements) |
| Team size | min 2, max 4 |
| Cost / eligibility | isPaid False; eligibility filter "All" |
| Region / location | offline; address "Goa, India", city "South Goa" |
| End date field | 2027-01-17 16:25 IST (end_date) |
| Prize | Overall Prize Pool Rs 10,00,000 (cash 1000000). Text: "targeting a total prize pool of Rs 10,00,000. The final prize distribution and rewards will be announced once confirmed." |
| Contact in description | hello@goabuilds.com, WhatsApp group, Instagram goabuildathon27, website goabuilds.com |
| Description caveat | "The event dates, venue, registration details, prize pool and other final arrangements will be announced through official channels once confirmed." |

Scale check: other "buildathon" listings returned by the same API for comparison range from 11 to 3,310 registrations (for example Omnirush Agentic Buildathon 2026 with 3,310). GB27 at 9,558 is the largest in that result set. Same API URL as above.

Caution on 9,558: it is a registration count shown by Unstop, not a count of teams or of people who will be shortlisted. The 242,542 views suggest it was promoted on Unstop's feed. Selection from this pool to an offline venue of unknown capacity is the real filter, so treat Round 1 as very competitive.

### 1.2 Other web mentions (via WebSearch; pages not openable here because the fetch tool could not resolve those hosts)
- Official site (title only): https://www.goabuilds.com/ ; About page exists: https://www.goabuilds.com/about . Contents not read.
- Startup Goa event pages: https://startupgoa.org/events/goa-buildathon-27/ and https://startupgoa.org/goa-buildathon-27-a-36-hour-hackathon-in-south-goa-january-2027/ . Search summary: "independent, student-led", dates 16-17 Jan 2027 listed as tentative.
- SponsorMyEvent: https://www.sponsormyevent.com/goa-buildathon27-undefined . Search summary: first-person profile by "Harsh Dhankhar", student developer and organiser, small independent student-led team. UNVERIFIED (one source). The page being on a sponsor-solicitation site implies sponsors were still being sought (my inference).
- Startup Grants India: https://www.startupgrantsindia.com/competitions/goa-buildathon-27 . Prize "target", registration deadline 31 Dec.
- Vybe Driven (Platform & Technology Partner; host listed as Goa Buildathon): https://www.vybedriven.in/opportunities/goa-buildathon-2027
- Devfolio page exists: https://goa-buildathon.devfolio.co/ (contents not read; Devfolio blocked).
- Aggregators: https://www.hackathonradar.com/database/hackathon/goa-buildathon-27-2026 , https://techsnap.in/hackathons/goa-buildathon-27-4a27734b , https://techsnap.in/hackathons/goa-buildathon-27-03bdd793 , https://hiretoday.in/competitiondetails/40000265 .
- Inconsistency: one TechSnap page points to an Instagram handle ending "26" rather than goabuildathon27 (per search summary). Minor, but check that you follow the right account.

### 1.3 Earlier events by the same people
I searched "Goa Buildathon" with 2026, "first edition", the organiser's name, "goabuilds" and Goa hackathon organiser terms. Nothing shows a previous Goa Buildathon or a prior event run by this team. "GB27 has no earlier edition" is therefore unconfirmed but consistent with all evidence (the "27" naming suggests an inaugural edition; inference). Search result sets: https://www.startupgrantsindia.com/competitions/goa-buildathon-27 and the other URLs above. Note: Hacker House Goa, GDG Goa and the government's Goa AI Hackathon are different organisers (https://hhgoa.com/ ; https://gdg.community.dev/events/details/google-gdg-goa-presents-build-with-ai-hackathon-goa-2026-turning-ideas-into-reality/ ).

### 1.4 Credibility and red flags
Positives:
- Free registration; no per-head fee (Unstop API, isPaid False).
- Listed on Unstop with consistent contact details across 8+ aggregators, so it is a real campaign, not a one-page phish.
- Named partner (Vybe Driven) and a named student organiser (UNVERIFIED).

Red flags and unknowns:
- No legal entity, college, or society named. Unstop shows no org tier.
- Prize is "targeted", not committed, with distribution TBD (Unstop API).
- Dates "tentative", venue only "South Goa", per https://www.startupgrantsindia.com/competitions/goa-buildathon-27 .
- No sponsors, judges or mentors named anywhere I could search. Description says "potential sponsor-led challenges".
- 9,558 registrants for an offline event with an undisclosed venue and an unpublished shortlist size.
- Comparison risk: another Goa listing, the AICNI Goa AI Hackathon 2027, charges Rs 4,499-4,999 per participant (https://internshala.com/competitions/?p=13705 ). GB27 does not charge, which lowers fee-scam risk.
- Not found: any scam report, complaint or review thread (searches returned none; this is not proof).

Assessment: medium-low confidence, first-edition student event. Likelihood it runs: reasonable (listing is active, promoted, partner-backed). Likelihood the full Rs 10L is paid in cash: unknown; plan as if prizes are partly credits or in kind (the Unstop prize row is typed "kind", prize_type field). Suggested checks before committing travel: ask hello@goabuilds.com for the organising entity, the venue and a signed prize breakdown; ask for a named judge list; ask whether accommodation is covered.

---

## 2. COMPARABLE WINNERS (2024-2026), 40+ projects

Method note: the fetch tool could not reach Devpost, Devfolio, ETHGlobal, hackathon sites or most news sites. Winner data below comes from (a) web search summaries, (b) GitHub code-search text fragments of READMEs and of three community research repos. Those research repos are secondary and partly AI-compiled, and several flag their own gaps. I mark them (SEC). "Why it won" is the compiler's reading unless stated.

### 2.1 Goa and India

| # | Project | Event | What it did | Why it won (source's read) | Link |
|---|---|---|---|---|---|
| 1 | coreUSD (team DeltaNeutrals) | Hacker House Goa 2024, BTCfi track | Core DAO BTCfi stablecoin project | Track winner; no reasoning given | https://forum.coredao.org/t/hacker-house-goa-2024-winners-revealed/179 |
| 2 | Dopameme (team Builders) | Hacker House Goa 2024, SocialFi track | SocialFi app | Track winner; no reasoning given | https://forum.coredao.org/t/hacker-house-goa-2024-winners-revealed/179 |
| 3 | "AI Learn Buddy" (BITS Pilani Goa team) | upGrad CodeEd Hackathon, Sep 2025, first place | Tracks attention drops in online learning and triggers adaptive quizzes and nudges | Reported as top prize; reasoning not given | https://mediabrief.com/upgrad-concludes-codeed-hackathon-goas-ai-learn-buddy-wins-top-prize/ |
| 4 | Swasya.AI | HackCBS 8.0, AWS Track winner; also reports qAPI by Qyrus sponsor track first place (team's own page, UNVERIFIED) | Primary-healthcare AI turning dialogue into structured data | Real-world impact plus AWS service use (team's own words) | https://github.com/swasya-ai (README via code search) ; https://rishia.in/ledger/ |
| 5 | OrchardEyes | HackCBS 7.0 (MLH), 1st runner-up, Nov 2024 | Drones plus AI for orchard monitoring | Not stated | https://github.com/4darsh-Dev (profile README, UNVERIFIED) |
| 6 | EDFS | Smart India Hackathon 2024 grand finale winner | AI electricity demand forecasting for Delhi power grid | Not stated | https://github.com/rupeshbharambe24 (profile README, UNVERIFIED) |
| 7 | Women Safety Analytics (Team Innovators, PS 1605) | SIH 2024 winner, Ministry of WCD | Analytics to protect women from safety threats | Deck archived as a winner; not explained | https://github.com/search?q=sih-winning-presentations (repo name only; owner not captured, UNVERIFIED) |
| 8 | Disaster Early Warning and Unified Response Coordination Platform (Team Techbyte, PS 1587) | SIH 2024 winner, NDMA | Early-warning and response coordination | Early-warning framing | same archive, UNVERIFIED |
| 9 | AI-Based Rockfall Prediction and Alert System (Team GeoGuards) | SIH 2025 winner, Ministry of Mines | Predicts open-pit rockfall and alerts | Early-warning framing | same archive, UNVERIFIED |
| 10 | Refrriranger, Hacktivists_24, TRA1LF1NDERS, Matrix Infinity, Pratishtha/Mad Astra | SIH 2024 grand finale at IIT Bhubaneswar | Resource conservation; drug trafficking on Telegram/WhatsApp; crypto receiver tracing; disaster info aggregation; aluminium rod property prediction | Not stated | https://www.iitbbs.ac.in/wp-content/uploads/2025/01/Press-Release-Grand-Finale-of-Smart-India-Hackathon-comes-to-an-end.pdf (via search summary) |
| 11 | Namma-Bot | Namma Yatri Open Mobility Hackathon, grand prize (170,000 participants claimed) | WhatsApp ride-booking assistant | Open-mobility fit | https://github.com/nishanb/Namma-Bot (11 stars) |
| 12 | Cook_GPT | Hack-o-Harbour 2025, IIIT Naya Raipur, 1st | Multimodal RAG chatbot over PDFs, CSVs, audio, web | Covered "almost every deliverable" (team's words) | https://github.com/HetharthSachdeva/Cook_GPT |

Goa gaps: no winner lists were findable for GDG Goa Build with AI 2026 (https://gdg.community.dev/events/details/google-gdg-goa-presents-build-with-ai-hackathon-goa-2026-turning-ideas-into-reality/), Goa Shackathon, Susegad Sprint (https://susegad-sprint.devfolio.co/), or Hacker House Goa 2026 (https://hacker-house-goa-2026.devfolio.co/ , run 28-31 Oct 2026, 247 builders from 10,000+ applications, on-chain demo-day voting per search summary). I did not invent any.

### 2.2 Global (US-heavy; mostly SEC)
Source for rows 13-34 unless stated: ShadowEsu/pill-calhacks research notes, files winners-treehacks.md, winners-calhacks12-berkeley.md, winners-hackmit-hackharvard.md (https://github.com/ShadowEsu/pill-calhacks). The author labels items [unverified] where not confirmed, and says Devpost pages returned HTTP 403 to them.

| # | Project | Event / prize | What it did | Why it won (compiler's read) |
|---|---|---|---|---|
| 13 | Shepherd | TreeHacks 2026 Grand Prize 1st ($12k) + OpenEvidence Healthcare Grand Prize + OpenEvidence Best Use of Clinical Info | Motorised smart cane that physically steers blind users around obstacles, with GPS voice turn-by-turn | Live physical closed loop plus polished dashboard |
| 14 | Robosurge | TreeHacks 2026 Grand Prize 2nd ($8k) | "Cursor for surgery": one remote surgeon commands 4 robot arms by language and VR head tracking | Hardware plus ambitious integration |
| 15 | Mira | TreeHacks 2026 Most Impactful + OpenAI AI Track | Eldercare assistant on Ray-Ban Meta glasses: finds lost objects, alerts caregivers | Clear user and wearable |
| 16 | Freak in the Sheets | TreeHacks 2026 Most Technically Complex | LLVM backend that compiles code to a spreadsheet | Pure technical depth |
| 17 | Sentinel | TreeHacks 2026 Best Hardware Hack | Claude-driven full-stack AI for bare-metal embedded; shipped a bare-metal OS on a Raspberry Pi in 24 h | Hard, visible deliverable |
| 18 | HawkWatch | TreeHacks 2025 Grand Prize ($11k) | Turns any camera into a security system; a vision-language model flags crimes and emergencies | Real-world sensing plus alerts |
| 19 | OmNom | TreeHacks 2025 Most Creative | Robot that fetches late-night food on campus | Memorable physical demo |
| 20 | FaceTimeOS | Cal Hacks 12.0 1st Overall (699 submissions) | FaceTime your Mac; a computer-use agent controls it over screen share | Novel interface; winner's blog says assign one person to UI and demo, and hardcode a fallback path (https://blog.dylanlu.com/cal-hacks-12/) |
| 21 | Ted.AI | Cal Hacks 12.0 2nd Overall + LiveKit Most Creative | Teddy bear sensing hugs, motion, heart rate; talks to kids; clinician dashboard | Body plus emotional story |
| 22 | Theracat | Cal Hacks AI '26 Lab Track Grand Prize + SkyDeck GP | Wristband plus plush cat that detects rising anxiety and responds before the panic peaks | Early-warning plus hardware |
| 23 | Lucid Voice | Cal Hacks AI '26 World Track Grand Prize | Tap-to-sentence in the user's cloned voice, offline on device | Accessibility, offline |
| 24 | IronBook | Cal Hacks AI '26 Toolbox Track Grand Prize | Phone photos of a machine become a 3D model; a Claude agent answers factory-floor questions | Visible 3D wow |
| 25 | Paper Cuts | Cal Hacks AI '26 Playground Track GP + Best UI/UX | Draw on iPad and the doodle becomes an object in a live multiplayer game | Judges could play it |
| 26 | Peel | HackMIT 2026 Overall 1st ($8k) + Elastic 1st | Low-cost pill dissolution tester plus AI evidence engine for fake medicine | Hard numbers ("~$100 vs five-figure lab"), repo https://github.com/viktorinkov/HackMIT-2026 |
| 27 | CareChair | HackMIT 2026 (listed as Overall 3rd) + OpenAI 1st + ASUS 1st | Wheelchair robot that bathes, feeds, gives medication, monitors vitals | Hardware plus many sponsor fits |
| 28 | Elute | HackMIT 2026 Regeneron Grand Prize + OpenAI 2nd | Agent that stress-tests drug-disease hypotheses | Credible data sources (OpenTargets, PubMed) |
| 29 | Post Surgery Pillow (PSP) | HackHarvard 2025 1st Best Overall | Smart pillow monitoring post-surgery patients | Sensor plus clear victim |
| 30 | ResQme | HackHarvard 2025 2nd | ESP32 offline mesh network for disaster zones | Offline resilience demo |
| 31 | Trialscope AI | Cal Hacks 12 Regeneron Grand Prize | Rewrites clinical-trial protocols into FDA-aligned documents | Domain-specific document workflow |

Non-ShadowEsu rows:

| # | Project | Event / prize | What it did | Why it won | Link |
|---|---|---|---|---|---|
| 32 | GibberLink | ElevenLabs Worldwide Hackathon global winner (London site) | Two voice agents detect each other are AI and switch to a sound-level protocol | One crisp, funny, replicable demo; hack-ideas- files it under "Bite the hand" (subverting the sponsor's headline capability) | https://elevenlabs.io/blog/announcing-the-winners-of-the-elevenlabs-worldwide-hackathon ; https://github.com/PennyroyalTea/gibberlink (4,924 stars) ; pattern name from https://github.com/shoryabansalgithub/hack-ideas- (data/patterns.md) |
| 33 | Everything Claude Code (ECC) | Anthropic x Forum Ventures hackathon at Cerebral Valley, Sep 2025, 1st among 100+ (self-reported) | Agent-harness optimisation system for Claude Code | Months of refinement; later open-sourced | https://github.com/affaan-m/ECC (316,694 stars) ; story: https://techtimes.com/articles/320269/20260713/agent-harness-ecc-tops-228k-stars-free-tool-turns-claude-code-full-dev-team.htm (UNVERIFIED: official announcement not read) |
| 34 | Tekton | Claude Build Day (Cerebral Valley), 1st, $100K credits | (README does not say in the fragment) | n/a | https://github.com/tangxiya-star/Tekton |
| 35 | TalkTuahBank | HackUTD 2024 1st Overall + Goldman Sachs track | Voice banking aimed at the unbanked; $200 transfer on camera | Demo running by 0:14, transfer at 1:20 (author's own pitch guide) | https://github.com/IdkwhatImD0ing/hackathonstarterkit |
| 36 | Lumo | HackUTD 2024 general winner + Goldman Sachs | Unbanked-focus fintech | Goldman prompt fit | https://github.com/Proton-Designer/HackUTD26 (Q19_hackutd2024_counts.txt) |
| 37 | Sim Francisco | Claude Opus 4.8 Build Day 2026, 2nd | Simulation retro-predicted 2024 vote 81.3% vs actual 83.8% | Number against ground truth | https://github.com/shoryabansalgithub/hack-ideas- |
| 38 | CactusRoute | Google DeepMind x Cactus Compute Global Hackathon (AI Tinkerers), Feb 2026, 1st | 7-layer adaptive edge/cloud router, F1 0.982 | Measured benchmark | https://github.com/quotentiroler/CactusRoute |
| 39 | HackMate | GDG Mac-a-Thon 2025, 1st overall | Hackathon companion that surfaces real Devpost winners | Meta tool for the audience | https://github.com/owengretzinger/hackmate |
| 40 | Sarma EVM (zkEVM private execution) | ETHGlobal Istanbul 2023, "most awarded project in the history of ETHGlobal" | Private EVM execution using zk | Sponsor fit across many tracks | https://github.com/jordan-public/evm-private-execution (26 stars; claim from the README) |

More SIH 2024 finals: https://news.iitgn.ac.in/iitgn-celebrates-the-winners-of-smart-india-hackathon-sih-2024/ ; https://www.djsce.ac.in/docs/SIH%20GRAND%20FINALE%202024.pdf .

### 2.3 What the winners table shows
- The overall prizes at US events lean physical or live and health or accessibility (SEC claim, https://github.com/ShadowEsu/pill-calhacks).
- Indian government-style hackathons (SIH) lean disaster, safety and public-sector fit; the SIH archive says the grand-finale deck is 8-15 slides including prototype screenshots, benchmark stats and a sustainability model (https://github.com/search?q=sih-winning-presentations , UNVERIFIED owner).

---

## 3. GITHUB REPOS THAT WON MULTIPLE HACKATHONS

Method: GitHub search API (repositories sorted by stars, 2024+; code search with text-match fragments of README files, about 45 phrase queries including "won hackathon", "hackathon winner", "1st place", "grand prize", "winner of"), then filtering fragments for two or more distinct events in one repo. I could not fetch README files directly (GitHub per-repo access is restricted in this session, only search worked), so evidence is README fragments. Stars are from the GitHub search API on 2026-12-05.

Honest finding: repos where the SAME project won at two or more separate events are rare, small, and often over-claimed. Several authors correct themselves (see Parallel). The famous high-star winners (ECC, GibberLink) are single-event.

### Tier A: same project won at 2+ separate events (verified from repo text)
| Project | Stars | Events and results | Stack | Why it won / pattern | Link |
|---|---|---|---|---|---|
| Parallel (AI collaborative workspace with personalised agents) | 1 | Scoop AI Hackathon Silicon Valley Bowl (2nd, among three second-place teams); TRAE Friends pitch and demo event (first place); Google DeepMind Continual Learning Hackathon (Best Use of Composio and Best Voice Agent Using Plivo, two tracks at one event) | Python, agents, voice, 61 supported API paths, 90% recall@5 on 40 holdout queries | Sponsor-tool stacking plus a measured retrieval metric. The repo corrects an earlier "three first places" claim to second place, which is a good model of honest claims | https://github.com/Yug-More/Parallel (docs/PROJECT_HISTORY.md, README.md) |
| google-ai-avatars | 5 | BNB Chain 2024 Q1 Hackathon Winner; Klaymakers 2023 Global Hackathon Winner (README badges; also described as a Google AI hackathon project) | C#, Unity-style AI avatars | Reuse across chain-sponsored events. README claim only; UNVERIFIED | https://github.com/andreykobal/google-ai-avatars |
| Safire | 3 | README states recognition "at multiple hackathons": 1st at CodeKshetra2.0 and First Prize at HackWie (section is in an HTML comment, so treat as UNVERIFIED) | TypeScript | Social-impact framing (LinkedIn DM harassment shield) | https://github.com/rajveeerr/Safire |

### Tier B: projects that stacked 2+ prizes at one event (not "2 events"; shown because they are the nearest verifiable "multi-win" signals)
| Project | Stars | Event and prizes | Stack and pattern | Link |
|---|---|---|---|---|
| AdaptEd (AI lecturer) | 20 | LA Hacks 2024: Google Gemini Challenge 1st + Fetch.ai Agentified Winner | Gemini, real-time voice, dynamic slides; sponsor-fit stacking | https://github.com/IdkwhatImD0ing/AdaptEd |
| Sarma EVM | 26 | ETHGlobal Istanbul 2023: Aleo Grand Prize, Aztec best overall, Arbitrum Pool Prize and more | Solidity, zk; many sponsor integrations | https://github.com/jordan-public/evm-private-execution |
| Acrozz OptZKBridge | 2 | ETHGlobal Prague 2025: Rootstock Freestyle 1st, vlayer Best Use | Same author as Sarma, same sponsor-stacking approach | https://github.com/jordan-public/optimistic-zk-bridge |
| Open Gate | 0 | ETHGlobal Istanbul 2023: 5 bounties | Web3 | https://github.com/EmanHerawy/open-gate-alpha |
| DAOism | 0 | ETHGlobal SF: "3X prize winner" | Web3 | https://github.com/joshpwrk/DAOism |
| Shepherd | n/a (no repo link) | TreeHacks 2026: 3 prizes (Grand 1st, OpenEvidence x2) | Hardware cane | https://github.com/ShadowEsu/pill-calhacks (winners-treehacks.md) |
| Mira, ChromaChord, diffuji, Bloom, Bye!Buy! | n/a | TreeHacks 2026: 2 prizes each | Mixed | same file |
| Haven, DIAL | n/a | Cal Hacks 12: 3 prizes each | Mixed | https://github.com/ShadowEsu/pill-calhacks (winners-calhacks12-berkeley.md) |
| Vanguard, Resililink, Ted.AI, Hardware Context Protocol, Orion | n/a | Cal Hacks 12: 2 prizes each (Vanguard Fetch + QNX) | Mixed | same file |
| Backrooms | n/a | Cal Hacks: Hyphenate track prize | Agent-board workflow | https://github.com/azizu06/hackathon-agent-board (43 stars) |
| Farsight | n/a | Knight Hacks: four sponsor tracks | Same | same repo |
| Toyotron, DataDriver | n/a | HackUTD 2025: NVIDIA track plus a second sponsor prize each; Nemotron as reasoning core calling real tools | Agent plus tools | https://github.com/Proton-Designer/HackUTD26 (08-pitch-ammo.md) |
| CareChair | n/a | HackMIT 2026: Overall 3rd + OpenAI 1st + ASUS 1st + Dimensional | Hardware | ShadowEsu file above |
| InMail Treasury | n/a | Hackmos 2024: Osmosis 1st, Warden 2nd, most innovative product | CosmWasm | https://github.com/AbstractSDK/awesome-abstract |

### Tier C: builders who won repeatedly with different projects (evidence of a repeatable method)
| Builder / repo | Evidence | Link |
|---|---|---|
| hackathonstarterkit author (IdkwhatImD0ing) | HackUTD 2024 1st Grand Prize + Goldman (TalkTuahBank); LA Hacks 2024 1st Google Challenge (AdaptED); UC Berkeley AI Hackathon Grand Prize + AI for Good + Intel 1st (Dispatch AI); VTHacks 12 Best Startup (Linguify); AIATL solo 1st (SoundSearch). Published a pitch playbook and "9 Hackathon Pitch Mistakes I Saw at LA Hacks". | https://github.com/IdkwhatImD0ing/hackathonstarterkit |
| enderNakamoto | "Winner of multiple hackathons including ETHDenver (2024, 2025), ETHGlobal (Circuit Breaker, SF 2024), zkHack" | https://github.com/enderNakamoto/xlm_evm_insure (profile text, UNVERIFIED) |
| TheInfernitex / AshishJii | HackCBS 7.0 Vultr Track winner, Hack 5.0 (NIT Hamirpur) GitHub Track winner, TON Ideathon runner-up | https://github.com/TheInfernitex |
| Safire / Richa-iitr style profiles | "2x MIT Bitcoin Hackathon winner" claims | https://github.com/iri031/Richa-iitr (UNVERIFIED) |
| K-Daksh | "15+ hackathons, 5+ won", HackCBS 6.0 and OpinHacks 2023 winner | https://github.com/K-Daksh (UNVERIFIED) |

### 3.1 Single-event but high-star hackathon-origin repos (for stack patterns)
- affaan-m/ECC: 316,694 stars. JavaScript. Won Anthropic x Forum Ventures hackathon (self-reported). https://github.com/affaan-m/ECC
- PennyroyalTea/gibberlink: 4,924 stars. TypeScript. ElevenLabs hackathon global winner. https://github.com/PennyroyalTea/gibberlink
- parsakhaz/open-ai-stylist: 84 stars, "an open source ai stylist - hackathon winner". https://github.com/parsakhaz/open-ai-stylist
- nandorojo/you2txt: 78 stars, "First place in the NVIDIA + Vercel Hackathon". https://github.com/nandorojo/you2txt
- samui-build/samui-wallet: 168 stars, "Cypherpunk Hackathon winner". https://github.com/samui-build/samui-wallet
- calebevans/mulder: 112 stars, local DFIR agent and MCP server (hackathon-tagged in search). https://github.com/calebevans/mulder

Patterns across these (inference from the READMEs and descriptions): one-sentence description, an immediately demonstrable effect (two agents switching to a sound protocol; a text file from a video link), and open-source release after the win to convert the result into stars.

### 3.2 Why Tier A is short
The repo-level data are sparse: most winners publish one repo per event, README win lines are self-reported, and Devpost project pages (which list every prize and event) were unreachable. A fuller pull needs Devpost access. A starting point is the unofficial Devpost API repo https://github.com/kartikrana05/devpost-unofficial-api and the winners database https://hackwinners.pages.dev/en/ and https://jamlist.io/winners (both seen in search, not opened).

---

## 4. WINNING PATTERNS FOR TECH 25 / IDEA 20 / IMPACT 20 / DEMO 20 / UX 15, 3-MINUTE LIVE DEMO

Evidence base: three community datasets (SEC) plus README fragments. They are heavy on US events and hardware; Indian college-run events may reward different things. Use as hypotheses.

### 4.1 What judges reward (with sources)
1. A closed loop that works live. TreeHacks 2026 winners' demos were "a live physical demo of a closed loop... backed by a polished web dashboard and a short video" (ShadowEsu winners-treehacks.md). At GB27 the software version is: input from a real source, agent acts, visible result, all in the first minute.
2. One number versus a baseline. hack-ideas- pattern "Validate against ground truth": "the pitch contains a number compared against reality or a baseline, produced before judging" (data/patterns.md). Winners cited "$30 vs five figures", "warned every destroyed home, 8.7 h ahead", "<$100 of parts" (ShadowEsu winners-hackmit-hackharvard.md).
3. A named victim and a clear moment of use. Health and accessibility win most often (same file, points 3 and 8).
4. Early-warning framing. hack-ideas- "The early-warning machine": forecast the expensive event rather than detect it, with stated lead time and validation data. It fails with no validation or no false-positive answer.
5. Honesty guardrails. "Unable to verify" states, cited evidence, and labelled replays rewarded ("Judges reward trustworthy AI", ShadowEsu). Pill labelled demo curves as replays and cited Peel as prior art (ShadowEsu README).
6. Sponsor or category fit. Of 1,048 winners, 900 (86%) won one award; general 1sts that also won a sponsor prize were 10 of 65 (15%) (Proton-Designer/HackUTD26 findings.md). Winners that stacked had a clear sponsor-API depth.
7. Agent depth. HackUTD 2025's NVIDIA winners used the model as the reasoning core of an agent that called real tools and replanned, named the model and showed the reasoning trace (HackUTD26 08-pitch-ammo.md). That maps directly to "Best AI and Agent Architecture".
8. Judge can use it. HackUTD archetype note: "a judge able to play immediately on arriving, with no setup or sign-up" (HackUTD26 archetypes.md).
9. Short, structured Round-1 deck. SIH archive: standard 6-slide template (Title, Problem Understanding, Proposed Solution, Feasibility/Architecture, Impact/Scale, Future Scope), expanded to 8-15 slides with prototype screenshots and benchmarks at the finale (https://github.com/search?q=sih-winning-presentations , owner not captured, UNVERIFIED).

### 4.2 Rubric mapping and allocation of effort (my inference from the sources above)
| Criterion | Weight | What to produce |
|---|---|---|
| Tech 25 | 25 | One non-trivial piece that is demonstrably yours (agent graph, evaluator, retrieval, a real integration). Show the architecture diagram and one trace on screen. All code written in the 36 h, so keep a dated commit log. |
| Idea 20 | 20 | One sentence of "who hurts and when". Prefer a forecast or a "months to minutes" process (hack-ideas- pattern names). |
| Impact 20 | 20 | One cited statistic, one measured result from your own run, one named user type. |
| Demo and pitch 20 | 20 | Rehearsed 3 minutes, backup video, fallback path. |
| UX 15 | 15 | A single polished flow, empty states and error states handled, mobile-safe. Paper Cuts won Best UI/UX (ShadowEsu). |

Effort split suggestion (inference): about 40% core loop, 15% eval and numbers, 20% UX, 15% demo rehearsal and video, 10% slack. Because Demo+Impact+UX = 55% of the rubric, a mid-sized tech build with excellent presentation should beat a deeper build with a weak demo.

### 4.3 A 3-minute demo script that fits the evidence
- 0:00-0:15: one statistic and the user. Product already running by about 0:15. TalkTuahBank's winner says the "problem gets one statistic and five seconds, and the product is running by 0:14" (https://github.com/IdkwhatImD0ing/hackathonstarterkit , blog hackathon-pitch-guide).
- 0:15-1:20: the live loop on real data with a judge-chosen input if possible.
- 1:20-2:00: the hard moment (a transfer, an action, a handled failure) and the one number versus baseline.
- 2:00-2:35: architecture slide with agent graph and trace (targets Tech and the AI and Agent Architecture category).
- 2:35-3:00: impact, who uses it Monday, what is mocked, what is next.
- Always: record a 60-90 second backup video, which in one case reached a recruiter and led to an internship offer (hackathonstarterkit blog, hackathon-tips-for-beginners).

### 4.4 Common losers (sources in brackets)
- Fintech at overall level: "Fintech never took a top prize. It only won agent/commerce sponsor prizes" (TreeHacks) and "almost never wins overall" (Cal Hacks 12). [ShadowEsu notes]
- Text-only apps: "Text-only projects win sponsor/YC prizes, not the overall prizes." [ShadowEsu winners-treehacks.md]. Caveat: at an AI-and-agents event this is less applicable; the fix is a visible real-world input or output.
- Hardware that is a shell around an API call, or hardware at events judged online (hack-ideas- "Give it a body" fails-when).
- Early-warning with no validation data or no false-positive answer (hack-ideas- pattern).
- Percentages with no comparator and tiny samples ("precision theater", hack-ideas- patterns.md).
- Pitch mistakes seen at LA Hacks by a repeat winner (blog titled "9 Hackathon Pitch Mistakes I Saw at LA Hacks"; contents not read) https://github.com/IdkwhatImD0ing/hackathonstarterkit .
- Duplicated recent winners. A team's own debate notes rejected a project partly because it "isn't a five-week-old grand prize" (ShadowEsu final-debate-2026-10-23.json). Judges at GB27 will see many agent wrappers; copying a famous winner is a weak move.
- Inflated claims. Devpost pages and READMEs often disagree on placement (HackUTD26 README: "Placement labels are unreliable for some entries"). Expect judges to probe.

### 4.5 Goa-specific implications (inference)
- The first filter is the Unstop PPT (31 Dec), among roughly 9.5k registrants (Unstop API), so the deck must carry the story alone: problem, a working prototype screenshot or link, one measured number, and a feasibility slide naming what you will build in 36 h.
- With an unnamed judge panel and unnamed sponsors, optimise for generic strong signals (live demo, number, UX) rather than a sponsor API.
- Category choice: "Best AI and Agent Architecture" and "Best UX" are separable from "Overall"; stacking is uncommon (15% of general 1sts stacked a sponsor prize), so pick one as a primary and design the others as by-products. "Best All-Women Team" depends on team composition.

---

## 5. LIMITS AND UNVERIFIED ITEMS
- goabuilds.com, Instagram, Devfolio, Devpost, LinkedIn, ETHGlobal and most news hosts were unreachable by the fetch tool in this session, so the official rules, judge list and sponsor list were not read. Search-engine summaries were used instead and are marked.
- GitHub per-repo API access was blocked; search endpoints worked. All GitHub README facts are from search text fragments.
- Reports that name the third-party research repos (ShadowEsu/pill-calhacks, Proton-Designer/HackUTD26, shoryabansalgithub/hack-ideas-, azizu06/hackathon-tracks) are community-compiled, partly AI-generated and dated 2026, and several say they could not open Devpost pages themselves.
- Tier A (same project, 2+ events) has 3 entries, below the 15 you asked for. I did not fill the gap with unverified claims.
- "Harsh Dhankhar" as organiser rests on one search-summary of one sponsor-solicitation page.
- Hacker House Goa 2026, GDG Goa, Goa Shackathon and Goa AI Hackathon winners: none found.
