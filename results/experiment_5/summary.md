# Experiment 5 (plan v1.16): MetaGPT baseline

Projects analysed: 18 (missing: level1/leronru_InfiNet, level3/nsm_port_scanner)

- MG - G2_now: mean -0.358 [-0.4759, -0.2489] (90%), 0 wins / 2 ties / 16 losses, Holm p = 1.0, token ratio 46.8838 [25.9431, 81.3609]. MetaGPT better: False; other side non-inferior: True.
- MG - policy (Experiment 3): mean -0.313 [-0.4276, -0.2033] (90%), 0 wins / 4 ties / 14 losses, Holm p = 1.0, token ratio 24.7184 [14.7207, 69.6283]. MetaGPT better: False; other side non-inferior: True.
- Mean pass rates: {'MG': 0.0261, 'G2_now': 0.3841, 'policy': 0.3388}
