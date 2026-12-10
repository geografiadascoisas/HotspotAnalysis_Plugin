# -*- coding: utf-8 -*-
"""
Bivariate Local Moran's I — LISA statistic for cross-variable spatial association.

References
----------
Anselin, L., Syabri, I. & Smirnov, O. (2002). Visualizing Multivariate
    Spatial Correlation with Dynamically Linked Windows. In Anselin &
    Rey (Eds.), New Tools for Spatial Data Analysis. CSISS.
Anselin, L. (1995). Local Indicators of Spatial Association — LISA.
    Geographical Analysis, 27(2), 93–115.

Methodological note
-------------------
The Bivariate Local Moran measures the spatial association between the
value of variable X at location i and the spatial lag of variable Y
at neighbouring locations j.  It does NOT measure the co-location
relationship between X_i and Y_i at the same site.  Interpret results
in conjunction with a univariate analysis of each variable separately.
See README for a full discussion.
"""

from .lisa_base import MoranAlgorithm


class MoranLocalBV(MoranAlgorithm):
    """
    Bivariate Local Moran's I (Anselin et al. 2002): X at location i against
    the spatial lag of Y. Quadrants as in the univariate statistic.
    """

    FIELD_X = 'FIELD_X'
    FIELD_Y = 'FIELD_Y'

    FIELD_PARAMETERS = (FIELD_X, FIELD_Y)
    ESDA_CLASS = 'Moran_Local_BV'
    ZERO_VARIANCE_MESSAGE = (
        "Both Field X and Field Y must have non-zero variance. "
        "Bivariate Local Moran's I requires variation in both fields."
    )
    LABEL = "Bivariate Local Moran's I"

    def name(self):
        return 'moranlocalbv'

    def displayName(self):
        return "Bivariate Local Moran's I"

    def shortHelpString(self):
        return (
            "<p>Computes <b>Bivariate Local Moran's I</b>, measuring the association "
            'between <b>Field X at a location</b> and the <b>spatial lag of Field Y</b> '
            'across its neighbours.</p>'
            '<p><b>Note:</b> this statistic does <i>not</i> measure co-location of X and Y '
            'at the same site. For a full methodological discussion, see the documentation.</p>'
            '<p><b>Parameters</b><br>'
            '<i>Input layer</i> — Point or polygon vector layer.<br>'
            '<i>Field X (focal variable)</i> — Numeric field whose value is measured at each location.<br>'
            '<i>Field Y (spatially lagged variable)</i> — Numeric field averaged across the neighbours of each location.<br>'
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
            '<i>LISA_I</i> — raw bivariate local Moran\'s I value (same as GeoDa LISA I)<br>'
            '<i>Z_score</i> — standardised bivariate Moran value<br>'
            '<i>SP_LAG</i> — spatial lag of Field Y (weighted average of Y across neighbours). '
            'Matches GeoDa when Row standardization is enabled.<br>'
            '<i>p_value</i> — one-tailed pseudo p-value<br>'
            '<i>q_value</i> — PySAL spatial quadrant (no significance filter): '
            '1 = HH, 2 = LH, 3 = LL, 4 = HL<br>'
            '<i>CLUSTER</i> — GeoDa-aligned cluster type: 0 = Not Significant (p &gt; 0.05), '
            '1 = HH, 2 = LL, 3 = LH, 4 = HL<br>'
            '<i>p_fdr</i> — Benjamini-Hochberg adjusted p-value for multiple comparisons '
            '(Caldas de Castro &amp; Singer 2006)</p>'
            '<p><b>NULL / NaN values</b><br>'
            'Features with NULL or NaN in either Field X or Field Y are automatically excluded '
            'from computation (their output fields will be NaN). A warning is shown in the log. '
            'This follows the GeoDa convention (Caldas de Castro &amp; Singer 2006).</p>'
            '<p><b>References</b><br>'
            'Anselin et al. (2002) New Tools for Spatial Data Analysis.<br>'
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
            self.FIELD_X, 'Field X (focal variable)',
            'Numeric field whose value is measured at each location. Features with NULL '
            'or NaN in X or Y are automatically excluded (their output fields will be NaN).',
        )
        self._add_field_parameter(
            self.FIELD_Y, 'Field Y (spatially lagged variable)',
            'Numeric field averaged across the neighbours of each location. Features with '
            'NULL or NaN in X or Y are automatically excluded (their output fields will be NaN).',
        )
        self._add_weights_parameters()
        self._add_moran_inference_parameters()
        self._add_output_parameter("Bivariate Local Moran's I output")
