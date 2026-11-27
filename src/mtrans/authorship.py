# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""Single source of truth for authorship. Reports, run records, data cards and
the citation file all read from here, so the attribution is identical everywhere."""
from __future__ import annotations

AUTHOR = {
    "name": "KEYUR SHAILESHKUMAR PATEL",
    "given_names": "KEYUR SHAILESHKUMAR",
    "family_names": "PATEL",
    "orcid": "https://orcid.org/0009-0008-5261-043X",
    "affiliations": [
        "MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK",
        "Independent researcher",
    ],
    "note": "Conducted independently; not an official Brunel University London project.",
}


def author_lines() -> list[str]:
    a = AUTHOR
    return [
        f"Author: {a['name']}",
        f"ORCID: {a['orcid']}",
        "Affiliations: " + "; ".join(f"({k}) {x}" for k, x in enumerate(a["affiliations"], 1)),
        a["note"],
    ]
