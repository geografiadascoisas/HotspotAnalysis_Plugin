# -*- coding: utf-8 -*-
"""
Getis-Ord Gi* — Local spatial statistic for hot/cold spot detection.

References
----------
Getis, A. & Ord, J.K. (1992). The Analysis of Spatial Association by Use
    of Distance Statistics. Geographical Analysis, 24(3), 189–206.
Ord, J.K. & Getis, A. (1995). Local Spatial Autocorrelation Statistics:
    Distributional Issues and an Application. Geographical Analysis, 27(4),
    286–306.
"""

import numpy as np

from qgis.PyQt.QtCore import QVariant

from .lisa_base import LisaAlgorithm
from .utils import fdr_bh, directed_pseudo_p


class GetisOrdGiStar(LisaAlgorithm):
    """
    Getis-Ord Gi* (star=True: the focal feature is included in its own sum,
    as in GeoDa and ArcGIS). p-values are one-tailed.
    """

    FIELD = 'FIELD'

    STYLE_POINT = 'hotspots_class.qml'
    STYLE_POLYGON = 'hotspots_class_poly.qml'

    # esda's analytical Gi* variance is only valid for binary weights, and
    # the Ord & Getis (1995) z-score is unchanged by rescaling a feature's
    # weights. Hence binary weights only, and row standardization ignored,
    # which reproduces ArcGIS Pro exactly (see README, Validation).
    BINARY_HELP = (
        'Gi* uses binary weights only: neighbours count equally (Getis and Ord 1992). '
        'Continuous weights are not supported in Gi* (see help).'
    )
    ROW_STANDARDIZE_HELP = (
        'No effect on Gi*: its z-score does not change when the weights of a feature are '
        'rescaled, so the option is ignored (as in ArcGIS Pro). Kept so that existing '
        'models keep working.'
    )
    CONTINUOUS_WEIGHTS_ERROR = (
        "Gi* supports binary weights only. With continuous (distance-decay) weights the "
        "feature's own weight (1) outweighs its neighbours' weights (1/distance), so Gi* "
        "no longer reflects the neighbourhood. Check 'Binary weights', or use Local "
        "Moran's I for distance-decay weights."
    )
    HIDDEN_PARAMETERS = (LisaAlgorithm.BINARY_WEIGHTS, LisaAlgorithm.ROW_STANDARDIZE)
    ROW_STANDARDIZE_IGNORED_WARNING = (
        "Row standardization has no effect on Gi* and was ignored "
        "(the Gi* z-score does not change when a feature's weights are rescaled)."
    )

    def name(self):
        return 'getisordgistar'

    def displayName(self):
        return 'Getis-Ord Gi*'

    def shortHelpString(self):
        return (
            '<p>Computes the <b>Getis-Ord Gi*</b> local spatial statistic to identify '
            'clusters of <b>high values</b> (hot spots, Z &gt; 0) and '
            '<b>low values</b> (cold spots, Z &lt; 0).</p>'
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
            '<i>Distance metric</i> (advanced) — Formula used to measure distances between features.<br>'
            '<i>Binary weights and row standardization</i> are not offered: Gi* always uses '
            'binary weights (Getis &amp; Ord 1992), and row standardization has no effect on its '
            'z-score (as in ArcGIS Pro).<br>'
            '<i>Random permutations</i> — Monte Carlo simulations to compute the p-value. '
            'Default 999 (GeoDa / PySAL standard). 0 = analytical approximation (faster but less robust).<br>'
            '<i>Random Seed</i> (advanced) — seed for the permutation generator. '
            'Default 123456789, the same as GeoDa; the random generators differ, so '
            'p-values agree with GeoDa statistically, not digit for digit.<br>'
            '<i>Two-tailed p-value</i> (advanced) — Compatibility with plugin v1 output. '
            'Not recommended; one-tailed is the standard for Gi*.</p>'
            '<p><b>Output fields</b><br>'
            '<i>Z_score</i> — standardised Gi* value<br>'
            '<i>p_value</i> — one-tailed pseudo p-value<br>'
            '<i>p_fdr</i> — Benjamini-Hochberg adjusted p-value for multiple comparisons '
            '(Caldas de Castro &amp; Singer 2006)</p>'
            '<p><b>NULL / NaN values</b><br>'
            'Features with NULL or NaN in the analysis field are automatically excluded from '
            'computation (their output fields will be NaN). A warning is shown in the log. '
            'This follows the GeoDa convention (Caldas de Castro &amp; Singer 2006).</p>'
            '<p><b>References</b><br>'
            'Getis &amp; Ord (1992) Geographical Analysis 24(3).<br>'
            'Ord &amp; Getis (1995) Geographical Analysis 27(4).<br>'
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
        self._add_inference_parameters(
            'Random permutations (0 = normal approximation)', 0,
            'Monte Carlo simulations to compute the p-value. Default 999, following '
            'GeoDa and PySAL conventions (Anselin 1995; Ord &amp; Getis 1995). '
            '0 = analytical approximation (faster but less robust).',
            'Compatibility with plugin v1 output. Not recommended; one-tailed is the standard for Gi*.',
            with_seed=True,
        )
        self._add_output_parameter('Gi* output')

    def processAlgorithm(self, parameters, context, feedback):
        field_name = self.parameterAsString(parameters, self.FIELD, context)
        data = self._prepare(
            parameters, context, feedback, [field_name], 'G_Local',
            "Analysis field has zero variance. Gi* requires variation in the values.",
        )

        np.random.seed(self.parameterAsInt(parameters, self.SEED, context))
        # n_jobs=1: joblib cannot safely start worker processes inside QGIS.
        statistics = data.statistic(data.values[0], data.w, star=True,
                                    transform=data.transform,
                                    permutations=data.permutations,
                                    keep_simulations=True, n_jobs=1)
        feedback.setProgress(75)

        z = statistics.Zs
        if data.permutations > 0:
            p = directed_pseudo_p(statistics.Gs, statistics.rGs, np.float32)
            # min() caps p at 0.5, which only matters for an even number of permutations.
            p = np.minimum(p, 1.0 - p)
        else:
            from scipy.stats import norm
            p = norm.sf(np.abs(z))  # 1 - Phi(|Z|)
        if data.two_tailed:
            p = np.minimum(p * 2.0, 1.0)

        p_fdr = fdr_bh(p)
        if data.permutations == 0:
            feedback.pushInfo(
                'Note: FDR correction applied to analytical p-values. '
                'For more robust inference, consider setting permutations > 0.'
            )

        z_out     = self._expand(data, z)
        p_out     = self._expand(data, p)
        p_fdr_out = self._expand(data, p_fdr)
        rows = [[float(z_out[i]), float(p_out[i]), float(p_fdr_out[i])]
                for i in range(len(data.features))]

        new_fields = [
            ('Z_score', QVariant.Double),
            ('p_value', QVariant.Double),
            ('p_fdr',   QVariant.Double),
        ]
        return self._write_output(parameters, context, feedback, data,
                                  new_fields, rows, 'Gi*')
