# -*- coding: utf-8 -*-
# Hotspot Analysis v3, a QGIS plugin for LISA statistics.
# Copyright (C) 2017-2021 Daniele Oxoli, Gabriele Prestifilippo, Mayra Zurbaràn,
#                         Stanly Shaji (Politecnico di Milano)
# Copyright (C) 2025-2026 Abimael Cereda Junior
# SPDX-License-Identifier: GPL-3.0-or-later
"""
Hotspot Analysis v3 (version 4.x): QGIS Processing Plugin

Geographical cluster detection using LISA statistics:
  - Getis-Ord Gi*  (Getis & Ord 1992; Ord & Getis 1995)
  - Local Moran's I  (Anselin 1995)
  - Bivariate Local Moran's I  (Anselin et al. 2002)
"""

from qgis.core import QgsApplication
from .processing.provider import HotspotProvider


class HotspotAnalysis:

    def __init__(self, iface):
        self.iface = iface
        self.provider = None

    def initProcessing(self):
        # Called directly by qgis_process (metadata: hasProcessingProvider=yes).
        if self.provider is None:
            self.provider = HotspotProvider()
            QgsApplication.processingRegistry().addProvider(self.provider)

    def initGui(self):
        self.initProcessing()

    def unload(self):
        if self.provider is not None:
            QgsApplication.processingRegistry().removeProvider(self.provider)
            self.provider = None
