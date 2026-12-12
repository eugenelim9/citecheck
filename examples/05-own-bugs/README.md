# 05-own-bugs
Two bugs citecheck had, reproduced (blog: "the verifier that was wrong twice"). Python 3.12.3, Windows.
- input.json / input2.json: (url, excerpt) pairs against the live https://www.rfc-editor.org/rfc/rfc2606.txt
- out*-pypi-0.1.1.json: `uv pip install astropunch-citecheck==0.1.1` (current PyPI), `citecheck input*.json`
- out2-old2.json: source at da02d88^ (autojunk fixed, number words not guarded)
- out*-head.json: main at commit 1c68247 (the 0.1.2 release candidate)
- tests-before-0f55653.txt / tests-before-da02d88.txt: today's regression tests run against the old source (git archive <commit>^)
- tests-head-1c68247.txt: full suite at HEAD
