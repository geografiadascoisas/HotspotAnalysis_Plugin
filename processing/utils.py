# -*- coding: utf-8 -*-
# Hotspot Analysis v3, a QGIS plugin for LISA statistics.
# Copyright (C) 2025-2026 Abimael Cereda Junior
# SPDX-License-Identifier: GPL-3.0-or-later
"""
Shared utilities for Hotspot Analysis processing algorithms.
"""

import os
import sys
import numpy as np

from qgis.core import QgsProcessingLayerPostProcessorInterface


def to_float(val):
    """Convert an attribute to float; NULL (None in QGIS 4, QVariant in QGIS 3) becomes NaN."""
    if val is None:
        return float('nan')
    if hasattr(val, 'isNull') and val.isNull():
        return float('nan')
    return float(val)


def disable_broken_numba():
    """
    Make libpysal/esda use their pure-Python fallback when numba is installed
    but cannot be imported (e.g. QGIS 4.4 ships NumPy 2.5; numba 0.65 needs
    <= 2.4). libpysal only catches ModuleNotFoundError, which a None entry in
    sys.modules produces. Returns True if numba was disabled.
    """
    if 'numba' in sys.modules:
        return sys.modules['numba'] is None
    try:
        import numba  # noqa: F401
        return False
    except ModuleNotFoundError:
        return False
    except Exception:
        for name in [m for m in sys.modules if m == 'numba' or m.startswith('numba.')]:
            del sys.modules[name]
        sys.modules['numba'] = None
        return True


NUMBA_DISABLED_WARNING = (
    "numba is installed but incompatible with this QGIS's NumPy version; "
    "libpysal/esda are running in pure-Python mode. Results are identical, "
    "but permutations may be slower on large layers."
)

CONTINUOUS_WEIGHTS_ERROR = (
    "Continuous (distance-decay) weights require 'Row standardization'. "
    "Without it, esda converts every weight to binary (0/1) and the "
    "distance decay is silently lost. Enable 'Row standardization', or "
    "check 'Binary weights'."
)


class StylePostProcessor(QgsProcessingLayerPostProcessorInterface):
    """
    Applies a QML style once the output layer is loaded (the layer does not
    exist yet during processAlgorithm). _instance keeps the object alive
    until QGIS calls postProcessLayer.
    """
    _instance = None

    def __init__(self, qml_path):
        super().__init__()
        self._qml_path = qml_path

    def postProcessLayer(self, layer, context, feedback):
        if layer and os.path.exists(self._qml_path):
            layer.loadNamedStyle(self._qml_path)
            layer.triggerRepaint()

    @staticmethod
    def create(qml_path):
        StylePostProcessor._instance = StylePostProcessor(qml_path)
        return StylePostProcessor._instance


def min_threshold_from_coords(coords, p=2):
    """
    Largest nearest-neighbour distance among the points: the smallest
    threshold that gives every point at least one neighbour. p is the
    Minkowski metric of the weights (2 = Euclidean, 1 = Manhattan).

    Enlarged by a relative 1e-9: libpysal recomputes the distances with a
    different rounding, and the exact value can leave the farthest feature
    without neighbours.
    """
    arr = np.asarray(coords, dtype=float)
    n = len(arr)
    if n < 2:
        return 0.0

    try:
        from scipy.spatial import cKDTree
        tree = cKDTree(arr)
        dists, _ = tree.query(arr, k=2, p=p)
        return float(np.nanmax(dists[:, 1])) * (1.0 + 1e-9)
    except ImportError:
        mx = 0.0
        for i in range(n):
            mind = None
            for j in range(n):
                if i == j:
                    continue
                d = float(np.sum(np.abs(arr[i] - arr[j]) ** p) ** (1.0 / p))
                if mind is None or d < mind:
                    mind = d
            if mind is not None and mind > mx:
                mx = mind
        return mx * (1.0 + 1e-9)


def add_parameter_flag(param, name):
    """Add the 'Hidden' or 'Advanced' flag to a Processing parameter."""
    from qgis.core import Qgis, QgsProcessingParameterDefinition
    if hasattr(Qgis, 'ProcessingParameterFlag'):          # QGIS >= 3.36
        flag = getattr(Qgis.ProcessingParameterFlag, name)
    else:
        flag = getattr(QgsProcessingParameterDefinition, 'Flag' + name)
    param.setFlags(param.flags() | flag)


def directed_pseudo_p(observed, simulations, dtype):
    """
    One-tailed pseudo p-value towards the observed tail: (k + 1) / (P + 1),
    with k the simulated values at least as extreme as the observed one.

    This is esda's current 'directed' p_sim, computed here because esda has
    announced that its default will change to two-sided, which would double
    the p-values. dtype matches esda (float32 for Gi*, float64 for Moran).
    """
    simulations = np.asarray(simulations)
    permutations = simulations.shape[1]
    larger = (simulations >= np.asarray(observed)[:, None]).sum(axis=1)
    lower_tail = (permutations - larger) < larger
    larger = np.where(lower_tail, permutations - larger, larger)
    return ((larger + 1.0) / (permutations + 1.0)).astype(dtype)


def fdr_bh(p_values):
    """Benjamini-Hochberg adjusted p-values, in input order (Caldas de Castro & Singer 2006)."""
    p = np.asarray(p_values, dtype=float)
    n = len(p)
    if n == 0:
        return p.copy()
    idx = np.argsort(p)
    sorted_p = p[idx]
    adj = np.minimum(1.0, sorted_p * n / np.arange(1, n + 1))
    adj = np.minimum.accumulate(adj[::-1])[::-1]
    result = np.empty(n)
    result[idx] = adj
    return result


def dependency_error_message(original_error: str = "") -> str:
    """Installation hint shown when libpysal/esda cannot be imported."""
    base = (
        "Hotspot Analysis could not load 'libpysal' / 'esda'.\n\n"
    )

    numba_hint = ""
    if "numba" in original_error.lower() or "numpy" in original_error.lower():
        numba_hint = (
            "Detected cause: numba version conflict with this QGIS's NumPy.\n"
            "Fix: open the OSGeo4W Shell and run:\n"
            "  python -m pip install --upgrade numba\n\n"
        )

    if sys.platform.startswith("win"):
        install = (
            "General install: open the OSGeo4W Shell and run:\n"
            "  python -m pip install libpysal esda\n"
        )
    elif sys.platform == "darwin":
        install = (
            "macOS: open Terminal and run:\n"
            "  /Applications/QGIS.app/Contents/MacOS/bin/python3 "
            "-m pip install libpysal esda\n"
        )
    else:
        install = (
            "Linux: use the same Python interpreter as QGIS:\n"
            "  python3 -m pip install libpysal esda\n"
        )

    return base + numba_hint + install
