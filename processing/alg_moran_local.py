# -*- coding: utf-8 -*-
"""
Local Moran's I — Univariate LISA statistic for cluster/outlier detection.

References
----------
Anselin, L. (1995). Local Indicators of Spatial Association — LISA.
    Geographical Analysis, 27(2), 93–115.
"""

from .lisa_base import MoranAlgorithm


class MoranLocal(MoranAlgorithm):
    """
    Univariate Local Moran's I (Anselin 1995).

    Quadrants: 1 = HH, 2 = LH, 3 = LL, 4 = HL. p-values are one-tailed
    pseudo p-values from conditional randomisation.
    """

    FIELD = 'FIELD'

    FIELD_PARAMETERS = (FIELD,)
    ESDA_CLASS = 'Moran_Local'
    ZERO_VARIANCE_MESSAGE = (
        "Analysis field has zero variance. "
        "Local Moran's I requires variation in the values."
    )
    LABEL = "Local Moran's I"

    def name(self):
        return 'moranlocal'

    def displayName(self):
        return "Univariate Local Moran’s I"

    def shortHelpString(self):
        return (
            "<p>Computes <b>Local Moran's I</b> for each feature, classifying spatial "
            'association into four quadrant types:<br>'
            '&nbsp;&nbsp;· HH (1) — high value surrounded by high values<br>'
            '&nbsp;&nbsp;· LH (2) — low value surrounded by high values<br>'
            '&nbsp;&nbsp;· LL (3) — low value surrounded by low values<br>'
            '&nbsp;&nbsp;· HL (4) — high value surrounded by low values</p>'
            '<p><b>Parameters</b><br>'
            '<i>Input layer</i> — Point or polygon vector layer.<br>'
            '<i>Analysis field</i> — Numeric field containing the values to analyse.<br>'
            '<i>Spatial weights type</i> — How neighbours are defined:<br>'
            '&nbsp;&nbsp;· Distance Band — all features within a given distance<br>'
            '&nbsp;&nbsp;· KNN — a fixed number of nearest neighbours<br>'
            '&nbsp;&nbsp;· Queen Contiguity — features sharing a border or vertex (polygons only)<br>'
            '<i>Distance threshold</i> — Maximum distance to consider a feature a neighbour '
            '(Distance Band). Leave empty to use the smallest distance that gives every '
            'feature at least one neighbour.<br>'
            '<i>Optimize threshold automatically</i> (advanced, Distance Band only) — Finds the '
            'distance that maximises the global Moran\'s I z-score within the Min / Max / Step '
            'range; a warning is shown if that z-score is not significant.<br>'
            '<i>Minimum / Maximum / Step</i> — Search bounds for automatic threshold optimisation.<br>'
            '<i>K neighbors</i> — Number of nearest neighbours (KNN only).<br>'
            '<i>Binary weights</i> — Checked: neighbours count equally. Unchecked: weight decreases with distance (Distance Band only; requires Row standardization).<br>'
            '<i>Distance metric</i> (advanced) — Formula used to measure distances between features.<br>'
            '<i>Row standardization</i> — Normalises each row so weights sum to 1. '
            'On by default, as in GeoDa and ArcGIS Pro. It changes the scale of LISA_I and '
            'SP_LAG (SP_LAG becomes the average of the neighbours), not the p-values or clusters.<br>'
            '<i>Random permutations</i> — Monte Carlo simulations to compute the p-value. '
            'Default 999. Minimum 1: esda offers no analytical approximation for local Moran\'s I.<br>'
            '<i>Random Seed</i> (advanced) — seed for the permutation generator. '
            'Default 123456789, the same as GeoDa; the random generators differ, so '
            'p-values agree with GeoDa statistically, not digit for digit.<br>'
            '<i>Two-tailed p-value</i> (advanced) — Compatibility with plugin v1 output. '
            'Not recommended; one-tailed is the standard.</p>'
            '<p><b>Output fields</b><br>'
            '<i>LISA_I</i> — raw local Moran\'s I value (same as GeoDa LISA I)<br>'
            '<i>Z_score</i> — standardised local Moran value<br>'
            '<i>SP_LAG</i> — spatial lag of the analysis field (weighted average of neighbours). '
            'Matches GeoDa when Row standardization is enabled.<br>'
            '<i>p_value</i> — one-tailed pseudo p-value<br>'
            '<i>q_value</i> — PySAL spatial quadrant (no significance filter): '
            '1 = HH, 2 = LH, 3 = LL, 4 = HL<br>'
            '<i>CLUSTER</i> — GeoDa-aligned cluster type: 0 = Not Significant (p &gt; 0.05), '
            '1 = HH, 2 = LL, 3 = LH, 4 = HL<br>'
            '<i>p_fdr</i> — Benjamini-Hochberg adjusted p-value for multiple comparisons '
            '(Caldas de Castro &amp; Singer 2006)</p>'
            '<p><b>NULL / NaN values</b><br>'
            'Features with NULL or NaN in the analysis field are automatically excluded from '
            'computation (their output fields will be NaN). A warning is shown in the log. '
            'This follows the GeoDa convention (Caldas de Castro &amp; Singer 2006).</p>'
            '<p><b>References</b><br>'
            'Anselin (1995) Geographical Analysis 27(2), 93–115.<br>'
            'Caldas de Castro &amp; Singer (2006) Geographical Analysis 38(2).</p>'
            '<p><b>Documentation and Source</b><br>'
            'Maintained by Abimael Cereda Junior. Based on original work by '
            'Daniele Oxoli et al. (Politecnico di Milano, 2017).<br>'
            '<a href="https://github.com/geografiadascoisas/HotSpotAnalysis_Plugin">'
            'github.com/geografiadascoisas/HotSpotAnalysis_Plugin</a></p>'
        )

    def initAlgorithm(self, config=None):
        self._add_input_parameter()
        self._add_field_parameter(
            self.FIELD, 'Analysis field',
            'Numeric field containing the values to analyse. Features with NULL or NaN '
            'are automatically excluded (their output fields will be NaN).',
        )
        self._add_weights_parameters()
        self._add_moran_inference_parameters()
        self._add_output_parameter("Local Moran's I output")
