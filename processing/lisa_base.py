# -*- coding: utf-8 -*-
# Hotspot Analysis v3, a QGIS plugin for LISA statistics.
# Copyright (C) 2025-2026 Abimael Cereda Junior
# SPDX-License-Identifier: GPL-3.0-or-later
"""
Shared base class for the LISA algorithms: common parameters, input
reading, NULL handling, spatial weights and output writing.
"""

import os
from types import SimpleNamespace

import numpy as np

from qgis.core import (
    QgsProcessingAlgorithm,
    QgsProcessingParameterVectorLayer,
    QgsProcessingParameterField,
    QgsProcessingParameterEnum,
    QgsProcessingParameterNumber,
    QgsProcessingParameterBoolean,
    QgsProcessingParameterFeatureSink,
    QgsProcessingException,
    QgsProcessing,
    QgsFeatureSink,
    QgsFeature,
    QgsFields,
    QgsField,
    QgsWkbTypes,
)
from qgis.PyQt.QtCore import QVariant

from .utils import (
    min_threshold_from_coords, dependency_error_message, StylePostProcessor, fdr_bh,
    directed_pseudo_p, add_parameter_flag,
    to_float, disable_broken_numba, NUMBA_DISABLED_WARNING, CONTINUOUS_WEIGHTS_ERROR,
)


