"""``python -m claudia_language build OUT``: build the language packages (:mod:`claudia_language.build`).
``python -m claudia_language bench LANGUAGES``: score the language detectors (:mod:`claudia_language.bench`)."""

import sys

if sys.argv[1:2] == ["bench"]:
    from .bench import main as bench

    sys.exit(bench(sys.argv[2:]))

from .build import main

sys.exit(main())
