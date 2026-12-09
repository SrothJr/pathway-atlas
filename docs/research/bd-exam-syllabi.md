# Bangladesh exam syllabi with ICT content (official sources only)

- Accessed: 2026-12-10 (every URL below, unless noted).
- Scope: the computer/ICT parts of Bangladesh government and state-bank recruitment exams: BCS, bank IT posts, and ICT Division / DoICT / BCC posts. We record only facts (subject names, marks, topic headings in our own words) and the official link. This file copies no question papers and no long syllabus text.
- Method: official pages only (bpsc.gov.bd, bb.org.bd / erecruitment.bb.org.bd, ictd.gov.bd, doict.gov.bd, bcc.gov.bd, bangladesh.gov.bd). Official PDFs were opened in a throwaway scratch folder, read, and not kept. Nothing was added to the repo except this file. Web searches used generic terms only.
- Verdict scale: same as [prep-sources-survey.md](prep-sources-survey.md) section 2. **GREEN** = an open license allows reuse. **YELLOW** = fine to link and to state facts in our own words, but do not store content. **RED** = do not use. In this file the verdict answers one narrow question: "may we state facts in our own words and give a link?"
- "UNVERIFIED" means no official page confirmed the claim, or the page failed to load. It says nothing about the license.
- This is not legal advice.

## Terms used

| Term | Meaning |
|---|---|
| **BCS** | Bangladesh Civil Service. Its recruitment exam is run by the **BPSC** (Bangladesh Public Service Commission). |
| **Cadre** | One of the 26 permanent branches of the civil service (for example Administration, Police, General Education). "General" cadres take the general papers. "Technical/professional" cadres replace some papers with a 200-mark subject paper tied to the post ("post-related"). |
| **Non-cadre** | Government posts that are not part of a cadre (grades 9 to 13). BPSC also recruits for these, under a separate policy. |
| **MCQ preliminary** | The first-round screening test made of multiple-choice questions. Only those who pass it sit the written exam. |
| **Negative marking** | Marks are subtracted for each wrong MCQ answer. |
| **BSCS** | Bankers' Selection Committee Secretariat. An office inside Bangladesh Bank that recruits officers for 14 state-owned banks and financial institutions. |
| **DoICT / BCC** | Department of ICT and Bangladesh Computer Council, both under the ICT Division. |

## 1. Summary

The BCS exam is well documented on bpsc.gov.bd. The old 404 happened because BPSC moved to a new site layout: syllabus PDFs now sit behind `/pages/...` pages and are hosted on government object storage. The **BCS preliminary** has a **Computer and Information Technology** subject worth **15 of 200 marks** (10 computer, 5 IT). The **general-cadre written exam** has a 25-mark computer/IT part inside the 100-mark *General Science and Technology* paper. The **written syllabus** also has two 200-mark post-related papers, **Information and Communication Technology (code 281)** and **Computer Science (code 971)**, with full topic lists. **Bangladesh Bank** published an official content-wise marks split for its **Assistant Director (ICT)** exam (notice 95/2026): ICT is 70 of 100 MCQ marks and 150 of 200 written marks. This is the clearest official "bank IT exam" syllabus we found. Biggest gaps: (a) **BSCS** (the common exam for state-owned banks) publishes **no syllabus** on its official pages, and no IT-post circular is live now. (b) **No official syllabus** was found for **Assistant Programmer** posts at DoICT or other ministries, or for BCC posts. BCC's site failed TLS. (c) None of these pages carries an open license. The national portal's Terms of Use allow printing without change and say nothing about reuse. So every row is **YELLOW**: facts in our own words with a link are fine; storing syllabus text is not.

## 2. Exam tables

### 2a. BCS (BPSC)

