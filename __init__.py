# -*- coding: utf-8 -*-
# Hotspot Analysis v3, a QGIS plugin for LISA statistics.
# Copyright (C) 2017-2021 Daniele Oxoli, Gabriele Prestifilippo, Mayra Zurbaràn,
#                         Stanly Shaji (Politecnico di Milano)
# Copyright (C) 2025-2026 Abimael Cereda Junior
# SPDX-License-Identifier: GPL-3.0-or-later
"""Plugin entry point: QGIS calls classFactory() to load the plugin."""


def classFactory(iface):  # pylint: disable=invalid-name
    """Load HotspotAnalysis class from file hotspot_analysis.

    :param iface: A QGIS interface instance.
    :type iface: QgsInterface
    """
    from .hotspot_analysis import HotspotAnalysis
    return HotspotAnalysis(iface)
