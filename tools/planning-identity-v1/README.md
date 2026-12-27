# Shared planning source identity 1.0 | 2026-12-27

CPython 3.12.10 standard library. Obtain the exact public files separately. From a new working folder with the checker and selftest use these optional PowerShell staging commands only when retrieval is authorized.

    New-Item -ItemType Directory stage -ErrorAction Stop
    curl.exe -fsSL https://raw.githubusercontent.com/aag1091-alt/edge-model-training/f76e8df8ac3c2de467ddbb54327c25298c3b3928/planning/v1/planning.py -o stage/planning.py
    curl.exe -fsSL https://huggingface.co/aag1091/edge-printer-model/resolve/874e34cd14598f077fd36bf3bc2e0fe86f23a7f8/personal-queue-app-1.0.0.zip -o stage/printer.zip
    curl.exe -fsSL https://huggingface.co/aag1091/edge-switch-model/resolve/acdb17215573d184cac1fc8f533543ce460d6313/access-planning-app-1.0.0.zip -o stage/switch.zip

Offline commands

    python -I -S -B selftest.py
    python -I -S -B check.py stage

Only exit 0 and static-only indicate matching sources. Exit 2 withholds. Exact raw SHA-256 values are embedded in check.py. Check archive bytes first, inspect names for ambiguity, compare planning.py byte for byte and verify source and binding against the internal file lists. Statically inspect the definition, import and exact ordered arguments. Never import or execute staged sources. The two synthetic archive variants independently exercise inner checks using mock pins. No upstream files in this kit.

The public core defines plan at line 108. The pinned Personal Queue personal.py ask function references planning.plan at line 111 with a state constructed from snapshot and session fields. Access Planning binding.py plan directly references planning.plan at line 43. Each binding contains source hash and resolved-path checks. These are static observations. No runtime reachability, loaded module, actual input equivalence, result fidelity, invocation count, approval, safety, application correctness or independent replication is established. Witnessed calls still require independent custody.

The switch URL intentionally uses the historical Access Planning release at acdb1721. Keep the staged files out of any redistributed checker package. Expect 3 synthetic positives and 34 rejections from selftest.py. These counts describe the checker controls only.