| Exam | Owner | Official URL | ICT topics (our own summary) | Marks | Last verified | Terms | Verdict |
|---|---|---|---|---|---|---|---|
| BCS exam structure (overview) | BPSC | [BCS exam page](https://bpsc.gov.bd/pages/static-pages/691997b3933eb65569dde2bf) | Lists the 10 preliminary subjects, including "Computer and Information Technology". | Preliminary 200 marks in 2 hours (200 marks since the 35th BCS). Written exam 900. Viva 200. | 2026-12-10 | None found. Footer disclaimer only: "এই ওয়েবসাইটে প্রকাশিত সকল তথ্য সংশ্লিষ্ট দপ্তর কর্তৃক নিয়মিত হালনাগাদ করা হয়।" (all information on this site is regularly updated by the office concerned) | **YELLOW** |
| BCS preliminary (MCQ): Computer and IT | BPSC | [Preliminary syllabus PDF](https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-bpsc/2024/12/f3385505e6c844f59d74c226a4b4a95e.pdf) (linked from the page above; 12 pages; PDF dated May 2025). Same syllabus for the 50th BCS: [50th BCS prelim page](https://bpsc.gov.bd/pages/psc-exams/%E0%A7%AB%E0%A7%A6%E0%A6%A4%E0%A6%AE-%E0%A6%AC%E0%A6%BF-%E0%A6%B8%E0%A6%BF-%E0%A6%8F%E0%A6%B8-%E0%A6%AA%E0%A6%B0%E0%A7%80%E0%A6%95%E0%A7%8D%E0%A6%B7%E0%A6%BE-%E0%A7%A8%E0%A7%A6%E0%A7%A8%E0%A7%AB-%E0%A6%8F%E0%A6%B0-%E0%A6%AA%E0%A7%8D%E0%A6%B0%E0%A6%BF%E0%A6%B2%E0%A6%BF%E0%A6%AE%E0%A6%BF%E0%A6%A8%E0%A6%BE%E0%A6%B0%E0%A6%BF-%E0%A6%9F%E0%A7%87%E0%A6%B8%E0%A7%8D%E0%A6%9F%E0%A7%87%E0%A6%B0-mcq-type-%E0%A6%B8%E0%A6%BF%E0%A6%B2%E0%A7%87%E0%A6%AC%E0%A6%BE%E0%A6%B8-299ca4-69568a5d35ce18e1c05ad0af) (published 2025-12-09; scanned PDF) | *Computer (10):* peripherals, CPU/ALU/storage basics, performance, number systems, operating systems, embedded computers, history and types of computers, programs/viruses/firewalls, database systems, computers in daily life. *IT (5):* e-commerce, cellular data (2G to 4G), LAN/MAN/Wi-Fi, WWW and Internet, e-mail, client-server, smartphones and mobile features, big tech companies, cloud computing, social networks, robotics, cyber crime. Awareness level, not programming. | 15 of 200 (Computer 10 + IT 5). Other subjects: Bangla 35, English 35, Bangladesh Affairs 30, International Affairs 20, Geography/Environment/Disaster 10, General Science 15, Mathematical Reasoning 15, Mental Skills 15, Ethics 10. | 2026-12-10 | None found (as above) | **YELLOW** |
| BCS written, general cadre: General Science and Technology, Part B | BPSC | [Written syllabus PDF](https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-bpsc/2024/12/36342dd1ff6e4c418894b0ae354c9c65.pdf) (linked from the BCS exam page; 235 pages; PDF dated Jan 2025), subject code 010 | *Computer technology:* PC organisation, CPU and microprocessor, memory, I/O, BIOS, bus and motherboard, compilers and interpreters, system and application software, viruses, programming language types, software development steps. *Information technology:* data communication, information systems, DBMS, multimedia and compression, LAN/MAN/WAN and topologies, routers and switches, TCP/IP, Internet services and ISPs, WWW, security and privacy, social media, transmission media, mobile and satellite systems, fibre optics, Wi-Fi, e-commerce (B2B, B2C, m-commerce), GPS. | Part B is 25 of the 100-mark paper (Part A General Science 60, Part C Electrical and Electronic Technology 15). | 2026-12-10 | None found | **YELLOW** |
| BCS written, technical/professional cadre | BPSC | BCS exam page (above) | Technical/professional candidates do **not** sit General Science and Technology. They take a 200-mark post-related paper instead. | 900 total: Bangla 100, English 200, Bangladesh Affairs 200, International Affairs 100, Math and Mental Skills 100, post-related 200 | 2026-12-10 | None found | **YELLOW** |

### 2b. BCS post-related ICT papers (for technical/professional cadre posts)

| Exam | Owner | Official URL | ICT topics (our own summary) | Marks | Last verified | Terms | Verdict |
|---|---|---|---|---|---|---|---|
| Information and Communication Technology (code 281) | BPSC | Written syllabus PDF (above), pages 43-46 | *Part I:* basic physics, intro to computer systems and number systems, electrical circuits, digital logic design, basic electronics, microprocessors and interfacing, computer architecture, communication theory, networking and security. *Part II:* structured and OO programming, discrete maths / theory of computation / graph theory, data structures and algorithms, database systems (SQL, normalisation), software engineering and information system design, operating systems, artificial intelligence (including basic machine learning). | 200 (Part I 100 + Part II 100) | 2026-12-10 | None found | **YELLOW** |
| Computer Science (code 971) | BPSC | Written syllabus PDF (above), pages 229-232 | *Part I:* programming (C++/Java), digital systems, discrete maths, numerical analysis, data structures, microprocessors, computer organisation and architecture, compilers. *Part II:* algorithms, operating systems, DBMS and SQL, software engineering and quality, data communication, networks and the Internet (DNS, HTTP, e-mail), AI. | 200 (100 + 100) | 2026-12-10 | None found | **YELLOW** |
| Which cadre posts use codes 281 / 971 | BPSC | Not found on an official page | The official list of 26 cadres ([BCS-Examinations page](https://bpsc.gov.bd/site/page/4bc95017-18d6-412b-8c4f-76d3e1599d8e/BCS-Examinations), content dated 2025-05-13) has **no** computer/ICT cadre. ICT posts probably sit inside General Education and Technical Education (lecturer/instructor posts), but this is **UNVERIFIED**. The post-to-subject table is in each BCS circular, which was not found. | n/a | 2026-12-10 | None found | **YELLOW** (UNVERIFIED mapping) |

### 2c. Bank IT recruitment

| Exam | Owner | Official URL | ICT topics (our own summary) | Marks | Last verified | Terms | Verdict |
|---|---|---|---|---|---|---|---|
| Assistant Director (ICT), Bangladesh Bank (Job ID 328) | Bangladesh Bank, Human Resources Department-1 (not BSCS) | [Notice 95/2026, 2026-12-03](https://erecruitment.bb.org.bd/career/20261203_bb_95_1796294124.pdf), listed on the [BB job page](https://erecruitment.bb.org.bd/career/jobopportunity.php) | *MCQ:* ICT, general knowledge, IQ and maths. *Written ICT part:* data structures, digital logic and algorithms, software engineering, structured and OO programming, DBMS, client-server and web programming, secure programming, Internet/web/cybersecurity, data communication, networking, operating systems, emerging tech, fintech and payment systems, big data, data security, CBDC, data centres, cloud and virtualisation. | MCQ 100: ICT 70, GK 10, IQ/Math 20; +1 per correct answer, -0.25 per wrong one. Written 200: ICT 150, English focus writing 10, Bangla-to-English translation 10, statistics basics 10, general maths 20. | 2026-12-10 | None found. Disclaimer: "While every effort is made to ensure accuracy of the information in this website, BB assumes no responsibility for any damages or losses to users resulting from any error/omission/inadvertent alteration in information provided by this website." ([e-recruitment portal](https://erecruitment.bb.org.bd/)) | **YELLOW** |
| BSCS combined bank exams: Officer (IT), Senior Officer (IT), Assistant Programmer, Assistant Maintenance Engineer, etc. | BSCS at Bangladesh Bank (set up 2015-09-30, Administrative Circular 19 of HRD-1). Recruits 1st- and 2nd-class posts for 14 state-owned banks and FIs. | [BSCS page](https://www.bb.org.bd/en/index.php/about/deptdtl/68); [BSCS notices](https://erecruitment.bb.org.bd/career/jobopportunity_bscs.php) | **No official syllabus or marks split found.** The BSCS page describes no exam format. The live BSCS notice list (Nov-Dec 2026) has no IT posts. Topics are **UNVERIFIED**. | UNVERIFIED | 2026-12-10 | None found (same BB disclaimer) | **YELLOW** for "BSCS runs these exams" (official fact); topics and marks UNVERIFIED |
| Same, past circulars with IT post counts (for example 29/2025, 52/2025) | BSCS | Seen only on a job-portal site, not on an official page | UNVERIFIED | UNVERIFIED | 2026-12-10 | n/a | **RED** source (secondary; do not use) |

### 2d. ICT Division, DoICT, BCC and other government ICT posts

| Exam | Owner | Official URL | ICT topics | Marks | Last verified | Terms | Verdict |
|---|---|---|---|---|---|---|---|
| Assistant Programmer and other DoICT posts | DoICT / ICT Division | [DoICT notices](https://doict.gov.bd/pages/notices), [DoICT circulars](https://doict.gov.bd/pages/notification-circulars) | No syllabus found. The live lists hold only Office Assistant (grade 20) recruitment items. An older search result pointing to a 2019 Assistant Programmer circular returned **404** (old `/site/view/...` URL). | UNVERIFIED | 2026-12-10 | None found on DoICT | **YELLOW** (link to the notice pages only) |
| ICT Division recruitment | ICT Division | [ICTD notices](https://ictd.gov.bd/pages/notices) | Only an "online recruitment portal" link; no syllabus. | UNVERIFIED | 2026-12-10 | Footer "ব্যবহারের শর্তাবলি" (Terms of Use) link has an **empty href**, so no text exists to read. | **YELLOW** |
| BCC posts (programmer, maintenance engineer, etc.) | Bangladesh Computer Council | https://bcc.gov.bd | **Failed**: TLS error "unable to verify the first certificate" (curl: "unable to get local issuer certificate"). Same failure as 2026-12-09. | UNVERIFIED | 2026-12-10 (failed) | UNVERIFIED | **RED** (cannot check; revisit) |
| BPSC non-cadre exams (grades 9-13) | BPSC | [Non-cadre exam page](https://bpsc.gov.bd/pages/static-pages/691997b9933eb65569dde757) | The page links the Non-Cadre Recruitment Exam Policy 2023 and its procedure (scanned Bangla PDFs; text extraction failed). No per-post ICT syllabus is linked. Whether Assistant Programmer posts at ministries go through this route is **UNVERIFIED**. | UNVERIFIED | 2026-12-10 | None found | **YELLOW** |

### 2e. Site-wide terms that apply

| Site | Terms (verbatim) | Effect |
|---|---|---|
| [bangladesh.gov.bd Terms of Use](https://bangladesh.gov.bd/pages/static-pages/69a55ba386514399668e4e70) (content dated 2015-05-09) | "এই তথ্য বাতায়নের সকল ব্যবহারকারী ওয়েবসাইটে প্রদর্শিত সকল তথ্যের কোন রকম পরিমার্জন, সংযুক্তিকরণ এবং সংশোধন ব্যতীত প্রিন্ট করতে পারবেন। কিন্তু এই পোটার্লে প্রকাশিত কোন তথ্য যা বাংলাদেশ সরকারের নয়, এবং যাতে অন্য কোনো সংস্থার কপিরাইট রয়েছে সেক্ষেত্রে সে সংস্থার অনুমতি গ্রহণ করতে হবে।" (Users may print all information shown, without modifying, combining or altering it. For material that is not the government's and is under another body's copyright, that body's permission is needed.) Footer: "© 2026 সর্বস্বত্ব সংরক্ষিত" (all rights reserved). | Allows printing only. This is not an open license. It is written for the national portal; whether it covers bpsc.gov.bd or ministry sites on the same platform is not stated. |
| bpsc.gov.bd, doict.gov.bd | No copyright line and no terms link found on the home page or the pages used. | Default copyright applies. Facts are not protected by copyright; the wording and layout may be. |

## 3. Notes on surprising findings

1. **The BPSC 404 was a site migration, not removal.** BPSC (and DoICT) moved from `/site/page/...` URLs to `/pages/...` URLs. PDFs now live on government Oracle object storage. Old links found by search engines often 404. Link to the `/pages/...` landing page rather than the raw PDF, because PDF links change.
2. **ICT is small in the BCS general track.** It is 15 of 200 preliminary marks and 25 of 900 written marks. It matters much more for technical candidates who pick paper 281 or 971 (200 marks each, university CS level).
3. **The BCS ICT preliminary topics are dated.** The list still mentions fax and WiMAX. It is general awareness, not job skills.
4. **There is no "ICT cadre".** The 26 official cadres include none for computing. "Assistant Programmer" is not a BCS cadre post.
5. **The best bank IT syllabus is Bangladesh Bank's own,** not BSCS's. Its AD (ICT) notice gives a modern topic list (cloud, cybersecurity, fintech, CBDC) and exact marks. BSCS publishes circulars and results but no syllabus.
6. **Several official PDFs are scanned images** (the 50th BCS prelim PDF, the non-cadre policy). Text extraction fails or gives garbage, so any automatic ingestion would need OCR. That is another reason to stay link-only.
7. Pages show two dates: a content date and a site-wide "last updated" date. Use the content or publication date as the syllabus date.

## 4. Recommendation for Phase 5 "job prep mode"

- **Store facts, not text.** Keep a small hand-written, reviewed data file (for example `data/exam_syllabi.yaml`). Give each row: exam, owner, official landing URL, our own topic summary, marks, `last_verified: 2026-12-10`, and the verdict. Map topics to our skill tags (for example NET, SQL, OS, SEC, PROG). Label the summaries as our own paraphrase.
- **Use them as context.** A tool such as `get_exam_profile(exam_id)` returns the marks split and topic tags. The agent uses this to weight a learning path, for example "Bangladesh Bank AD (ICT): ICT is 70% of the MCQ, so prioritise DBMS, networking, OS and security." Then it links to GREEN practice sources from prep-sources-survey.md.
- **Always link to the official page** and show the verified date with a "check the latest circular" note. Circulars change per exam round.
- **No question banks.** Do not store past papers or guide-book questions, and do not generate "past paper" look-alikes. Practice comes from GREEN open sources tagged with the same skills.
- **Re-verify each recruitment cycle.** Bank notices have expiry dates (the AD (ICT) notice listing expires 2026-12-11), so links may vanish. Save the notice number and date so the fact can still be traced.
- **Do not cite** coaching sites, guide-book publishers, job portals or news sites as the source of a fact. At most, note that they exist.

## 5. Open questions

1. **Post-to-paper mapping:** which BCS cadre posts (General Education ICT lecturer? Technical Education?) require paper 281 or 971. This needs the current BCS circular from bpsc.gov.bd. UNVERIFIED.
2. **BSCS IT exams:** does BSCS publish a syllabus or marks split in any circular for Officer (IT), Senior Officer (IT), Assistant Programmer or Assistant Maintenance Engineer? None is live now; check when the next IT circular appears. UNVERIFIED.
3. **Assistant Programmer (DoICT and ministries):** which body runs the exam (BPSC non-cadre or the ministry itself), and is a syllabus published? UNVERIFIED. The old 2019 circular link is 404.
4. **BCC:** the site fails TLS for automated clients. Check it in a normal browser for recruitment notices and terms.
5. **Copyright of government syllabi:** does the Bangladesh Copyright Act (2023) treat government exam syllabi as freely reusable? This does not matter for facts in our own words, but it would matter for storing text. Not checked; this would need a legal reading.
6. **Terms of Use scope:** does the national portal's Terms of Use apply to all sites on the shared government web platform (BPSC, DoICT, ICTD)? ICTD's own Terms link is empty.
7. **Non-cadre policy content** (MCQ/written marks for grade 9-13 posts) is in scanned Bangla PDFs that were not machine-readable. Read it by hand if needed.
