# Prep-material sources survey (for `get_prep_material`)

- Accessed: 2026-12-09 (all URLs below unless noted otherwise)
- Method: read the owner's own LICENSE file (GitHub API: `gh api repos/OWNER/REPO` and `.../license`), license or terms page, and robots.txt, with a generic client. Nothing was downloaded or ingested. No question content was copied into the repo.
- "UNVERIFIED" means the page could not be loaded or did not say. Several sites failed for the fetcher: Stack Overflow (Cloudflare 403), Javatpoint (DNS error), bcc.gov.bd (TLS error "unable to verify the first certificate"), Bangladesh Bank (request rejected), the BPSC syllabus PDF (404). That says nothing about the license. It only means the claim was not checked.
- This is not legal advice. Where a verdict depends on law, it is listed under Open questions.
- Scope: open practice, interview and exam question sets, and open learning material, for ICT skills. Default plan is **link-only**: we store URL, owner, license, access date and skill tags. We write our own one-line descriptions. We copy no question text.

## 1. Summary

1. **Usable now for link-only (GREEN, 22 rows):** official docs with open licenses (MDN, Python docs, PostgreSQL docs, Git reference docs, Kubernetes docs, Docker docs), Wikibooks and Wikiversity, Open Trivia DB, Exercism exercise repos, OWASP Cheat Sheets and WSTG, and MIT/CC0/CC BY-SA/Unlicense interview repos (tech-interview-handbook, h5bp front-end questions, lydiahallie JavaScript questions, sudheerj React questions, 30-seconds-of-interviews, coding-interview-university, OSSU, two Linux sysadmin question sets).
2. **Usable for storing short excerpts:** only the GREEN rows. MIT, CC0, Unlicense, PSF, PostgreSQL, Apache-2.0 and CC BY 4.0 allow it with attribution. CC BY-SA (Wikibooks, Wikiversity, MDN prose, Open Trivia DB, OWASP, coding-interview-university) and GPL (Git docs, back-end questions repo) allow it, but the excerpt must keep its own license. So excerpts must live in a separate data file with a per-row license field, never under the repo's MIT license. Recommendation: stay link-only for now.
3. **Link-only but no excerpts (YELLOW, 13 rows):** NonCommercial material (MIT OCW, CS50, The Odin Project, OpenStax, Pro Git book), no-license or NoDerivatives repos, freeCodeCamp curriculum (all rights reserved), roadmap.sh (its own license explicitly allows sharing links, nothing more), Stack Overflow (UNVERIFIED this session), and the BCS syllabus (facts only).
4. **RED (12 rows):** LeetCode, HackerRank, GeeksforGeeks, W3Schools, Javatpoint, IndiaBix (commercial question banks, ToS forbid copying or scraping), plus Bangladesh sources with no open license or that could not be checked (BCC, ICT Division, Muktopaath, Shikkhok Batayon, 10 Minute School, bank recruitment exams).
5. **Biggest gap: Bangla.** No GREEN source has Bangla ICT practice material. Bangla Wikibooks exists but was not checked for ICT content. All Bangla ICT learning platforms checked are RED or unclear.
6. **Second gap: Bangladesh exam content.** BCS and bank IT officer syllabi can be described as facts (subjects, marks) with a link to the official page. No open question bank exists. Past papers sold by guide-book publishers are RED by project rule.
7. **Skill gaps in GREEN:** software testing (only security testing via OWASP WSTG), data/ML, and cloud/DevOps *questions* (docs exist; the best question set, devops-exercises, is CC BY-NC-ND, so YELLOW).
8. Counts: **22 GREEN, 13 YELLOW, 12 RED** (47 rows).

## 2. Terms (plain language)

