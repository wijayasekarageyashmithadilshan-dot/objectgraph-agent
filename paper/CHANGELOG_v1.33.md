# ObjectGraph-Agent, change log for v1.33 and v1.34 (editorial review of v1.28)

The review was written against v1.28. Several items had already been fixed in v1.29 to v1.32; they are marked below. No experiment was run, no model was called and no result changed in v1.33.

| # | Issue | Location in v1.33 | Correction | Status |
|---|---|---|---|---|
| 1 | RealBench citation in the benchmark-comparison table | Table XII note (Section XI-A; Table IX in v1.28) | The note's citation number is now generated from the reference key, so it always matches the reference list ("Table 5 of [42]"). The hard-coded "[39]" was removed in v1.30 | Resolved (v1.30) |
| 2 | "In this study, always" and "within the designs studied none needed one" | Section XI-B, RQ1 | Now reads: by the registered 0.10 margin, one agent was enough in 16 of the 17 projects with a two-agent comparison (Table XIII), and only one of 17 needed a split. "Always" removed | Resolved |
| 3 | Scope of conclusions | Abstract, Section I (main contribution), Section XIV | Each now states the scope: Python projects of up to 95 duties, the four models and the single-pass orchestrator studied. The Conclusion adds that the results do not show that multi-agent coding cannot pay in other settings | Resolved |
| 4 | The 2.5× token claim | Abstract, Section I (contribution, Table I), Section XI-C (step 2) | Each now says "a median 2.5 times ... over the 21 team projects run with gpt-6-luna" | Resolved |
| 5 | Equivalence wording | Abstract, Section I, Section VIII pooled analysis, Section IX, Section X, Tables I and IX | "As good as", "tied" and "equivalent" replaced by "no team reliably passed more tests", "did not differ significantly" and "the 90% interval lies within ±0.10 (a descriptive check, not a registered equivalence test)". Non-inferiority is claimed only where the registered analysis tested it | Resolved |
| 6 | Comparison with published RealBench results | Section XI-A | "At least as strong as published ones" replaced by "not unusually weak", plus "No superiority over the published systems is claimed, because the figures are not directly comparable" | Resolved |
| 7 | Causal claim about failures | Section VIII-C, Section XI-B (RQ3), abstract, Table I | "The failure is therefore one of coordination rather than capability" now reads as a suggested explanation of an observational analysis that does not establish a cause. RQ3 and the abstract speak of observed integration failures | Resolved |
| 8 | Development commentary | Section V-E, Section VIII-C, Section XI-A | Removed: "An earlier draft stated ... was wrong", "questions raised by external readers" and "An external pre-submission review asked". Deviations in prereg/deviations.md are still disclosed | Resolved |
| 9 | Abbreviations | Sections I, II, IV, Table III | Defined at first use: artificial intelligence (AI), class-responsibility-collaborator (CRC), chief technology officer (CTO), quality-assurance (QA); Py and JS in Table III's note; "CPU core" changed to "processor core". An automated scan found no other undefined abbreviation (LLM, UML, MQ, ARI, DB and RB were already defined) | Resolved |
| 10 | Figures and tables | Figure 3; Fig. S2 | Figure 3 redrawn at 600 dpi (was 220) with larger labels (8 pt axes, 7 pt cell values). All main figures are now 300 dpi or more at print width, and the pilot figure (Fig. S2) was redrawn at 300 dpi. Vector PDFs of the figures are in paper/figures and the submission pack. Fig. S3 (team cohesion on stocktrends) stays at 240 dpi, because redrawing it needs the DevBench data, which is not redistributed | Resolved (main text); S3 unchanged |
| 11 | References | Reference list (44 entries) | Verified against publisher records in v1.27. Entries added since were checked now: Kamola 2019 and Borowski et al. 2024 (IEEE Access, DOIs checked), and DevBench (COLING 2025, pp. 7511–7531). Automated checks: 44 cited, 44 listed, none uncited, numbered in order of first citation, every entry has a year; 11 are arXiv preprints with no published version found | Resolved |
| 12 | Reproducibility information | Section XIII; new Table S7 (S6 in v1.33) | New Table S7 (numbered S6 in v1.33) lists each experiment's model identifier, provider, temperature, output cap, runs per condition and dates, taken from prereg/plan.yaml, the relay code and commit dates. Where runs happened (Colab for the pilot, GitHub ubuntu-24.04 runners for 2b–7) is stated, and the table says plainly that hardware beyond the runner type was not recorded. Section XIII now names the Experiment 5–7 scripts | Resolved |
| 13 | Submission package | Repository, supplement, back matter | Repository is public. Tags paper-v1.28 and prereg-v1.2 to v1.21 exist. Every supplementary table and figure the paper cites exists (S1–S8, Figs. S1–S4). Funding, conflict of interest, ethics, AI use and biographies are present. ORCIDs go in the submission portal. **Still for the authors:** a new release (paper-v1.33) for a new Zenodo DOI, and a similarity check (iThenticate/Turnitin), which cannot be run from here | Partly resolved (author steps left) |
| 14 | Consistency audit | Whole paper | All numbers in the text come from result files through the build scripts. A manual check matched the abstract figures (9 of 14; a median 2.5× over 21 projects; MetaGPT 2% and 35% at 55×; eight experiments; four models; up to 95 duties) with Tables IX–XI, XIII and S7. No placeholders ("@@", "TODO", "XXX", "??") remain. Layout check: no heading at a column foot and no 1–2-word last line in body text | Resolved |