class LisaAlgorithm(QgsProcessingAlgorithm):

    INPUT           = 'INPUT'
    WEIGHTS_TYPE    = 'WEIGHTS_TYPE'
    THRESHOLD       = 'THRESHOLD'
    OPTIMIZE        = 'OPTIMIZE'
    MIN_T           = 'MIN_T'
    MAX_T           = 'MAX_T'
    STEP_T          = 'STEP_T'
    KNN_K           = 'KNN_K'
    BINARY_WEIGHTS  = 'BINARY_WEIGHTS'
    DISTANCE_METRIC = 'DISTANCE_METRIC'
    ROW_STANDARDIZE = 'ROW_STANDARDIZE'
    PERMUTATIONS    = 'PERMUTATIONS'
    TWO_TAILED      = 'TWO_TAILED'
    SEED            = 'SEED'
    OUTPUT          = 'OUTPUT'

    WEIGHTS_OPTIONS = [
        'Distance Band',
        'K-Nearest Neighbors (KNN)',
        "Queen's Contiguity (polygons only)",
    ]
    DISTANCE_OPTIONS = [
        'Euclidean (p=2, standard for geographic data)',
        'Manhattan (p=1)',
    ]

    # Set by each subclass.
    STYLE_POINT = None
    STYLE_POLYGON = None
    ROW_STANDARDIZE_DEFAULT = False
    BINARY_HELP = None
    ROW_STANDARDIZE_HELP = None
    # Gi* only: continuous weights are refused and row standardization is
    # ignored (see alg_gi_star.py).
    CONTINUOUS_WEIGHTS_ERROR = None
    ROW_STANDARDIZE_IGNORED_WARNING = None
    # Parameters kept for existing models and scripts but not shown.
    HIDDEN_PARAMETERS = ()

    def group(self):
        return 'LISA'

    def groupId(self):
        return 'lisa'

    def createInstance(self):
        return type(self)()

    def tr(self, string):
        return string

    # Parameters

    def _add_input_parameter(self):
        param = QgsProcessingParameterVectorLayer(
            self.INPUT, 'Input layer',
            types=[QgsProcessing.SourceType.TypeVectorPoint,
                   QgsProcessing.SourceType.TypeVectorPolygon],
        )
        param.setHelp('Point or polygon vector layer.')
        self.addParameter(param)

    def _add_field_parameter(self, name, description, help_text):
        param = QgsProcessingParameterField(
            name, description,
            parentLayerParameterName=self.INPUT,
            type=QgsProcessingParameterField.DataType.Numeric,
        )
        param.setHelp(help_text)
        self.addParameter(param)

    def _add_weights_parameters(self):
        param = QgsProcessingParameterEnum(
            self.WEIGHTS_TYPE, 'Spatial weights type',
            options=self.WEIGHTS_OPTIONS,
            defaultValue=0,
        )
        param.setHelp('How neighbours are defined: Distance Band, KNN, or Queen Contiguity (polygons only).')
        self.addParameter(param)

        param = QgsProcessingParameterNumber(
            self.THRESHOLD, 'Distance threshold (Distance Band)',
            type=QgsProcessingParameterNumber.Type.Double,
            optional=True, minValue=0.0,
        )
        param.setHelp('Maximum distance to consider a feature a neighbour (Distance Band). Leave empty to use the smallest distance that gives every feature at least one neighbour.')
        self.addParameter(param)

        param = QgsProcessingParameterBoolean(
            self.OPTIMIZE, 'Optimize threshold automatically',
            defaultValue=False,
        )
        param.setHelp('Distance Band only. Finds the distance that maximises the global Moran\'s I z-score within the Min / Max / Step range; a warning is shown if that z-score is not significant.')
        add_parameter_flag(param, 'Advanced')
        self.addParameter(param)

        param = QgsProcessingParameterNumber(
            self.MIN_T, 'Minimum distance (optimization)',
            type=QgsProcessingParameterNumber.Type.Double,
            optional=True, minValue=0.0,
        )
        param.setHelp('Lower bound for automatic threshold optimisation.')
        add_parameter_flag(param, 'Advanced')
        self.addParameter(param)

        param = QgsProcessingParameterNumber(
            self.MAX_T, 'Maximum distance (optimization)',
            type=QgsProcessingParameterNumber.Type.Double,
            optional=True, minValue=0.0,
        )
        param.setHelp('Upper bound for automatic threshold optimisation.')
        add_parameter_flag(param, 'Advanced')
        self.addParameter(param)

        param = QgsProcessingParameterNumber(
            self.STEP_T, 'Step (optimization)',
            type=QgsProcessingParameterNumber.Type.Double,
            optional=True, minValue=1.0,
        )
        param.setHelp('Increment step for automatic threshold optimisation.')
        add_parameter_flag(param, 'Advanced')
        self.addParameter(param)

        param = QgsProcessingParameterNumber(
            self.KNN_K, 'K neighbors (KNN)',
            type=QgsProcessingParameterNumber.Type.Integer,
            optional=True, minValue=1, defaultValue=5,
        )
        param.setHelp('Number of nearest neighbours (KNN only).')
        self.addParameter(param)

        param = QgsProcessingParameterBoolean(
            self.BINARY_WEIGHTS,
            'Binary weights (0/1); unchecked = continuous (distance-decay)',
            defaultValue=True,
        )
        param.setHelp(self.BINARY_HELP)
        if self.BINARY_WEIGHTS in self.HIDDEN_PARAMETERS:
            add_parameter_flag(param, 'Hidden')
        self.addParameter(param)

        param = QgsProcessingParameterEnum(
            self.DISTANCE_METRIC, 'Distance metric',
            options=self.DISTANCE_OPTIONS,
            defaultValue=0,
        )
        param.setHelp('Formula used to measure distances between features.')
        add_parameter_flag(param, 'Advanced')
        self.addParameter(param)

        param = QgsProcessingParameterBoolean(
            self.ROW_STANDARDIZE, 'Row standardization',
            defaultValue=self.ROW_STANDARDIZE_DEFAULT,
        )
        param.setHelp(self.ROW_STANDARDIZE_HELP)
        if self.ROW_STANDARDIZE in self.HIDDEN_PARAMETERS:
            add_parameter_flag(param, 'Hidden')
        self.addParameter(param)

    def _add_inference_parameters(self, permutations_label, permutations_min,
                                  permutations_help, two_tailed_help, with_seed):
        param = QgsProcessingParameterNumber(
            self.PERMUTATIONS,
            permutations_label,
            type=QgsProcessingParameterNumber.Type.Integer,
            minValue=permutations_min, defaultValue=999,
        )
        param.setHelp(permutations_help)
        self.addParameter(param)

        param = QgsProcessingParameterBoolean(
            self.TWO_TAILED,
            'Two-tailed p-value (as in earlier versions)',
            defaultValue=False,
        )
        param.setHelp(two_tailed_help)
        add_parameter_flag(param, 'Advanced')
        self.addParameter(param)

        if with_seed:
            param = QgsProcessingParameterNumber(
                self.SEED, 'Random Seed',
                type=QgsProcessingParameterNumber.Type.Integer,
                defaultValue=123456789,
            )
            param.setHelp(
                'Seed for the random number generator used in Monte Carlo permutations. '
                'Ensures reproducibility of p-values: the same seed gives the same p-values. '
                'Default 123456789.'
            )
            add_parameter_flag(param, 'Advanced')
            self.addParameter(param)

    def _add_output_parameter(self, description):
        self.addParameter(QgsProcessingParameterFeatureSink(self.OUTPUT, description))

    # Execution

    def _prepare(self, parameters, context, feedback, field_names, esda_class,
                 zero_variance_message):
        """
        Read the input and build the spatial weights.

        Returns a namespace with the statistic class, the input layer, all
        features, one value array per field (NULL features removed), the
        validity mask, the weights and the parsed parameters.
        """
        # esda/libpysal are imported here, not at module level, so that a
        # missing or broken installation produces a clear message instead of
        # preventing the plugin from loading.
        numba_disabled = disable_broken_numba()
        try:
            import esda
            from esda import Moran
            from libpysal.weights.distance import DistanceBand
            from libpysal.weights.contiguity import Queen
            from libpysal.weights import KNN
            statistic = getattr(esda, esda_class)
        except Exception as e:
            raise QgsProcessingException(
                f"{dependency_error_message(str(e))}\n\nOriginal error: {e}"
            )

        source       = self.parameterAsVectorLayer(parameters, self.INPUT, context)
        weights_type = self.parameterAsEnum(parameters, self.WEIGHTS_TYPE, context)
        binary       = self.parameterAsBoolean(parameters, self.BINARY_WEIGHTS, context)
        dist_metric  = self.parameterAsEnum(parameters, self.DISTANCE_METRIC, context)
        p_metric     = 1 if dist_metric == 1 else 2
        row_std      = self.parameterAsBoolean(parameters, self.ROW_STANDARDIZE, context)

        if numba_disabled:
            feedback.pushWarning(NUMBA_DISABLED_WARNING)

        if weights_type == 0 and not binary:
            if self.CONTINUOUS_WEIGHTS_ERROR:
                raise QgsProcessingException(self.CONTINUOUS_WEIGHTS_ERROR)
            if not row_std:
                raise QgsProcessingException(CONTINUOUS_WEIGHTS_ERROR)

        if row_std and self.ROW_STANDARDIZE_IGNORED_WARNING:
            feedback.pushWarning(self.ROW_STANDARDIZE_IGNORED_WARNING)
            row_std = False

        if weights_type in (1, 2):
            if self.parameterAsBoolean(parameters, self.OPTIMIZE, context):
                feedback.pushWarning(
                    "'Optimize threshold automatically' applies to Distance Band "
                    "only and was ignored."
                )
            if not binary:
                feedback.pushWarning(
                    "'Binary weights' applies to Distance Band only and was ignored: "
                    "KNN and Queen Contiguity weights are always binary."
                )

        geom_type = source.geometryType()

        if geom_type == QgsWkbTypes.GeometryType.PointGeometry and weights_type == 2:
            raise QgsProcessingException(
                "Queen's Contiguity requires a polygon layer."
            )

        if geom_type == QgsWkbTypes.GeometryType.PolygonGeometry and weights_type in (0, 1):
            feedback.pushWarning(
                "Distance-based weights for polygon layers use feature centroids, "
                "not polygon boundaries. For topology-based weights, consider "
                "Queen's Contiguity instead."
            )

        indices = [source.fields().indexFromName(name) for name in field_names]
        features, rows, coords = [], [], []
        for feat in source.getFeatures():
            attrs = feat.attributes()
            rows.append([to_float(attrs[i]) for i in indices])
            geom = feat.geometry()
            if geom_type == QgsWkbTypes.GeometryType.PointGeometry:
                pt = geom.asPoint()
            else:
                pt = geom.centroid().asPoint()
            coords.append((pt.x(), pt.y()))
            features.append(feat)

        columns = np.array(rows, dtype=float).reshape(len(rows), len(field_names)).T

        # esda standardises with y.mean() / y.std(), which are not NaN-safe:
        # a single NULL would corrupt the statistic for every feature, so
        # NULL features are removed here and written back as NaN.
        nan_mask = np.isnan(columns).any(axis=0)
        n_nan    = int(nan_mask.sum())
        if n_nan > 0:
            quoted = ' or '.join(f"'{name}'" for name in field_names)
            feedback.pushWarning(
                f"{n_nan} feature(s) with NULL/NaN in {quoted} will be "
                f"excluded from computation. Their result fields will be NaN."
            )
        valid  = ~nan_mask
        values = [col[valid] for col in columns]
        coords = [c for c, v in zip(coords, valid) if v]

        n_valid = int(valid.sum())
        if n_valid < 3:
            raise QgsProcessingException(
                f"At least 3 valid features are required. "
                f"Only {n_valid} remain after excluding NULL/NaN values."
            )
        if any(v.std() == 0 for v in values):
            raise QgsProcessingException(zero_variance_message)

        feedback.setProgress(10)

        if weights_type in (0, 1) and source.crs().isGeographic():
            feedback.pushWarning(
                "The layer CRS uses geographic coordinates (degrees). "
                "Distance Band and KNN thresholds will be in decimal degrees, "
                "not metric units. Consider reprojecting to a projected CRS "
                "before using distance-based weights."
            )

        if weights_type == 2:
            # Built from the layer's own geometries, so layer filters and the
            # NULL exclusion above are respected (Queen.from_shapefile would
            # read the whole file).
            from shapely.wkt import loads as wkt_loads
            valid_geoms = [
                wkt_loads(feat.geometry().asWkt())
                for feat, v in zip(features, valid) if v
            ]
            w = Queen.from_iterable(valid_geoms)
            weights_label = "Queen's Contiguity"

        elif weights_type == 1:
            knn_k = self.parameterAsInt(parameters, self.KNN_K, context)
            if knn_k >= n_valid:
                raise QgsProcessingException(
                    f"KNN requires k < number of valid features. "
                    f"Got k={knn_k}, valid features={n_valid}."
                )
            w = KNN(coords, k=knn_k, p=p_metric)
            weights_label = f'KNN  k={knn_k}  p={p_metric}'

        else:
            threshold = self._distance_threshold(
                parameters, context, feedback, coords, values[0],
                p_metric, binary, DistanceBand, Moran,
            )
            w = DistanceBand(coords, threshold=threshold, p=p_metric, binary=binary)
            weights_label = (
                f'Distance Band  threshold={threshold:.4f}  '
                f'binary={binary}  p={p_metric}'
            )

        feedback.setProgress(40)
        feedback.pushInfo(f'Weights: {weights_label}')

        return SimpleNamespace(
            statistic=statistic,
            source=source,
            features=features,
            values=values,
            valid=valid,
            n_nan=n_nan,
            w=w,
            weights_label=weights_label,
            transform='R' if row_std else 'B',
            permutations=self.parameterAsInt(parameters, self.PERMUTATIONS, context),
            two_tailed=self.parameterAsBoolean(parameters, self.TWO_TAILED, context),
        )

    def _distance_threshold(self, parameters, context, feedback, coords, y,
                            p_metric, binary, DistanceBand, Moran):
        if not self.parameterAsBoolean(parameters, self.OPTIMIZE, context):
            threshold = self.parameterAsDouble(parameters, self.THRESHOLD, context)
            if not threshold:
                threshold = min_threshold_from_coords(coords, p_metric)
                feedback.pushInfo(
                    f'No threshold provided; using minimum spanning distance: '
                    f'{threshold:.4f}'
                )
            return threshold

        min_t  = self.parameterAsDouble(parameters, self.MIN_T, context)
        max_t  = self.parameterAsDouble(parameters, self.MAX_T, context)
        step_t = self.parameterAsDouble(parameters, self.STEP_T, context)
        if step_t <= 0 and max_t <= 0:
            d_min = min_threshold_from_coords(coords, p_metric)
            if d_min == 0:
                raise QgsProcessingException(
                    "Cannot auto-derive distance range: all points appear "
                    "to share the same location."
                )
            min_t  = d_min
            max_t  = d_min * 5.0
            step_t = d_min * 0.5
            feedback.pushInfo(
                f'No range provided; auto-derived from data: '
                f'min={min_t:.4f}  max={max_t:.4f}  step={step_t:.4f}'
            )
        elif step_t <= 0 or max_t <= min_t:
            raise QgsProcessingException(
                "Threshold optimization requires Step > 0 and "
                "Maximum distance > Minimum distance."
            )

        feedback.pushInfo('Optimizing distance threshold (Moran z_norm criterion)…')
        best_t, best_z = min_t, -1e9
        for t in np.arange(min_t, max_t + step_t, step_t):
            w_tmp = DistanceBand(coords, threshold=t, p=p_metric, binary=binary)
            z = Moran(y, w_tmp).z_norm
            if z > best_z:
                best_t, best_z = t, z
        feedback.pushInfo(f'Optimal threshold: {best_t:.4f}')
        if best_z < 1.96:
            feedback.pushWarning(
                f"At the chosen distance the global Moran's I z-score is only "
                f"{best_z:.2f} (below 1.96, p > 0.05): no significant spatial "
                f"autocorrelation was found in the search range, so the chosen "
                f"distance is arbitrary. Consider setting the distance threshold "
                f"explicitly."
            )
        return best_t

    @staticmethod
    def _expand(data, values, fill=float('nan'), dtype=float):
        """Place per-valid-feature results into an array over all features."""
        out = np.full(len(data.features), fill, dtype=dtype)
        out[data.valid] = values
        return out

    def _write_output(self, parameters, context, feedback, data, new_fields,
                      rows, label):
        """Write the input features plus one list of new values per feature."""
        out_fields = QgsFields(data.source.fields())
        for name, field_type in new_fields:
            out_fields.append(QgsField(name, field_type))

        (sink, dest_id) = self.parameterAsSink(
            parameters, self.OUTPUT, context,
            out_fields, data.source.wkbType(), data.source.sourceCrs(),
        )

        for feat, extra in zip(data.features, rows):
            out_feat = QgsFeature(out_fields)
            out_feat.setGeometry(feat.geometry())
            out_feat.setAttributes(feat.attributes() + extra)
            sink.addFeature(out_feat, QgsFeatureSink.Flag.FastInsert)

        feedback.setProgress(100)
        feedback.pushInfo(
            f'{label} complete: {int(data.valid.sum())} features computed'
            + (f', {data.n_nan} excluded (NULL)' if data.n_nan > 0 else '')
            + f'  |  {data.weights_label}'
        )

        if data.source.geometryType() == QgsWkbTypes.GeometryType.PointGeometry:
            qml_name = self.STYLE_POINT
        else:
            qml_name = self.STYLE_POLYGON
        qml = os.path.join(os.path.dirname(__file__), '..', 'layer_style', qml_name)
        if os.path.exists(qml):
            context.layerToLoadOnCompletionDetails(dest_id).setPostProcessor(
                StylePostProcessor.create(qml)
            )

        return {self.OUTPUT: dest_id}