The license terms (CC BY, CC BY-SA "ShareAlike", CC BY-NC-SA "NonCommercial", CC0, ToS "Terms of Service", robots.txt, scraping) are defined in the glossary of [phase1-data-survey.md, section 2](phase1-data-survey.md#2-glossary-of-license-terms-plain-language). New terms here:

| Term | What it means for us |
|---|---|
| **MIT / BSD / Apache-2.0 / Unlicense** | "Permissive" software licenses. You may copy and change the work for any purpose, including commercial, if you keep the copyright notice (Unlicense: not even that). |
| **PSF License / PostgreSQL License** | Permissive licenses written by the Python and PostgreSQL projects. Both explicitly cover the documentation too. |
| **0BSD (Zero-Clause BSD)** | Like public domain for code. No notice needed. Python's doc examples use it. |
| **GPL-2.0** | "Copyleft" software license. Like ShareAlike: if you redistribute a copy or an adapted version, it must stay GPL. Linking to it creates no obligation. |
| **ND (NoDerivatives)** | You may share exact copies, but not changed versions. Combined with NC, it also forbids commercial use. |
| **No license file** | On GitHub, a public repo with no license is "all rights reserved". You may read it and link to it. You may not copy it. |
| **Link-only** | We store only facts about a resource (URL, owner, license, our own skill tags and one-line description). A bare URL and a title are facts, not copied content. This is fine for every source, but the project still avoids RED ones. |
| **Excerpt** | A short piece of the source's own text (for example one question). Needs a license that allows redistribution. |
| **Copyleft and our MIT repo** | MIT covers *our code*. Data files can carry their own licenses. A ShareAlike or GPL excerpt stays under that license even inside an MIT repo. A NonCommercial excerpt would make a future commercial hosted service a problem. |

Verdict scale (same meaning as phase1): **GREEN** = open license allows reuse; fine for link-only and, with attribution and license kept, short excerpts. **YELLOW** = fine to link; do not store content (NC, ND, no license, or unverified terms). **RED** = do not use (ToS forbids copying or automated access, commercial question bank, or terms unclear/unverifiable).

## 3. Source table

Skill codes: **SQL**, **PY** Python, **GIT**, **LNX** Linux, **NET** networking, **WEB** web front-end (HTML/CSS), **JS** JavaScript, **JAVA**, **TEST** testing, **CLD** cloud/DevOps, **SEC** security, **DATA** data/ML, **CS** general CS/algorithms.
Columns "Link" and "Excerpt" say whether linking and storing short excerpts are fine.

### 3a. Official docs and open books

| Name | Owner | URL | License (verbatim + link) | Link | Excerpt | NC/SA notes | Skills | Questions/practice | Bangla | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| MDN Web Docs | Mozilla + contributors | https://developer.mozilla.org | "the content is available under the terms of the Creative Commons Attribution-ShareAlike license (CC-BY-SA), v2.5 or any later version." Code: "Code samples added on or after August 20, 2010 are in the public domain CC0." ([license page](https://developer.mozilla.org/en-US/docs/MDN/Writing_guidelines/Attrib_copyright_license), [mdn/content LICENSE.md](https://github.com/mdn/content/blob/main/LICENSE.md)) | yes | yes (prose SA; code CC0) | SA on prose excerpts. Mozilla logos and look-and-feel are not licensed. | WEB, JS | Yes: "Test your skills" assessment pages in the Learn area (not opened this session) | No (bn not seen; UNVERIFIED) | **GREEN** |
| Python docs | Python Software Foundation | https://docs.python.org/3/ | "This page is licensed under the Python Software Foundation License Version 2. Examples, recipes, and other code in the documentation are additionally licensed under the Zero Clause BSD License." ([copyright](https://docs.python.org/3/copyright.html), [Doc/license.rst](https://github.com/python/cpython/blob/main/Doc/license.rst)) | yes | yes (keep PSF notice) | Permissive. No NC/SA. | PY | No (tutorial, not exercises) | No official bn (UNVERIFIED) | **GREEN** |
| PostgreSQL docs | PostgreSQL Global Development Group | https://www.postgresql.org/docs/current/ | "Permission to use, copy, modify, and distribute this software and its documentation for any purpose, without fee, and without a written agreement is hereby granted, provided that the above copyright notice and this paragraph and the following two paragraphs appear in all copies." ([licence](https://www.postgresql.org/about/licence/)) | yes | yes (keep notice) | Permissive, covers docs. | SQL | No (tutorial chapter, no question set) | No | **GREEN** |
| Git reference docs | Git project | https://git-scm.com/docs | Docs live in the git source tree, which is GPLv2: "the only valid version of the GPL as far as this project is concerned is _this_ particular version of the license (ie v2...)" ([git/git COPYING](https://github.com/git/git/blob/master/COPYING)). Site code MIT ([git-scm.com README](https://github.com/git/git-scm.com)) | yes | yes, but excerpt stays GPL | Copyleft on excerpts. | GIT | No | No | **GREEN** (copyleft) |
| Pro Git book | Scott Chacon, Ben Straub | https://git-scm.com/book | "This work is licensed under the Creative Commons Attribution-NonCommercial-ShareAlike 3.0 Unported License." ([progit2 LICENSE.asc](https://github.com/progit/progit2/blob/main/LICENSE.asc)) | yes | no | NC: no excerpts if a hosted service is ever commercial. | GIT | No | Book has many translations; bn UNVERIFIED | **YELLOW** (NC) |
| Kubernetes docs | Kubernetes / CNCF | https://kubernetes.io/docs/ | Repo license file: "Attribution 4.0 International" (CC BY 4.0) ([kubernetes/website](https://github.com/kubernetes/website)) | yes | yes (attribute) | None. | CLD | Tutorials; no question set | Some locales; bn UNVERIFIED | **GREEN** |
| Docker docs | Docker Inc. | https://docs.docker.com | Repo license: "Apache License Version 2.0" ([docker/docs](https://github.com/docker/docs)). Site ToS not checked. | yes | yes (repo text) | None. | CLD | Guides; no question set | No | **GREEN** (site ToS not checked) |
| Wikibooks | Wikimedia Foundation + authors | https://en.wikibooks.org | "Permission is granted to copy, distribute and/or modify Wikibooks' text under the terms of the Creative Commons" Attribution-ShareAlike 4.0 License (GFDL also applies to most text). "a link back to the book or module is generally thought to satisfy the attribution requirement" ([Copyrights](https://en.wikibooks.org/wiki/Wikibooks:Copyrights)) | yes | yes (SA) | SA on excerpts. | SQL, PY, GIT, LNX, NET, WEB, JS, JAVA, TEST, DATA (books exist: *Structured Query Language*, *Python Programming*, *Git*, *Linux Guide*, *Guide to Unix*, *Communication Networks*, *HyperText Markup Language*, *Cascading Style Sheets*, *JavaScript*, *Java Programming*, *Introduction to Software Engineering*, *Data Science: An Introduction*) | Some books have exercises; quality varies | bn.wikibooks.org exists; ICT content UNVERIFIED | **GREEN** (SA) |
| Wikiversity | Wikimedia Foundation + authors | https://en.wikiversity.org | "the text contained in Wikiversity is licensed to the public under the Creative Commons Attribution/Share-Alike License" (and GFDL) ([Copyrights](https://en.wikiversity.org/wiki/Wikiversity:Copyrights)) | yes | yes (SA) | SA on excerpts. | PY, NET, LNX, JS, SQL, CS (pages exist: *Python Concepts*, *Computer Networks*, *Linux*, *JavaScript Programming*, *SQL*, *IT Fundamentals*) | Some quizzes (MediaWiki quiz pages); coverage uneven | No bn Wikiversity seen (UNVERIFIED) | **GREEN** (SA, uneven quality) |
| OpenStax (CS collection) | OpenStax / Rice University | https://openstax.org/books/introduction-computer-science/pages/preface | Book page: "licensed under a Creative Commons Attribution-NonCommercial-ShareAlike 4.0 (CC BY NC-SA) license". Help centre: "OpenStax textbooks are published under the Creative Commons Attribution-NonCommercial-ShareAlike (CC BY-NC-SA) license." ([help](https://help.openstax.org/s/article/Licensing-information-of-OpenStax-textbooks)) Names and logos need Rice's written consent. | yes | no | NC. Older coverage (2024 Rice news, via search only) said CC BY 4.0, so the license seems to have changed: see Open questions. | CS, PY (*Introduction to Computer Science*, *Introduction to Python Programming*; other CS titles UNVERIFIED) | Yes: end-of-chapter review, conceptual questions, practice exercises, problem sets | No | **YELLOW** (NC) |
| MIT OpenCourseWare | MIT | https://ocw.mit.edu | "Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0)"; "Non-commercial use means that users may not sell, profit from, or commercialize OCW materials or works derived from them." ([terms](https://ocw.mit.edu/pages/privacy-and-terms-of-use/)). robots: `User-Agent: *` / `Allow: /` | yes | no | NC + SA. | CS, PY, NET, SEC, DATA | Yes: problem sets and exams with solutions in many courses | No | **YELLOW** (NC) |
| CS50x | Harvard University | https://cs50.harvard.edu/x/ | "This course is licensed under a Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International" (CC BY-NC-SA 4.0) license. "You may not use the material for commercial purposes." ([license](https://cs50.harvard.edu/x/license/)) | yes | no | NC + SA. | CS, PY, SQL, WEB, JS | Yes: problem sets, labs | No | **YELLOW** (NC) |
| Stack Overflow | Stack Exchange Inc. | https://stackoverflow.com | UNVERIFIED this session: robots.txt and ToS returned 403/404 to the fetcher. Widely known to be CC BY-SA, but not checked on the owner's page. Press reports (not primary) say the company restricts bulk and AI use. | yes (single Q&A links) | no (until ToS verified) | SA, plus AI/bulk-use restrictions reported. | all | Q&A, not curated question sets | No | **YELLOW** (UNVERIFIED) |

### 3b. Learning platforms and curricula

| Name | Owner | URL | License (verbatim + link) | Link | Excerpt | NC/SA notes | Skills | Questions/practice | Bangla | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| Open Trivia DB | PixelTail Games | https://opentdb.com | "All data provided by the API is available under the Creative Commons Attribution-ShareAlike 4.0 International License." ([API page](https://opentdb.com/api_config.php)) | yes | yes (SA) | SA on excerpts. | CS (category "Science: Computers": 192 questions, 66 easy / 83 medium / 43 hard, from `api_count.php?category=18`) | Yes: multiple-choice trivia. Trivia level, not job-interview level. | No | **GREEN** (SA, shallow) |
| Exercism exercises | Exercism | https://exercism.org | Repos: "The MIT License (MIT) Copyright (c) 2014, 2019, 2021 Exercism" ([problem-specifications](https://github.com/exercism/problem-specifications)); tracks `exercism/python`, `javascript`, `java`, `sqlite`, `bash`, `plsql` are all MIT (GitHub API). Site: exercises "licensed mainly under the MIT License"; "You should not assume that all content on our Platform is openly licensed"; user solutions are CC BY-NC-SA ([ToS](https://exercism.org/docs/using/legal/terms-of-service)) | yes | yes (exercise text from repos, MIT) | Do not reuse community *solutions* (NC-SA). | PY, JS, JAVA, SQL, LNX (bash), CS | Yes: graded coding exercises | No | **GREEN** |
| freeCodeCamp curriculum | freeCodeCamp.org | https://www.freecodecamp.org/learn | Code: BSD-3-Clause. Curriculum: "The learning resources in the `/curriculum` directory including their subdirectories therein are copyright © 2014 freeCodeCamp.org" ([README](https://github.com/freeCodeCamp/freeCodeCamp#license)). ToS: "You may not automate access to the website, or monitor the website, such as with a web crawler" ([ToS](https://www.freecodecamp.org/news/terms-of-service/)) | yes (hand-entered) | no | Curriculum is all rights reserved, unlike the code. | WEB, JS, PY, SQL, DATA, CS | Yes: interactive challenges, quizzes, projects | Some UI languages; bn UNVERIFIED | **YELLOW** (link-only) |
| The Odin Project | The Odin Project | https://www.theodinproject.com | "This curriculum is licensed under the Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License." ([curriculum license.md](https://github.com/TheOdinProject/curriculum/blob/main/license.md)) | yes | no | NC + SA. | WEB, JS, GIT, LNX, SQL, TEST | Yes: "knowledge check" questions per lesson, projects (not opened this session) | No | **YELLOW** (NC) |
| roadmap.sh | Kamran Ahmed | https://roadmap.sh | LICENSE: "You are allowed to use this material for personal use but are not allowed to use it for any other purpose ... You are allowed to share the links to the repository or the website roadmap.sh but not the content" ([LICENSE](https://github.com/kamranahmedse/developer-roadmap/blob/master/license)). ToS bans "any robot, spider, or other automatic device" and scraping "(including to train artificial intelligence algorithms)" ([terms](https://roadmap.sh/terms)) | yes (explicitly allowed, hand-entered) | no | Not an open license. | all (roadmaps per role) | Yes: question/quiz pages | No | **YELLOW** (links only, by license) |

### 3c. GitHub interview and practice repos

All licenses from `gh api repos/OWNER/REPO` and the LICENSE file. Stars as of the access date.

| Repo | License (verbatim + link) | Link | Excerpt | Skills | Questions/practice | Verdict |
|---|---|---|---|---|---|---|
| [yangshun/tech-interview-handbook](https://github.com/yangshun/tech-interview-handbook) (~144k★) | "MIT License Copyright (c) 2017-Present Yangshun Tay" ([LICENSE](https://github.com/yangshun/tech-interview-handbook/blob/main/LICENSE)) | yes | yes | CS | Algorithm question lists, behavioural prep | **GREEN** |
| [h5bp/Front-end-Developer-Interview-Questions](https://github.com/h5bp/Front-end-Developer-Interview-Questions) (~61k★) | "The MIT License (MIT) Copyright (c) 2012 - 2023 Contributors" ([LICENSE](https://github.com/h5bp/Front-end-Developer-Interview-Questions)) | yes | yes | WEB, JS | Questions only (no answers) | **GREEN** |
| [lydiahallie/javascript-questions](https://github.com/lydiahallie/javascript-questions) (~65k★) | MIT (GitHub license field) | yes | yes | JS | Multiple-choice with explanations; many translations (bn UNVERIFIED) | **GREEN** |
| [sudheerj/reactjs-interview-questions](https://github.com/sudheerj/reactjs-interview-questions) (~45k★) | MIT (GitHub license field) | yes | yes | JS, WEB | Q&A | **GREEN** |
| [Chalarangelo/30-seconds-of-interviews](https://github.com/Chalarangelo/30-seconds-of-interviews) (~12k★) | "MIT License Copyright (c) 2018 Stefan Feješ" | yes | yes | JS, WEB | Q&A | **GREEN** |
| [jwasham/coding-interview-university](https://github.com/jwasham/coding-interview-university) (~366k★) | CC-BY-SA-4.0 (GitHub license field) | yes | yes (SA) | CS | Study plan of links; few own questions | **GREEN** (SA) |
| [ossu/computer-science](https://github.com/ossu/computer-science) (~212k★) | MIT (GitHub license field) | yes | yes | CS | Curriculum of links to third-party courses (targets have their own licenses) | **GREEN** (list only) |
| [trimstray/test-your-sysadmin-skills](https://github.com/trimstray/test-your-sysadmin-skills) (~12k★) | MIT (GitHub license field) | yes | yes | LNX, NET, SEC | Q&A by level | **GREEN** |
| [chassing/linux-sysadmin-interview-questions](https://github.com/chassing/linux-sysadmin-interview-questions) (~5k★) | "This is free and unencumbered software released into the public domain." (Unlicense) | yes | yes | LNX, NET | Questions | **GREEN** |
| [arialdomartini/Back-End-Developer-Interview-Questions](https://github.com/arialdomartini/Back-End-Developer-Interview-Questions) (~17k★) | GPL-2.0 (GitHub license field) | yes | yes, stays GPL | CS, SQL, TEST | Questions only | **GREEN** (copyleft) |
| [OWASP/CheatSheetSeries](https://github.com/OWASP/CheatSheetSeries) (~34k★) | CC-BY-SA-4.0 (GitHub license field) | yes | yes (SA) | SEC, WEB | Docs, no questions | **GREEN** (SA) |
| [OWASP/wstg](https://github.com/OWASP/wstg) (~11k★) | CC-BY-SA-4.0 (GitHub license field) | yes | yes (SA) | SEC, TEST | Test-case guide, no questions | **GREEN** (SA) |
| [sudheerj/javascript-interview-questions](https://github.com/sudheerj/javascript-interview-questions) (~28k★) | No license (no LICENSE file; README has no license line) | yes | no | JS | Q&A + coding exercises | **YELLOW** (all rights reserved) |
| [Developer-Y/cs-video-courses](https://github.com/Developer-Y/cs-video-courses) (~85k★) | No license (no LICENSE file; README has no license line) | yes | no | CS, all | List of links to university video courses | **YELLOW** (no license) |
| [bregman-arie/devops-exercises](https://github.com/bregman-arie/devops-exercises) (~87k★) | README: "License: CC BY-NC-ND 3.0" ([README](https://github.com/bregman-arie/devops-exercises#license)) | yes | no | CLD, LNX, NET, GIT, PY, SQL, SEC | Large Q&A and exercises set | **YELLOW** (NC + ND) |
| [DopplerHQ/awesome-interview-questions](https://github.com/DopplerHQ/awesome-interview-questions) (~86k★) | CC0 badge in README "### License" section | yes | yes (list) | all | List of links; many targets are commercial sites (InterviewBit, Hackernoon) | **YELLOW** (list is CC0, targets must be vetted one by one) |

Seen but not rated: `doocs/advanced-java` (CC BY-SA 4.0, Chinese only), `seanprashad/leetcode-patterns` (points to LeetCode), `alex/what-happens-when` (no license field).

### 3d. Commercial question banks (expected RED)

| Name | URL | What the owner says (verbatim + link) | robots.txt | Verdict |
|---|---|---|---|---|
| LeetCode | https://leetcode.com | Bans "“crawling,” “scraping,” or “spidering” any part of the Service"; "You agree that all Content is our sole and exclusive property", where Content includes "questions" ([terms](https://leetcode.com/terms/)) | generic rules only | **RED** |
| HackerRank | https://www.hackerrank.com | Section 6.1(e): may not "copy, distribute, resell, publicly display, modify, reverse engineer"; 6.1(h) no "competitive analysis" ([ToS](https://www.hackerrank.com/terms-of-service)) | blocks named bots only | **RED** |
| GeeksforGeeks | https://www.geeksforgeeks.org | "you shall not transfer, copy or display the Educational Content"; bans "any spider, robot, cheat utility, scraper, or offline reader" ([terms](https://www.geeksforgeeks.org/legal/terms-and-conditions/)) | `Disallow: /` for CCBot and others | **RED** |
| W3Schools | https://www.w3schools.com | "All content provided by W3Schools ... is owned by W3Schools"; bans "spidering, crawling, or scraping"; not allowed: "Copying for profitable or commercial use", "Mass or verbatim copying". Fair use includes "Linking to W3Schools" ([copyright](https://www.w3schools.com/about/about_copyright.asp)) | blocks named bots only | **RED** (linking is allowed, but project rule) |
| Javatpoint | https://www.javatpoint.com | UNVERIFIED (DNS error from the fetcher) | UNVERIFIED | **RED** (commercial tutorial/question site, project rule) |
| IndiaBix | https://www.indiabix.com | "The pages may not be redistributed or reproduced in any way, shape, or form without the written permission" ([copyright](https://www.indiabix.com/copyright/)) | generic rules only | **RED** |

### 3e. Bangladesh-specific

| Name | Owner | URL | License / terms | Skills | Questions | Bangla | Verdict |
|---|---|---|---|---|---|---|---|
| BCS exam syllabus | Bangladesh Public Service Commission (BPSC) | https://bpsc.gov.bd | Home page has no copyright or license line. It links a "বিসিএস পরীক্ষা" page with no syllabus text. An official "Syllabus for BCS Preliminary Test" PDF on bpsc.gov.bd was found by search but returned 404. Whether it has a computer/ICT section, and its marks, is UNVERIFIED. | general ICT | No open question bank | BN | **YELLOW** (facts only: subject names and marks, our own words, link to BPSC) |
| Bank IT officer exams | Bankers' Selection Committee Secretariat (BSCS) at Bangladesh Bank (UNVERIFIED) | https://www.bb.org.bd | UNVERIFIED (page returned "Request Rejected") | general ICT, SQL, NET | UNVERIFIED | BN/EN | **RED** (unclear; revisit) |
| Bangladesh Computer Council | BCC / ICT Division | https://bcc.gov.bd | UNVERIFIED (TLS error) | — | — | BN | **RED** (unclear) |
| ICT Division | Government of Bangladesh | https://ictd.gov.bd | No copyright or license line in the footer. A "ব্যবহারের শর্তাবলি" (Terms of Use) link exists; its text was not shown. No open learning material found; links to Muktopaath. | — | No | BN | **RED** (no license) |
| Muktopaath | a2i | https://muktopaath.gov.bd | UNVERIFIED (terms URL rendered only a keyboard-shortcuts page; same result as phase1) | various | Course quizzes (behind login, UNVERIFIED) | BN | **RED** (unclear) |
| Shikkhok Batayon | a2i / MoE | https://www.teachers.gov.bd | "কপিরাইট © ২০২৬ সর্বস্বত্ব সংরক্ষিত" (copyright, all rights reserved) | ICT education posts | Teacher uploads | BN | **RED** |
| 10 Minute School | 10 Minute School | https://10minuteschool.com | "Permission to reproduce, reuse, modify, and distribute Proprietary Information may not be granted"; "You may not copy, modify, translate, display, distribute, or perform any information or software" ([terms](https://10minuteschool.com/terms-and-conditions)) | ICT, programming | Yes (courses, quizzes) | BN | **RED** (partnership candidate) |

## 4. Notes on surprising findings

- **freeCodeCamp has two licenses.** The code is BSD-3-Clause (the GitHub license field shows that), but the curriculum folder is "copyright © 2014 freeCodeCamp.org" with no open license. The GitHub label alone would have been misleading.
- **roadmap.sh** shows "Other" on GitHub. Its own LICENSE is restrictive, but it explicitly allows sharing links. So link-only is fine; storing its questions is not.
- **OpenStax changed direction.** The book pages and help centre now say CC BY-NC-SA. Older news (seen only in search results) said the CS book was CC BY 4.0. We treat it as NC.
- **MDN code samples** are CC0, but MDN itself says that since 2020 "there is currently no way to determine" whether an old sample is CC0 or MIT. Both allow reuse, so this does not change the verdict.
- **Exercism**: the exercise text is MIT, but community *solutions* on the site are CC BY-NC-SA. Link to exercises, never to or from solutions.
- **Open Trivia DB** is truly open (CC BY-SA 4.0) but the computer category is small (192 questions) and trivia-level. Good as a warm-up link, not as interview prep.

## 5. Recommendation for `get_prep_material`

Stay **link-only**. Store one record per resource in a hand-written data file (for example `data/prep_sources.yaml`), separate from code. Write our own one-line descriptions. Fields:

```yaml
- url: https://...           # deep link to the exact book/track/page
  owner: ...                 # as stated by the owner
  license: CC-BY-SA-4.0      # SPDX id where one exists
  license_url: https://...   # the page or LICENSE file quoted above
  skills: [SQL]              # our skill codes
  kind: questions | exercises | docs | course
  lang: en
  accessed: 2026-12-09
```

Starter list (all GREEN):

| # | Skill(s) | Resource | url | owner | license | kind |
|---|---|---|---|---|---|---|
| 1 | SQL | PostgreSQL tutorial | https://www.postgresql.org/docs/current/tutorial.html | PostgreSQL Global Development Group | PostgreSQL | docs |
| 2 | SQL | Exercism SQLite track | https://exercism.org/tracks/sqlite | Exercism | MIT | exercises |
| 3 | SQL | Wikibooks *Structured Query Language* | https://en.wikibooks.org/wiki/Structured_Query_Language | Wikibooks contributors | CC-BY-SA-4.0 | docs |
| 4 | PY | Python tutorial | https://docs.python.org/3/tutorial/ | Python Software Foundation | PSF-2.0 (code 0BSD) | docs |
| 5 | PY | Exercism Python track | https://exercism.org/tracks/python | Exercism | MIT | exercises |
| 6 | GIT | Git reference docs | https://git-scm.com/docs | Git project | GPL-2.0-only | docs |
| 7 | GIT | Wikibooks *Git* | https://en.wikibooks.org/wiki/Git | Wikibooks contributors | CC-BY-SA-4.0 | docs |
| 8 | LNX | test-your-sysadmin-skills | https://github.com/trimstray/test-your-sysadmin-skills | trimstray | MIT | questions |
| 9 | LNX, NET | linux-sysadmin-interview-questions | https://github.com/chassing/linux-sysadmin-interview-questions | chassing | Unlicense | questions |
| 10 | LNX | Exercism Bash track | https://exercism.org/tracks/bash | Exercism | MIT | exercises |
| 11 | NET | Wikibooks *Communication Networks* | https://en.wikibooks.org/wiki/Communication_Networks | Wikibooks contributors | CC-BY-SA-4.0 | docs |
| 12 | NET, CS | Wikiversity *Computer Networks* | https://en.wikiversity.org/wiki/Computer_Networks | Wikiversity contributors | CC-BY-SA-4.0 | course |
| 13 | WEB, JS | MDN Learn (with "Test your skills") | https://developer.mozilla.org/en-US/docs/Learn | Mozilla and contributors | CC-BY-SA-2.5 (code CC0) | course |
| 14 | WEB, JS | Front-end Developer Interview Questions | https://github.com/h5bp/Front-end-Developer-Interview-Questions | h5bp contributors | MIT | questions |
| 15 | JS | javascript-questions | https://github.com/lydiahallie/javascript-questions | Lydia Hallie | MIT | questions |
| 16 | JS | Exercism JavaScript track | https://exercism.org/tracks/javascript | Exercism | MIT | exercises |
| 17 | JAVA | Exercism Java track | https://exercism.org/tracks/java | Exercism | MIT | exercises |
| 18 | SEC, WEB | OWASP Cheat Sheet Series | https://cheatsheetseries.owasp.org | OWASP | CC-BY-SA-4.0 | docs |
| 19 | SEC, TEST | OWASP Web Security Testing Guide | https://owasp.org/www-project-web-security-testing-guide/ | OWASP | CC-BY-SA-4.0 | docs |
| 20 | CLD | Kubernetes docs | https://kubernetes.io/docs/ | Kubernetes / CNCF | CC-BY-4.0 | docs |
| 21 | CS | Tech Interview Handbook | https://www.techinterviewhandbook.org | Yangshun Tay | MIT | questions |
| 22 | CS | Open Trivia DB, "Science: Computers" | https://opentdb.com | PixelTail Games | CC-BY-SA-4.0 | questions |

Notes:
- Deep-link URLs for the Exercism tracks, MDN Learn, OWASP and techinterviewhandbook.org sites were not opened one by one. The licenses were checked on the repos. Open each URL once before adding it.
- Gaps to fill later: DATA (only Wikibooks *Data Science: An Introduction*), TEST beyond security, CLD questions, and all Bangla. YELLOW sources (MIT OCW, CS50, Odin, OpenStax, freeCodeCamp, roadmap.sh, devops-exercises) may be added as link-only entries if the owner agrees, since linking is fine; they need `excerpt_ok: false`.
- AI-generated practice questions made by the user's agent should be labeled as AI-generated and should cite the linked sources, not reproduce them.

## 6. Open questions

1. **Stack Overflow ToS (UNVERIFIED).** The owner's ToS and robots.txt could not be loaded. Before any use beyond single links, read them in a browser, especially any clause on bulk or AI use.
2. **OpenStax license history.** Was *Introduction to Computer Science* ever CC BY 4.0, and does an older CC BY copy still exist? Not needed for link-only.
3. **BCS syllabus.** Is there a computer/ICT section in the current BCS preliminary and written syllabus, and how many marks? The official PDF returned 404. Under Bangladesh copyright law, are government exam syllabi free to reproduce? Facts (subject names, marks) are safe to describe in our own words either way.
4. **Bank IT officer exams.** Who publishes the syllabus (BSCS at Bangladesh Bank, or each bank), and is it public? UNVERIFIED.
5. **BCC and ICT Division** learning material (for example LICT/EDGE programme content) and the ICT Division "Terms of Use" text: UNVERIFIED. Ask a2i/BCC for permission if Bangla ICT material is needed.
6. **Bangla Wikibooks** (bn.wikibooks.org) was not checked for ICT books. It would be CC BY-SA and could be the first GREEN Bangla source.
7. **GPL and ShareAlike excerpts in an MIT repo.** If we ever store excerpts, keep them in a separate data file with per-row license and attribution. Confirm this layout before the repo goes public.
8. **NonCommercial and a hosted service.** Link-only is fine. If the hosted service ever charges money, no NC content may be served, even as excerpts.
9. **Wikimedia User-Agent policy** asks automated clients for contact information. This survey used a generic client name. If we ever call Wikimedia APIs at scale, decide which project contact (not a personal one) to use.