Build: paper 20 pages; abstract 249 words; layout check clean (page 5 has a full-width table; page 20 is the last page).

## v1.34: efficiency beyond tokens (review list 2, item 7; exploratory, no model calls)

- **Where:** Section XI-A (new paragraph "Time and money") and new Table S6.
- **Source:** run times come from GitHub Actions log timestamps (scripts/efficiency_from_logs.py, results/synthesis/wallclock_runs.csv). Runs answered from the cache are left out.
- **Results, gpt-6-luna:**
  - The rule's team took a median 1.76× [1.09, 3.12] as long per run as one agent (Experiment 3, 6 team projects), and 1.55× [1.23, 2.61] in Experiment 4, where one agent was faster on 14 of 15 projects.
  - The two-agent split took 1.06× [1.00, 1.18] as long.
  - MetaGPT took about 17× as long, partly because its client waited out rate limits.
- **Cost:** no price is assumed. For any prices, the cost ratio lies between the input- and output-token ratios: 1.4–3.9× for the rule's team and 14–90× for MetaGPT.
- **Left out of the main text:** Experiment 7 times include waits for the free tier's rate limits, so they are reported in Table S6 only. The LLM architect row is omitted because too few of its runs could be timed.
- **Not measured:** the orchestrator runs agents one after another, so no parallel speedup was measured. The text says so.
- **Layout:** check clean, 20 pages.

## v1.35: positives first, labelled questions, run-by-run check (framing only, no new runs)

- **Abstract and main contribution** now report the results in this order:
  - Positive: structurally sound teams (52–97% less cross-agent dependency than random teams, no class split).
  - Positive: when the rule says one agent, one agent beats the split (Holm p = 0.024), though not significantly with DeepSeek.
  - Positive: one agent beats MetaGPT.
  - Negative: no recommended team beat one agent, at a median 2.5× the tokens, and the rule predicts no better than size rules.
  - The text ends with one "taken together" sentence stating what the findings support and what they do not, within the stated scope. Abstract: 250 words.
- **Research questions:** now four, each with a short label: RQ1 structure, RQ2 when to split, RQ3 team value, RQ4 failure mechanism. Table I has a Verdict column (Supported / Partly supported / Not supported vs. one agent / Association, exploratory). Section XI-B has a new RQ1 answer, and the other answers are relabelled.
- **Robustness table (Table IX):** new exploratory row, "each run on its own". One agent minus the split is +0.15, +0.09 and +0.17 in runs 1–3: positive in all three, with the 90% interval above 0 in two of three (run 2 reaches −0.003).
- **Unchanged:** no registered result or label. The negative results and the failed Experiment 7 replication are still stated as such.
- **Layout:** check clean, 20 pages.

## v1.36: final reviewer check, issues 3–8

| # | Issue | Location | Fix | Status |
|---|---|---|---|---|
| 3 | Claim that every agent table can be rebuilt from released caches | Contribution 4 (Sec. I), Sec. VI settings, Sec. XIII, Datasets and Code | Now states exactly what is released: per-run result files for every experiment, plus prompts and responses for the DevBench runs. RealBench prompts and responses are not redistributed, because they contain RealBench project text | Resolved |
| 4 | Table VIII cited inside Table V, before Tables VI and VII | Table V, H1 row | "(Table VIII)" changed to "(Section VIII)"; tables are now first cited in order | Resolved |
| 5 | Abstract at the 250-word limit; clumsy sentence; "are sized" too absolute | Abstract | Now 245 words; "where the rule chose one agent, that agent passed…"; "are usually sized" | Resolved |
| 6 | "one overall agent"; "solves it" | Table V; contribution 1 | "One overall agent" was a PDF text-extraction artefact: the words "overall" and "one agent" sit in neighbouring cells, so no text change was needed. "Solves it" changed to "computes it" | Resolved |
| 7 | Incomplete references | [26], [42] | [26] vol. 40, no. 28, pp. 23142–23150 (OpenAlex record of the DOI). [42] pp. 1735–1756 (as cited in the literature, consistent with its 22 pages; please confirm on the ACM page) | Resolved (confirm [42]) |
| 8 | 7 pt text in dense tables | Tables II and XIII | Raised to 8 pt | Resolved |