class MoranAlgorithm(LisaAlgorithm):
    """Shared execution for univariate and bivariate local Moran's I."""

    STYLE_POINT = 'moran_class.qml'
    STYLE_POLYGON = 'moran_class_poly.qml'

    # Set by each subclass.
    FIELD_PARAMETERS = ()
    ESDA_CLASS = None
    ZERO_VARIANCE_MESSAGE = None
    LABEL = None

    ROW_STANDARDIZE_DEFAULT = True
    BINARY_HELP = (
        'Checked: neighbours count equally. Unchecked: weight decreases with distance '
        '(Distance Band only; requires Row standardization).'
    )
    ROW_STANDARDIZE_HELP = (
        'Normalises each row so weights sum to 1. On by default. '
        'It changes the scale of LISA_I and SP_LAG (SP_LAG becomes the average of the '
        'neighbours), not the p-values or clusters.'
    )

    # CLUSTER codes (1=HH, 2=LL, 3=LH, 4=HL) from PySAL quadrants (1=HH, 2=LH, 3=LL, 4=HL).
    GEODA_CLUSTER = {1: 1, 2: 3, 3: 2, 4: 4}

    def _add_moran_inference_parameters(self):
        self._add_inference_parameters(
            'Random permutations', 1,
            'Monte Carlo simulations to compute the p-value (conditional permutation, '
            'Anselin 1995). Default 999. At least '
            '1 is required: esda offers no analytical approximation for local Moran\'s I.',
            'Doubles the p-value, as in the original plugin and versions 3.x. One-tailed is the default.',
            with_seed=True,
        )

    def processAlgorithm(self, parameters, context, feedback):
        field_names = [self.parameterAsString(parameters, p, context)
                       for p in self.FIELD_PARAMETERS]
        data = self._prepare(parameters, context, feedback, field_names,
                             self.ESDA_CLASS, self.ZERO_VARIANCE_MESSAGE)
        from libpysal.weights import lag_spatial

        np.random.seed(self.parameterAsInt(parameters, self.SEED, context))
        # n_jobs=1: joblib cannot safely start worker processes inside QGIS.
        statistics = data.statistic(*data.values, data.w,
                                    transformation=data.transform,
                                    permutations=data.permutations,
                                    keep_simulations=True, n_jobs=1)
        feedback.setProgress(75)

        p = directed_pseudo_p(statistics.Is, statistics.rlisas, np.float64)
        # min() caps p at 0.5, which only matters for an even number of permutations.
        p = np.minimum(p, 1.0 - p)
        if data.two_tailed:
            p = np.minimum(p * 2.0, 1.0)

        # esda has row-standardised w in place when requested, so this lag is
        # the weighted average of the neighbours' values in that case.
        lag = lag_spatial(data.w, data.values[-1])

        lisa_out  = self._expand(data, statistics.Is)
        z_out     = self._expand(data, statistics.z_sim)
        lag_out   = self._expand(data, lag)
        p_out     = self._expand(data, p)
        p_fdr_out = self._expand(data, fdr_bh(p))
        q_out     = self._expand(data, statistics.q, fill=0, dtype=int)

        rows = []
        for i, is_valid in enumerate(data.valid):
            q = int(q_out[i]) if is_valid else None
            if q is None:
                cluster = None
            elif p_out[i] > 0.05:
                cluster = 0
            else:
                cluster = self.GEODA_CLUSTER.get(q, 0)
            rows.append([
                float(lisa_out[i]), float(z_out[i]), float(lag_out[i]),
                float(p_out[i]), q, cluster, float(p_fdr_out[i]),
            ])

        new_fields = [
            ('LISA_I',  QVariant.Double),
            ('Z_score', QVariant.Double),
            ('SP_LAG',  QVariant.Double),
            ('p_value', QVariant.Double),
            ('q_value', QVariant.Int),
            ('CLUSTER', QVariant.Int),
            ('p_fdr',   QVariant.Double),
        ]
        return self._write_output(parameters, context, feedback, data,
                                  new_fields, rows, self.LABEL)
