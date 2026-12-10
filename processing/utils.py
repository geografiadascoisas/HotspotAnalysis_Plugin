# -*- coding: utf-8 -*-
"""
Shared utilities for Hotspot Analysis processing algorithms.
"""

import os
import sys
import numpy as np

from qgis.core import QgsProcessingLayerPostProcessorInterface


def to_float(val):
    """
    Convert an attribute value to float, mapping NULL to NaN.

    QGIS 4.x (PyQt6) returns NULL attributes as None, but QGIS 3.x (PyQt5)
    returns a NULL QVariant, which is not None and makes float() raise
    TypeError.
    """
    if val is None:
        return float('nan')
    if hasattr(val, 'isNull') and val.isNull():
        return float('nan')
    return float(val)


def disable_broken_numba():
    """
    Let libpysal/esda fall back to pure Python when numba is installed but
    cannot be imported (e.g. QGIS 4.4 ships NumPy 2.5 while numba 0.65
    requires NumPy <= 2.4).

    A broken numba raises ImportError. Some guards in libpysal (for example
    weights/gabriel.py) catch only ModuleNotFoundError, so the whole libpysal
    import fails. A None entry in sys.modules makes `import numba` raise
    ModuleNotFoundError, which every guard in libpysal and esda catches.

    Returns True if numba was disabled for this QGIS session.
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
    Applies a QML style to an output layer after it has been loaded into
    the project.  Must be registered via
    context.layerToLoadOnCompletionDetails(dest_id).setPostProcessor(...)
    because context.getMapLayer() returns None during processAlgorithm.

    The _instance class variable keeps the object alive until QGIS calls
    postProcessLayer — without it Python may garbage-collect it first.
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


def min_threshold_from_coords(coords):
    """
    Compute the minimum distance threshold: the maximum nearest-neighbour
    distance across all points, ensuring every point has at least one
    neighbour within the returned distance (Ord & Getis 1995).

    Uses scipy KDTree when available; falls back to O(n²) otherwise.

    Parameters
    ----------
    coords : list of (x, y) tuples

    Returns
    -------
    float
    """
    arr = np.asarray(coords, dtype=float)
    n = len(arr)
    if n < 2:
        return 0.0

    try:
        from scipy.spatial import cKDTree
        tree = cKDTree(arr)
        dists, _ = tree.query(arr, k=2)
        return float(np.nanmax(dists[:, 1]))
    except ImportError:
        mx = 0.0
        for i in range(n):
            mind = None
            for j in range(n):
                if i == j:
                    continue
                d = float(np.sqrt(np.sum((arr[i] - arr[j]) ** 2)))
                if mind is None or d < mind:
                    mind = d
            if mind is not None and mind > mx:
                mx = mind
        return mx


def fdr_bh(p_values):
    """
    Benjamini-Hochberg FDR correction for multiple comparisons in LISA.

    Following Caldas de Castro & Singer (2006) Geographical Analysis 38(2).
    Returns BH-adjusted p-values in original feature order.
    """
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
    """
    Return a clear installation/troubleshooting message when libpysal/esda
    fail to import.  If original_error mentions 'numba' or 'NumPy', a
    targeted fix is appended.
    """
    base = (
        "Hotspot Analysis could not load 'libpysal' / 'esda'.\n\n"
    )

    # Targeted hint for the numba/NumPy version conflict (QGIS 4.x ships
    # newer NumPy releases than numba supports). disable_broken_numba() handles
    # the common case; this hint covers any remaining failure.
    numba_hint = ""
    if "numba" in original_error.lower() or "numpy" in original_error.lower():
        numba_hint = (
            "Detected cause: numba version conflict with this QGIS's NumPy.\n"
            "Fix — open the OSGeo4W Shell and run:\n"
            "  python -m pip install --upgrade numba\n\n"
            "Alternative (avoids the numba dependency entirely):\n"
            "  python -m pip install \"libpysal<4.10\" esda\n\n"
        )

    if sys.platform.startswith("win"):
        install = (
            "General install — open the OSGeo4W Shell and run:\n"
            "  python -m pip install libpysal esda\n"
        )
    elif sys.platform == "darwin":
        install = (
            "macOS — open Terminal and run:\n"
            "  /Applications/QGIS.app/Contents/MacOS/bin/python3 "
            "-m pip install libpysal esda\n"
        )
    else:
        install = (
            "Linux — use the same Python interpreter as QGIS:\n"
            "  python3 -m pip install libpysal esda\n"
        )

    return base + numba_hint + install
