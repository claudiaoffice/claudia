"""``python -m claudia_language build OUT``: build the language packages (see :mod:`claudia_language.build`)."""

import sys

from .build import main

sys.exit(main())