Layout check: clean, 20 pages. **Still open (authors):** issue 1 (similarity check), issue 2 (new release, new Zenodo DOI, update [44] and the tag), issue 9 (confirm the current IEEE Access template), issue 10 (confirm the DevBench licence for the pilot files in the repository).

**Issue 9 (template), checked 1 Jan 2027:** the IEEE Access submission guidelines page links to the Word template **Access-Template-2024.docx**, the same file this manuscript is built on. The LaTeX template on that page is dated 2026-05-13. Either is accepted, because the journal requires "a Word or LaTeX file and a PDF". The Overleaf LaTeX template found online (created December 2019, DOI line "ACCESS.2017.DOI", footer "VOLUME 4, 2016") is older and should not be used. **Resolved.**

**Issue 10 (DevBench licence), checked 1 Jan 2027:** the DevBench README at the pinned commit bb593c1 states that the code is under Apache 2.0 and the data under CC BY 4.0. CC BY 4.0 allows sharing and adapting with attribution, a link to the licence and a note of changes, so the pilot runs and caches may stay public. Added `NOTICE` with the attribution, licence link and changes made. Corrected the README, which said no benchmark data was in the repository. For the next paper build (v1.37, with the new DOI): add "(code under Apache 2.0, data under CC BY 4.0)" to the DevBench sentence in Datasets and Code. **Resolved in the repository.**

## v1.37 (1 January 2027): reviewer items 2 to 6

- **Item 2, release and DOI.** The article now names release tag `paper-v1.37` (Datasets and Code, and ref. [44]). The Zenodo DOI is one constant, `ZENODO_DOI` in `scripts/make_ieee_docx.py`, still a visible placeholder. The DOI sent on 1 Jan (10.5281/zenodo.25861861) was not used: GitHub had no paper release that day, only `prereg-v1.21` (commit eaa3bba), which is older than the Experiment 7 results and the v1.30 to v1.36 text. Next step: publish GitHub release `paper-v1.37` from `main`, then set `ZENODO_DOI` to its Zenodo DOI and rebuild.
- **Item 3, cover letter.** Rewritten from the v1.29 letter. It now says eight experiments, gives current findings (MetaGPT, the second-model result, the 2.5x token ratio) and drops the "equivalent within the margin" wording removed in v1.33. It also says a similarity check may match the authors' own public repository and Zenodo archive. Both corresponding authors sign.
- **Item 4, serial comma (IEEE style).** About 90 lists in the article and supplement now read "A, B, and C". The source edits are in make_ieee_docx.py, make_revision_assets.py, make_extension_assets.py, make_agent_assets.py and make_exp2_assets.py. The regenerated exp2.json and agent.json match the edited files byte for byte. Reference titles, the Zenodo record title and Curtin's official school name are unchanged. The contribution 3 sentence was split in two so its list stays clear, and so was the reproduce.sh sentence.
- **Item 5, preprint references.** All seven arXiv-only references were searched. NOMAD [14] is now published: Proc. MODELSWARD 2026, Marbella, pp. 257 to 264 (Curran printed proceedings contents). The other six ([11], [12], [20], [21], [22], [43]) are still preprints.
- **Item 6, DevBench licence.** Datasets and Code now says DevBench data are under CC BY 4.0 and its code under Apache 2.0.
- **AI-use section.** A grammar slip ("which the authors revised, searched for literature ...") made Claude's literature search read as the authors' work. The sentence duplicated the "By part" sentences, so it now reads "It also helped to check the manuscript format." Literature search stays in the references sentence.
- Layout check is clean: 20 pages, abstract 245 words.
- **Biography spacing.** The space after the references and between biographies is now an 18 pt and a 15 pt fixed gap. Before this, the space sat above each biography's text, so the text started about 40 pt below the top of its photo and the photo touched the text above it. Each photo now lines up with the first line of its biography. Still 20 pages, layout check clean.
