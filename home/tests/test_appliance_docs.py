# SPDX-FileCopyrightText: 2026 Maja Massarini
# SPDX-License-Identifier: AGPL-3.0-only
#
# automate-home: a python3 library to automate (home) devices

"""
APPLIANCES.md, the appliance catalogue, is generated from the appliance
types (:mod:`home.explain.catalogue`), and the documentation's Appliances
page includes it. When a type changes, regenerate it:

    python -m home.explain.catalogue > APPLIANCES.md
"""

import unittest
from pathlib import Path

from home.explain.catalogue import Catalogue, type_names

ROOT = Path(__file__).resolve().parents[2]
APPLIANCES_MD = ROOT / "APPLIANCES.md"


class TestAppliancesMd(unittest.TestCase):
    def test_it_is_the_generated_catalogue(self):
        self.assertEqual(
            Catalogue(type_names()).markdown(),
            APPLIANCES_MD.read_text(),
            "regenerate it with: python -m home.explain.catalogue > APPLIANCES.md",
        )

    def test_every_type_is_in_it(self):
        catalogue = Catalogue(type_names())
        described = [entry.type_name for entry in catalogue.entries()]
        self.assertEqual(
            sorted(type_names()), sorted(described + catalogue.single_state())
        )
