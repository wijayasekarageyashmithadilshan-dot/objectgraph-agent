# Reference audit (v1.27, 27 December 2026)

This file records how each reference was checked against a publisher, proceedings or arXiv record before submission.
It was done after an external pre-submission review flagged references [8], [25] and [39] of v1.22.

## Corrected in v1.27

| Reference | Problem | Fix |
|---|---|---|
| Zhang et al., EMNLP 2026 ("Rethinking the evaluation of efficiency methods…") | DOI lacked the `v1/` part that every ACL Anthology DOI has | `10.18653/v1/2026.emnlp-main.798` |
| Wu et al., AutoGen (COLM 2024) | Title said "conversations"; the published title is "conversation" | Title corrected |
| Bertalanič and Fortuna, Ringelmann effect | Cited as arXiv only, but it is a NeurIPS 2026 poster | Now "Proc. NeurIPS, 2026", with arXiv:2606.02646 kept |
| Jwalapuram et al. ([8] in v1.22) | Venue correct (NeurIPS 2026 poster), but no identifier | arXiv:2606.13003 added |
| Yang et al., Co-Coder ([25] in v1.22) | Venue and authors correct (NeurIPS 2026), but no identifier | arXiv:2606.00953 added |
| Ke et al., MAS-Zero | Venue confirmed as the NeurIPS 2025 Workshop on Scaling Environments for Agents | arXiv:2505.14996 added |
| Qian et al., ChatDev (ACL 2024) | Pages were missing | pp. 15174–15186 added |
| Li et al., RealBench ([39] in v1.22) | Article number "FSE078" could not be confirmed | Removed; the DOI `10.1145/3797106` and vol. 3, no. FSE were confirmed |

## Confirmed as written

These were checked against the PMLR, ACL Anthology, AAAI, NeurIPS, ICML or arXiv page:

- **Venue, year and DOI:**
  - G-Designer: ICML 2025, PMLR 267, pp. 76678–76692.
  - MaAS: ICML 2025, PMLR 267, pp. 75834–75852.
  - AgentDropout: ACL 2025, pp. 24013–24035, doi 10.18653/v1/2025.acl-long.1170.
  - ARG-Designer: AAAI 2026, doi 10.1609/aaai.v40i28.39481.
  - Cemri et al.: NeurIPS 2025 Datasets and Benchmarks.
- **Authors and arXiv numbers:**
  - Kim et al.: arXiv:2512.08296.
  - Li, Gu, Cai and Feng: arXiv:2606.00655.
  - OOPMAS: arXiv:2610.07787.
  - Wei et al.: arXiv:2607.16708.
  - CodeTeam: arXiv:2606.22082, 7 authors as listed.
  - NOMAD: arXiv:2511.22409.
  - DesBench (He, Chen and Cao): arXiv:2602.13611.
  - DevBench (Li et al.): arXiv:2403.08604.
- **Classic references:** standard bibliographic data, unchanged. These are Parnas, Chidamber and Kemerer, Conway, Rosvall and Bergstrom, Mancoridis et al., Mitchell and Mancoridis, Wirfs-Brock and Wilkerson, Hubert and Arabie, Blondel et al., Gaia, Tropos, Prometheus, Beck and Cunningham, and Holm.

## Still to confirm by the authors

These Curran DOIs came from IEEE RefAssist and could not be opened from the build environment. Open each link once before submission:

- AutoGen (COLM 2024): `10.52202/087200-0266`
- Cemri et al. (NeurIPS 2025): `10.52202/085713-4082`
