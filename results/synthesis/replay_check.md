# Clean replay check (v1.27, 27 December 2026)

Every registered analysis was rerun from a fresh clone of the repository (commit fcf4150), with no model calls:
analyse_exp2.py for Experiments 2 and 2b, analyse_exp3.py, analyse_exp4.py, synthesis_analyses.py and realbench_levels.py.

All outputs were byte-identical to the committed results, with one exception.

analyse_exp2.py had come to include G7 vs G2 in the Holm family of the Experiment 2 secondary comparisons. Plan v1.9
registers only G7 vs GC and G7 vs G6. The committed Experiment 2 summary had been made before G2 was added and was
correct. The Experiment 2b summary included G2 in the family, which did not change any of its corrected p-values.

The script now applies Holm to the registered pair only, and reports G7 vs G2 separately as exploratory and unadjusted.
No number printed in the paper changed. The paper was also rebuilt from the same clone, and the rebuilt v1.26 text was
identical to the delivered v1.26.
