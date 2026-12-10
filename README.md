<p align="center">
  <img src="hotspot.png" alt="Hotspot Analysis Plugin" width="80">
</p>

# Hotspot Analysis v4: Geographical cluster detection

Modernized and maintained by **Abimael Cereda Junior**  
Email: **ceredajunior@geografiadascoisas.com.br**  
Repository: https://github.com/geografiadascoisas/HotSpotAnalysis_Plugin  
Issue tracker: https://github.com/geografiadascoisas/HotSpotAnalysis_Plugin/issues

Based on the original **HotSpotAnalysis Plugin** by
**Daniele Oxoli, Gabriele Prestifilippo, Daniele Bertocchi & Marcos Zurbaràn**
(Politecnico di Milano)  
Repository: https://github.com/danioxoli/HotSpotAnalysis_Plugin

> Oxoli, D., Prestifilippo, G., Bertocchi, D., Zurbaràn, M. (2017).
> Enabling spatial autocorrelation mapping in QGIS: The Hotspot Analysis Plugin.
> *GEAM. Geoingegneria Ambientale e Mineraria*, 151(2), 45–50.

---

## Overview

Hotspot Analysis v4 is a QGIS plugin implementing **Local Indicators of Spatial Association (LISA)** using the Python libraries **libpysal** and **esda**. Version 4 migrates the plugin to the **QGIS Processing framework**, making all three algorithms available in the Processing Toolbox, the Graphical Modeler and batch processing - with no custom dialog required.

The plugin is designed to be **scientific and didactic**: each methodological choice is either a parameter or a fixed, documented default, and this documentation explains the reasoning behind each one, aligned with the original references and GeoDa conventions.

In the QGIS Plugin Repository the plugin is listed under its historical name **Hotspot Analysis v3**; the current plugin version is 4.1.0.

Available in the QGIS **Processing Toolbox** under *Hotspot Analysis → LISA*:

- **Getis-Ord Gi\***  
  Detection of significant hotspots (high–high clusters) and coldspots (low–low clusters).

- **Local Moran's I (univariate)**  
  Identification of local autocorrelation and spatial cluster/outlier patterns (HH, LL, HL, LH).

- **Local Moran's I (bivariate)**  
  Measures cross-variable local association between two spatial attributes.

The output layer keeps all original attributes and adds:

- `Z_score` and `p_value` (all algorithms)
- `p_fdr`: Benjamini-Hochberg adjusted p-value for multiple comparisons (all algorithms)
- `LISA_I`, `SP_LAG`, `q_value` and `CLUSTER` (Moran algorithms only)

See *Output Fields* for details.

### Quick start (Python console)

```python
import processing

result = processing.run('hotspotanalysis:getisordgistar', {
    'INPUT': '/path/to/demo_data.shp',
    'FIELD': 'attribute1',
    'WEIGHTS_TYPE': 0,        # 0 = Distance Band, 1 = KNN, 2 = Queen (polygons)
    'THRESHOLD': None,        # empty: smallest distance giving every feature a neighbour
    'PERMUTATIONS': 999,
    'OUTPUT': 'memory:',
})
```

The Moran algorithms are `hotspotanalysis:moranlocal` (parameter `FIELD`) and `hotspotanalysis:moranlocalbv` (parameters `FIELD_X` and `FIELD_Y`). Run `processing.algorithmHelp('hotspotanalysis:moranlocal')` to list all parameters.

---

## NEW in Version 4.1

- **Gi\* follows Ord & Getis (1995) exactly**: Gi\* now uses binary weights only and ignores row standardization (see *Binary weights* and *Validation*).
- **Row standardization is on by default for both Moran algorithms**, as in GeoDa. `LISA_I` and `SP_LAG` then equal GeoDa's values.
- **New Moran output fields** `LISA_I`, `SP_LAG`, `CLUSTER`, and a **Random Seed** parameter in all three algorithms.
- **Simpler dialogs**: essential parameters first; distance metric, threshold optimisation, two-tailed p-value and seed under *Advanced Parameters*.
- **Fixes**: QGIS 4.4 (NumPy 2.5 / numba), NULL values on QGIS 3.x, Moran with 0 permutations, automatic distance threshold (metric and rounding).
- Permutation p-values are computed by the plugin, so a future change of the esda default (to two-sided) will not change them.

---

## NEW in Version 4.0

- **Processing framework migration**: all three algorithms are now available in the QGIS Processing Toolbox, Graphical Modeler and Python console (`processing.run(…)`). No custom dialog.
- **Qt5/Qt6 compatible** via `qgis.PyQt` - works on QGIS 3.22+ and QGIS 4.x.
- **Scientific corrections** aligned with GeoDa and original references:
  - `G_Local` now uses `star=True` - the correct definition of Gi* (previously missing, causing Gi to be computed instead)
  - p-values use `1 − Φ(|Z|)` - one-tailed with absolute Z-score, consistent with Anselin (1995) and Ord & Getis (1995). The esda default `1 − Φ(Z)` (signed, directional) caused cold spots to be invisible; fixed. Optional **Two-tailed p-value** checkbox for v1/v3.x compatibility
- **New user parameters**:
  - **Binary vs continuous weights** (`binary=True/False`) - choose between binary (0/1) neighbourhood weights or continuous distance-decay weights
  - **Distance metric** - Euclidean (p=2, standard) or Manhattan (p=1, original danioxoli default)
- **Automatic threshold detection** using maximum nearest-neighbour distance (KDTree-based), applied when no threshold is provided
- Full scientific documentation in this README with formulas, parameter rationale and GeoDa alignment table

---

## About this plugin

I am [Abimael Cereda Junior](https://www.linkedin.com/in/abimael-cereda-junior/) - geographer, MSc and PhD in Urban Engineering, senior researcher at UnB and
professor in post-graduate programs. For 25 years I have been building Geographic
Intelligence operations: turning geoinformation into strategic decision-making
tools for clients like the World Bank, Sabesp, CPFL, Brazil's Ministry of
Social Development and UNDP. I founded
[Geografia das Coisas®](https://geografiadascoisas.com.br).

I say all this not to boast, but because it matters for understanding this
plugin: my background is spatial analysis and decision-making, not software
engineering. I have never thought of myself as a developer.

That said - I have been writing code since before my undergraduate degree.
Basic on a TK-85, Pascal and whatever came after. So perhaps a more honest
description is: I have always been a geographer who codes, even if I never
wore the developer hat officially.

This plugin has always been more about methodology than software. I use it in
my classes and consulting work to teach spatial statistics in a transparent,
reproducible way. For years I kept a private adapted version for teaching -
one that worked, but that I never felt confident enough to publish, partly
because I never thought of myself as a real developer.

The original plugin was developed by Daniele Oxoli et al. at Politecnico di
Milano in 2017. Over time, updates to Python libraries and QGIS itself broke
several parts of it - the plugin simply stopped working on QGIS 3.22 and
above. **Version 3** was a public release to bring it back to life: fixing
library compatibility, interface errors and basic stability. The calculations
themselves were not touched.

But something had always bothered me: even when it worked, the results did not
consistently match those from reference implementations. That methodological
discrepancy was the real motivation for going further.

**Version 4**, released in 2026 with the support of Claude Code, is a full
methodological revision - and the one that finally felt worth the effort of
doing properly. The calculations were reviewed step by step against Anselin's
LISA framework, correcting a silent error in the Gi* statistic (`star=True`
was missing) and fixing the p-value formula for cold spots. The plugin now
aligns with current community best practices and produces results consistent
with reference implementations.

The work with Claude Code accelerated the technical side considerably, but
always under close methodological oversight. Every calculation, every parameter
choice, every design decision was reviewed and validated by me. AI can help
write and organize code; it cannot replace the domain knowledge required to get
spatial statistics right.

The motivation was never just to rewrite the code. It was to make these tools
genuinely available to the whole community - working reliably across any
current or future version of QGIS, scientifically sound and open to everyone.

If you find errors or have questions, please open an issue on GitHub -
methodological questions especially welcome.

---

## NEW in Version 3.0.2

- Dependency Guard (blocking): the plugin now checks for required libraries (libpysal, esda) before starting. If missing, QGIS shows a clear message and the dialog does not open.
- Layer Guard (blocking): if the user clicks the plugin icon with no shapefile (.shp) vector layers loaded a message is displayed. The dialog will not open until the requirement is met.
- Cross-platform installation guidance: the plugin now provides system-appropriate instructions (Windows OSGeo4W, macOS app bundle Python, Linux package Python).
- Runtime stability improvements: hardened early-return logic; better detection of numeric fields; safer handling of NaN and missing values
- More explicit feedback to the user

---

## Key Improvements in Version 3.x

- Full migration from deprecated PySAL imports to **libpysal** and **esda**
- Rewritten and validated Z-score and p-value calculations for Gi\* and Moran
- Proper handling of q-values (Moran only)
- **KDTree-based** distance threshold estimation (with O(n²) fallback)
- Stable construction of:
  - Fixed Distance Band weights  
  - K-nearest neighbors (KNN)  
  - Queen contiguity weights
- Improved output layer writer with robust NaN handling
- Only numeric fields are offered for analysis
- Better stability on Windows (stdout/stderr guards)
- General code cleanup and removal of legacy logic

---

## Installation

### Plugin

Hotspot Analysis v4 can be installed in **two ways**:

1. **Directly from the official QGIS Plugin Repository** (recommended)  
2. **Manually via ZIP package** (for offline installation or unreleased versions)

#### 1. Install from the QGIS Plugin Repository (recommended)

Inside QGIS:

1. Open:
   ```
   Plugins → Manage and Install Plugins
   ```
2. Search for:
   ```
   Hotspot Analysis
   ```
3. Click:
   ```
   Install Plugin
   ```

#### 2. Install from ZIP (offline or development version)

1. Download the plugin ZIP package from the repository releases page.

2. In QGIS:
   ```
   Plugins → Install from ZIP
   ```

3. Enable the plugin:
   ```
   Plugins → Manage and Install Plugins → Hotspot Analysis
   ```

---

### Required Python Dependencies

Hotspot Analysis v4 requires two Python libraries: `libpysal` and `esda`.
These must be installed in the same Python environment used by QGIS.
`pip` also installs their own dependencies, including **SciPy**, which the
plugin uses directly (KDTree for distances and the normal distribution for
analytical p-values).

> **Note on automatic installation:** the plugin metadata lists `libpysal` and
> `esda` in `pip_dependencies`, but QGIS itself does not read this field (checked
> in QGIS 3.44 and 4.4), so the dependencies are not installed automatically.
> **Install them with the manual commands below.**

#### Windows: OSGeo4W Shell (most users)

Open the **OSGeo4W Shell** (from the Start Menu, under QGIS) and run:
```
python -m pip install libpysal esda
```

#### Windows: standalone QGIS installer

Open the **OSGeo4W Shell** included with your QGIS installation (Start Menu,
QGIS folder) and run the same command above.

#### macOS
```
/Applications/QGIS.app/Contents/MacOS/bin/python3 -m pip install libpysal esda
```

#### Linux
```
python3 -m pip install libpysal esda
```

---

### Troubleshooting: `Numba needs NumPy X or less`

QGIS 4.x can ship a newer NumPy than the installed `numba` supports (for
example, QGIS 4.4 ships NumPy 2.5 while numba 0.65 requires NumPy ≤ 2.4).
`libpysal` imports numba internally (via `Gabriel` weights), so it would
fail to load even though you did not ask for numba.

**Since v4.1.0 this is handled automatically:** when numba is installed but
cannot be imported, the plugin makes `libpysal`/`esda` use their pure-Python
fallback and shows a warning in the log. Results are identical; permutations
may be slower on large layers.

If you prefer to restore numba acceleration, open the OSGeo4W Shell and run:
```
python -m pip install --upgrade numba
```

This only helps once a numba release supports the NumPy version shipped with
your QGIS.

---

### Tested versions

Version 4.1.0 was tested on **QGIS 3.44 LTR** and **QGIS 4.4** (Windows,
libpysal 4.13, esda 2.8). The declared minimum is QGIS 3.22, but versions
older than 3.44 were not tested for this release; please report any problem
in the issue tracker.

---

### Requirements Before Running the Plugin

To execute any hotspot or LISA analysis:

- The input layer must be **point** or **polygon** geometry
- The layer must be in a **projected CRS** (metres, not degrees), because
  distance-based weights depend on correct distance units
- The analysis field must be **numeric**
- Any vector format is supported (GeoPackage, Shapefile, PostGIS, etc.)

---

## Methodology

### 1. Getis-Ord Gi*

**References:** Getis & Ord (1992); Ord & Getis (1995)

The Gi* statistic measures spatial concentration of a variable by comparing the local sum of values within a neighbourhood against the global sum. A positive and significant Z-score indicates a spatial cluster of high values (hot spot); a negative and significant Z-score indicates a cluster of low values (cold spot).

**Formula:**

```
        Σ_j w*_ij x_j  −  x̄ Σ_j w*_ij
Gi* = ─────────────────────────────────────────────────────────────
      s × √[ (n Σ_j w*²_ij − (Σ_j w*_ij)²) / (n−1) ]
```

where `w*_ij` are the spatial weights **including the diagonal** (location i is its own neighbour), `x̄` is the global mean, `s` is the global standard deviation and `n` is the number of observations.

**Gi vs Gi\*:** The non-starred Gi excludes location i from its own weighted sum (zero diagonal). The Gi\* includes it (`star=True`). This plugin always computes **Gi\***, which is the form implemented in GeoDa and in commercial GIS, and the form most commonly reported in the literature.

---

### 2. Local Moran's I

**Reference:** Anselin (1995)

The Local Moran's I decomposes the global Moran's I into a contribution per location, identifying statistically significant spatial clusters (similar values) and spatial outliers (dissimilar values).

**Formula:**

```
I_i = z_i Σ_j w_ij z_j
```

where `z_i = (x_i − x̄) / s` is the standardised value at location i.

**Quadrant classification (q_value):**

| Code | Label | Meaning |
|---|---|---|
| 1 | **HH** | High–High: cluster of high values |
| 2 | **LH** | Low–High: low value surrounded by high values (outlier) |
| 3 | **LL** | Low–Low: cluster of low values |
| 4 | **HL** | High–Low: high value surrounded by low values (outlier) |

---

### 3. Bivariate Local Moran's I

**References:** Anselin et al. (2002); Anselin (1995)

Measures the association between variable X at location i and the **spatial lag of variable Y** across neighbouring locations j:

```
I_i^B = z_x_i Σ_j w_ij z_y_j
```

**Methodological note - what this statistic does NOT measure:**

The Bivariate Local Moran does **not** measure whether X and Y co-occur at the same location i. It measures whether a high (or low) value of X at i is surrounded by high (or low) values of Y at its neighbours. Always complement the bivariate analysis with univariate analyses of each variable. This limitation is explicitly noted in Anselin et al. (2002) and in GeoDa's documentation.

---

## Parameters

Since v4.1.0 the algorithm dialogs show only the essential parameters. *Distance metric*, *Optimize threshold automatically* (with its Minimum / Maximum / Step), *Two-tailed p-value* and *Random Seed* are in the collapsible **Advanced Parameters** group. In Gi\*, *Binary weights* and *Row standardization* are no longer shown (see below); they are still accepted by existing models and scripts.

### Spatial weights type

| Option | When to use |
|---|---|
| **Distance Band** | All features within the threshold distance are neighbours. For polygon layers, distances are computed between centroids. |
| **KNN** | Each feature has exactly K neighbours (useful when density is uneven). For polygon layers, distances are computed between centroids. |
| **Queen's Contiguity** | Polygon layers only: polygons sharing an edge or a vertex are neighbours. Works with any vector format (Shapefile, GeoPackage, PostGIS, memory layers). |

Queen's Contiguity is available for polygon layers only; selecting it with a point layer raises an error. Distance Band and KNN are available for both layer types but use centroid coordinates for polygon layers; a warning is shown in the log when this occurs.

### Distance threshold (Distance Band)

The minimum distance that ensures every point has at least one neighbour. If left blank, the plugin computes this automatically as the maximum nearest-neighbour distance across all points (Ord & Getis 1995, recommended practice), measured with the selected *Distance metric*.

Fixed in v4.1.0: up to v4.0.x this automatic distance was always Euclidean (with Manhattan selected, 16 of the 4000 demo points had no neighbour), and a rounding difference between the plugin and libpysal could leave the farthest feature without neighbours, or drop some of several equidistant neighbours (on the regular demo polygon grid, cells had 1 to 4 neighbours instead of 4).

### Optimize threshold automatically (advanced)

Distance Band only. Tests all thresholds between *Minimum distance* and *Maximum distance* at the given *Step* and selects the one that maximises the global Moran's I z-score. Computationally intensive for large datasets.

The maximum is taken even when no distance in the range shows significant autocorrelation; the chosen distance is then arbitrary. Since v4.1.0 a warning is written to the log when the chosen z-score is below 1.96 (p > 0.05). Some commercial GIS tools for incremental spatial autocorrelation instead report the first significant peak; prefer an explicit, theory-based distance when possible.

### Binary weights (0/1)

| Setting | Effect |
|---|---|
| **Checked (binary=True)** | All neighbours within the threshold receive weight 1; all others receive 0. GeoDa default for distance bands. |
| **Unchecked (binary=False)** | Weights decay with distance (continuous). Distance Band only. **Local Moran's I only.** |

**Local Moran's I (univariate and bivariate):** both options are valid; the choice should reflect the research hypothesis. Continuous weights require Row standardization: without it, `esda` applies its binary transform (`'B'`), which converts every non-zero weight to 1 and silently discards the distance decay. Since v4.1.0 this combination stops with an explanatory error.

**Getis-Ord Gi\*: binary weights only (since v4.1.0).** Gi\* adds the feature itself to its neighbourhood with weight 1. With continuous weights in map units (1/distance, e.g. 1/5000 m), the neighbours' weights are thousands of times smaller than the feature's own weight, and Gi\* reduces to the feature's own standardized value: on the demo data, the Gi\* z-score of a widely used commercial GIS with inverse-distance weights has correlation 1.0000 with the feature's own standardized value, against 0.31 with binary weights. There is no established convention for the self-weight with continuous weights, and esda's analytical Gi\* variance assumes binary weights. Gi\* therefore stops with an explanatory error when *Binary weights* is unchecked. Getis & Ord (1992) define Gi\*(d) with binary distance weights.

### Distance metric

| Option | Parameter | When to use |
|---|---|---|
| **Euclidean (p=2)** | Standard straight-line distance | Default for geographic data in projected CRS. GeoDa default. |
| **Manhattan (p=1)** | Sum of absolute differences in each axis | Grid-like urban street networks. Original danioxoli default. |

### Row standardization

Divides each weight by the row sum so all rows sum to 1.

- **Local Moran's I (univariate and bivariate): on by default since v4.1.0**, as in GeoDa (always on for LISA) and the default of a widely used commercial GIS. It changes the scale of `LISA_I` and `SP_LAG` (`SP_LAG` becomes the average of the neighbours); p-values and clusters are unchanged apart from rare rounding ties. Unchecked, `LISA_I` is the unstandardized local Moran's I.
- **Getis-Ord Gi\*: no effect, ignored** (a warning is written to the log). The Gi\* z-score of Ord & Getis (1995) does not change when all weights of a feature are multiplied by the same constant; commercial implementations of the same formula give identical results with and without standardization (see *Validation*). Up to v4.0.x, checking it changed the Gi\* z-score by up to 2.4 units, because esda's analytical variance assumes binary weights. The parameter is kept so that existing models keep working.

### Random permutations

| Value | Effect |
|---|---|
| **0** | Normal approximation (analytic p-value; fast). **Gi\* only**; local Moran (univariate and bivariate) requires at least 1 permutation |
| **999** | Default for all algorithms; follows GeoDa and PySAL conventions |
| **9999** | Higher precision; use for publication-quality results |

All three algorithms default to **999 permutations**, consistent with GeoDa and PySAL/esda (Anselin 1995; Ord & Getis 1995). The permutation procedure is statistically identical across Gi*, Local Moran's I, and Bivariate Local Moran's I; there is no methodological basis for using a different default between them. For Gi\*, set to 0 for a fast analytical approximation (normal distribution), which is less robust for small or irregular neighbourhood structures. `esda` provides no analytical approximation for local Moran's I, so both Moran algorithms require at least 1 permutation (as in GeoDa).

---

## P-values

### Formula

All p-values are **one-tailed, in the direction of the observed value**, so hot spots and cold spots (or positive and negative local Moran values) are treated symmetrically.

**With permutations (default, 999; all algorithms):** conditional permutation pseudo p-value (Anselin 1995):

```
p = (k + 1) / (P + 1)
```

where P is the number of permutations and k the number of permuted statistics at least as extreme as the observed one, counted in the tail where the observed value lies. This is the same value as esda's current `p_sim`; since v4.1.0 the plugin computes it itself, so a future change of the esda default will not change the results.

**With permutations = 0 (Gi\* only):** analytical p-value from the normal approximation of the Gi\* z-score (Ord & Getis 1995):

```
p = 1 − Φ(|Z|)
```

where Φ is the standard normal CDF. The Moran algorithms always use permutations.

In both cases `Z_score` gives the direction (sign) and `p_value` the significance. For Gi\*, `Z_score` is always the analytical z-score; for the Moran algorithms it is the z-score of the observed value against the permutation distribution (as in esda).

Under the normal approximation, the p-value thresholds correspond to these |Z| values:

| |Z| | p (one-tailed \|Z\|) | Confidence level |
|---|---|---|
| ≥ 1.65 | ≤ 0.050 | 90% |
| ≥ 1.96 | ≤ 0.025 | 95% |
| ≥ 2.58 | ≤ 0.005 | 99% |

### Why |Z|, not the signed Z?

Using the raw signed Z in `1 − Φ(Z)` gives a **directional** p-value:

- For hot spots (Z > 0): `1 − Φ(Z)` → small → correctly identified as significant
- For cold spots (Z < 0): `1 − Φ(Z)` → close to 1 → cold spots **never appear significant**

This is methodologically wrong: a cold spot at Z = −2.58 is just as statistically significant as a hot spot at Z = +2.58. Using `1 − Φ(|Z|)` treats both directions correctly and symmetrically. The **direction** of the cluster (hot or cold) is already encoded in the sign of the Z_score - p_value is the measure of significance, not of direction.

Up to v3.x the plugin used the signed form, which made cold spots invisible in the output style. Since v4.0, the analytical Gi\* p-value uses `1 − Φ(|Z|)`, and the permutation p-values of all three algorithms are counted in the tail of the observed value, which is the same principle.

### Default QML classification

**Gi\*:** the default output style classifies features using **p_value as the primary significance criterion** and **sign(Z_score) as the secondary direction criterion**. This approach follows GeoDa and the original references: p_value measures whether the association is statistically significant; the sign of Z_score identifies the direction (hot or cold cluster).

| Condition | Label |
|---|---|
| Z_score < 0 AND p_value ≤ 0.005 | coldspot 99% confidence |
| Z_score < 0 AND 0.005 < p_value ≤ 0.025 | coldspot 95% confidence |
| Z_score < 0 AND 0.025 < p_value ≤ 0.050 | coldspot 90% confidence |
| p_value > 0.050 | not significant |
| Z_score > 0 AND 0.025 < p_value ≤ 0.050 | hotspot 90% confidence |
| Z_score > 0 AND 0.005 < p_value ≤ 0.025 | hotspot 95% confidence |
| Z_score > 0 AND p_value ≤ 0.005 | hotspot 99% confidence |

Under the normal approximation with `1 − Φ(|Z|)`, the p_value thresholds correspond exactly to the Z_score ranges |Z| ≥ 1.65 (90%), ≥ 1.96 (95%), ≥ 2.58 (99%). With permutation-based p-values the two can diverge, making the p_value-primary approach the only correct one for both modes.

**Local Moran's I (univariate and bivariate):** the default style shows the quadrant `q_value` (HH, LH, LL, HL) of features with `p_value ≤ 0.05`, and "Not Significant" otherwise.

### Two-tailed option (v1 compatibility)

Checking **Two-tailed p-value** doubles the default p:

```
p_two = min(2 × p, 1.0)
```

This replicates v3.x/v1 plugin behavior and also matches the convention used by a major commercial GIS implementation. Use this option to compare outputs with v3.x results or with external analyses computed with two-tailed p-values. One-tailed remains the recommended default.

> **Note for users of v3.x:** v3.x applied a two-tailed conversion using the *signed* Z-score (`p_norm * 2`, where `p_norm = 1 − Φ(Z)`), which caused cold spots to receive p ≈ 1.0 and disappear from the output style. v4.0 corrects this: uses `1 − Φ(|Z|)` so hot and cold spots are treated symmetrically and classifies features by p_value (primary) + sign(Z_score) (direction), aligned with GeoDa and Anselin (1995).

---

## Alignment with GeoDa and original references

| Aspect | GeoDa | This plugin (v4) |
|---|---|---|
| Gi* variant | star=True | star=True ✓ |
| P-value direction | one-tailed | one-tailed ✓ |
| Distance band default | binary=True | binary=True ✓ (configurable) |
| KNN distance | Euclidean (p=2) | Euclidean ✓ (configurable) |
| Row standardization (Moran) | always on | on by default ✓ (configurable) |
| Row standardization (Gi\*) | always on | ignored (no effect on Gi\* z) |
| Quadrants HH/LH/LL/HL | 1/2/3/4 | 1/2/3/4 ✓ |
| Computation engine | C++ (GeoDa) | libpysal/esda (PySAL) |

The libpysal/esda library is maintained by the **PySAL developers network**, which shares the same scientific lineage as GeoDa (both rooted in Luc Anselin's work at the GeoDa Center). The formulas are identical; only the implementation language differs.

---

## Implementation Audit: v1, GeoDa, a commercial GIS and the Literature

This section documents a systematic comparison of implementation choices across four reference points: the original danioxoli plugin (v1/v3.x), GeoDa 1.22, a widely used commercial GIS and the scientific literature (Anselin 1995; Ord & Getis 1995). The audit drove all corrections introduced in v4 and is provided here so that results can be independently reproduced and compared.

---

### Full comparison table (Getis-Ord Gi*)

| Aspect | Literature | danioxoli v1/v3.x | GeoDa 1.22 | Commercial GIS | **This plugin (v4)** |
|---|---|---|---|---|---|
| Gi* variant (`star`) | `star=True` [1] | `star=False` ✗ | `star=True` ✓ | `star=True` ✓ | `star=True` ✓ |
| p-value formula | normal approximation of z [1]; conditional permutation [2] | `(1 − Φ(Z)) × 2` ✗ | permutation pseudo p, one-tailed | `2 × (1 − Φ(\|Z\|))` | permutation pseudo p, one-tailed; `1 − Φ(\|Z\|)` with 0 permutations ✓ |
| Z-score sign flip | None | `if mean(y) ≤ 0: Z ← −Z` ✗ | None | None | None ✓ |
| Weight type | Binary [1] | `binary=False` (continuous) | `binary=True` ✓ | Binary (default) | binary only ✓ (since v4.1) |
| Distance metric | Euclidean | Manhattan (p=1) | Euclidean | Euclidean | Euclidean ✓ (configurable) |
| Map classification | p_value primary [1][2] | Z-score ranges only | p_value primary ✓ | Z-score ranges (≡ two-tailed p) | p_value primary ✓ |
| Output field names | - | `Z-score`, `p-value` (hyphens) ✗ | - | - | `Z_score`, `p_value` (underscores) ✓ |

For Local Moran's I the same p-value and classification principles apply. The `q_value` quadrant encoding (1=HH, 2=LH, 3=LL, 4=HL) matches GeoDa and Anselin (1995) in all versions.

---

#### Note on `binary=False` (continuous weights)

The original plugin used `DistanceBand(coords, threshold=d, binary=False)`, applying distance-decay weights instead of the binary 0/1 weights used by GeoDa and most published applications. This is not incorrect - continuous weights are consistent with the theoretical formulation of Getis & Ord (1992) - but it diverges from the GeoDa default without documentation and produces different numerical results. In v4.0, `binary=True` became the default (GeoDa convention). Since v4.1, Gi\* accepts binary weights only (see *Binary weights*); continuous weights remain available for Local Moran's I.

---

### Why p_value primary is scientifically mandatory for permutation tests

Both the commercial GIS (Z-score ranges) and v1 (Z-score × 2) imply classification by Z magnitude. Under the **normal approximation**, classifying by |Z| ≥ 1.96 and by analytic p ≤ 0.025 are mathematically equivalent, so the distinction appears cosmetic.

However, with **permutation-based p-values** the two diverge: a feature may have |Z| ≥ 1.96 under the analytic normal distribution but `p_sim > 0.025` under the empirical permutation distribution (or vice versa). In that case, using the Z magnitude classification ignores the permutation test result and produces misleading output.

Because this plugin supports permutation-based p-values (via `esda`), the only scientifically correct approach is to classify by **p_value** (whether analytic or permutation) with the sign of Z_score as the secondary direction criterion. This is the approach implemented in GeoDa and described in Anselin (1995, p. 103).

---

### p-value threshold correspondence table

Under `1 − Φ(|Z|)` (this plugin with permutations = 0):

| |Z| threshold | p_value threshold | Confidence level | Label |
|---|---|---|---|---|
| |Z| ≥ 1.645 | p ≤ 0.050 | 90% | hotspot/coldspot 90% confidence |
| |Z| ≥ 1.960 | p ≤ 0.025 | 95% | hotspot/coldspot 95% confidence |
| |Z| ≥ 2.576 | p ≤ 0.005 | 99% | hotspot/coldspot 99% confidence |

Under `2 × (1 − Φ(|Z|))` (two-tailed convention of the commercial GIS):

| |Z| threshold | two-tailed p threshold | Commercial GIS label |
|---|---|---|---|
| |Z| ≥ 1.645 | p ≤ 0.100 | 90% confidence |
| |Z| ≥ 1.960 | p ≤ 0.050 | 95% confidence |
| |Z| ≥ 2.576 | p ≤ 0.010 | 99% confidence |

The **Two-tailed p-value** option in v4 (`p × 2`) replicates the two-tailed convention of the commercial GIS and of v3.x and shifts p_value thresholds accordingly.

---

### References for this audit

[1] Ord, J.K. & Getis, A. (1995). *Local Spatial Autocorrelation Statistics: Distributional Issues and an Application*. Geographical Analysis, 27(4), 286–306. - defines Gi\* with the self-weight included and its standardized z-score, evaluated against the normal distribution.

[2] Anselin, L. (1995). *Local Indicators of Spatial Association - LISA*. Geographical Analysis, 27(2), 93–115. - defines the local Moran's I, its conditional permutation test, significance classification by p-value threshold and cluster direction by sign of the local statistic.

[3] GeoDa workbook, local spatial autocorrelation: https://geodacenter.github.io/workbook/6a_local_auto/lab6a.html - p_value-primary significance and cluster maps, with p-values from conditional permutation (pseudo p).

[4] Documentation of the hot spot analysis (Getis-Ord Gi\*) tool of a widely used commercial GIS - uses two-tailed p and classifies by Z_score ranges. Numerically equivalent to one-tailed classification under the normal approximation but diverges for permutation p-values.

[5] Oxoli, D., Prestifilippo, G., Bertocchi, D., Zurbaràn, M. (2017). *Enabling spatial autocorrelation mapping in QGIS: The Hotspot Analysis Plugin*. GEAM, 151(2), 45–50. - original publication of the danioxoli plugin (v1).

[6] esda library (PySAL), `G_Local` and `Moran_Local`: https://pysal.org/esda/ - provides the statistics, permutations and analytical Gi\* z-score used by this plugin. The plugin computes the p-values itself from esda's z-scores and permutations (see *P-values*).

---

## Output Fields

| Field | Description |
|---|---|
| `LISA_I` | Raw local Moran's I, as GeoDa's "LISA I" (Moran algorithms only) |
| `Z_score` | Standardized measure of local association |
| `SP_LAG` | Spatial lag of the analysis field; with row standardization, the average of the neighbours, as GeoDa (Moran algorithms only) |
| `p_value` | One-tailed significance value (aligned with GeoDa; see *P-values* section) |
| `q_value` | Moran quadrant: 1=HH, 2=LH, 3=LL, 4=HL (Moran algorithms only) |
| `CLUSTER` | GeoDa cluster code: 0=not significant (p > 0.05), 1=HH, 2=LL, 3=LH, 4=HL (Moran algorithms only) |
| `p_fdr` | Benjamini-Hochberg adjusted p-value for multiple comparisons (all algorithms) |

---

## Validation against GeoDa and ArcGIS Pro (v4.1.0)

Measured on the plugin's demo data (4000 points and 1500 polygons) with Distance Band (11 000 m), KNN (k = 8) and Queen contiguity, against GeoDa (pygeoda 0.1.3) and ArcGIS Pro 3.8 (`HotSpots`, `ClustersOutliers`), all with plugin defaults.

| Result | Reference | Agreement |
|---|---|---|
| Gi\* z-score (permutations = 0) | ArcGIS Pro, Standardization `ROW` or `NONE` | identical (max. difference 2 × 10⁻¹⁵) |
| Gi\* p-value, two-tailed option (permutations = 0) | ArcGIS Pro | identical (max. difference 3 × 10⁻⁸) |
| Moran `LISA_I` and `SP_LAG` (univariate and bivariate) | GeoDa | identical (max. difference 10⁻¹¹) |
| Moran `LISA_I` | ArcGIS Pro, Standardization `ROW` | identical (max. difference 10⁻¹⁴) |
| Permutation p-values, significance at 0.05 (999 permutations) | GeoDa / ArcGIS Pro | same decision for 97.7–98.8 % of features |

Permutation p-values cannot agree digit for digit: each program uses its own random generator. The differences are of the same size as between GeoDa and ArcGIS Pro themselves (98.4 % agreement) and decrease with more permutations (99.3–99.7 % at 9999).

Not comparable by design:
- The Moran `Z_score` is the permutation z (as in esda); ArcGIS Pro's `LMiZScore` uses analytical moments. They are highly correlated (r = 0.999) but not equal.
- ArcGIS Pro's `SpatialLag` field (Cluster and Outlier Analysis) is a different quantity from `SP_LAG`.
- GeoDa reports the raw G\* value, not a z-score.

*ArcGIS and ArcGIS Pro are trademarks of Esri. They are named here only to describe the numerical comparison above. This plugin is not affiliated with, sponsored or endorsed by Esri. GeoDa is developed by the Center for Spatial Data Science, University of Chicago.*

---

## Multiple Comparisons and FDR Correction

When running LISA statistics on N features, N hypothesis tests are performed simultaneously. With a naive threshold of α = 0.05, approximately 5% of features may appear significant purely by chance: false positives that increase with dataset size.

The `p_fdr` field applies the **Benjamini-Hochberg (BH) procedure** to control the False Discovery Rate, following the spatial adaptation by Caldas de Castro & Singer (2006). The algorithm:

1. Sorts all p-values in ascending order: p₍₁₎ ≤ p₍₂₎ ≤ … ≤ p₍ₙ₎
2. Computes an adjusted threshold for each rank i: `threshold(i) = (i / N) × α`
3. Returns BH-adjusted p-values that account for the multiplicity of tests

**How to use `p_fdr`:** filter or style features by `p_fdr < 0.05` or `p_fdr < 0.01` instead of `p_value`. Features that pass the FDR threshold are significant after accounting for multiple comparisons.

**Note on Bonferroni vs FDR:** Bonferroni correction (`α / N`) is far too conservative for spatial data because neighbouring features are not independent: the effective number of independent tests is much smaller than N. FDR is the standard approach for LISA, as implemented in GeoDa.

**Note on analytical p-values (permutations = 0, Gi* only):** FDR is most meaningful when applied to permutation-based pseudo p-values. When using the analytical normal approximation, `p_fdr` is still valid but provides less empirical grounding. The log will note this when permutations = 0.

---

## NULL / NaN Value Handling

Features with `NULL` or `NaN` in the analysis field are **automatically excluded** from computation. Their output fields contain `NaN` (`Z_score`, `p_value`, `p_fdr`, `LISA_I`, `SP_LAG`) or `NULL` (`q_value`, `CLUSTER`). A warning is printed in the processing log listing how many features were excluded.

The alternatives, treating NaN as zero or raising an error, would either silently distort results or prevent analysis on datasets that naturally contain gaps.

**Technical background:** the `esda` library uses `y.mean()` and `y.std()` (not their NaN-safe equivalents), so a single NULL value corrupts the mean and standard deviation used to compute the statistic for *all* features. Excluding NaN features before passing the array to `esda` prevents this silent corruption.

**For Bivariate Local Moran's I:** a feature is excluded if *either* Field X or Field Y is NULL/NaN.

**Spatial weights:** Queen's Contiguity is built directly from the valid feature geometries using `libpysal.weights.Queen.from_iterable()` with Shapely geometries converted via WKT. This approach works with any vector provider and naturally excludes NaN features, so no post-hoc subsetting is needed.

---

## References

**Statistical Foundations**  
- Getis, A.; Ord, J.K. (1992). *The Analysis of Spatial Association by Use of Distance Statistics*. Geographical Analysis, 24(3), 189–206. https://doi.org/10.1111/j.1538-4632.1992.tb00261.x  
- Ord, J.K.; Getis, A. (1995). *Local Spatial Autocorrelation Statistics: Distributional Issues and an Application*. Geographical Analysis, 27(4), 286–306. https://doi.org/10.1111/j.1538-4632.1995.tb00912.x  
- Getis, A.; Ord, J.K. (1996). *Local Spatial Statistics: An Overview*. In Longley & Batty (Eds.), Spatial Analysis: Modelling in a GIS Environment.  
- Anselin, L. (1995). *Local Indicators of Spatial Association - LISA*. Geographical Analysis, 27(2), 93–115. https://doi.org/10.1111/j.1538-4632.1995.tb00338.x  
- Wartenberg, D. (1985). *Multivariate Spatial Correlation: A Method for Exploratory Geographical Analysis*. Geographical Analysis, 17(4), 263–283. https://doi.org/10.1111/j.1538-4632.1985.tb00849.x  
- Anselin, L., Syabri, I. & Smirnov, O. (2002). *Visualizing Multivariate Spatial Correlation with Dynamically Linked Windows*. In Anselin & Rey (Eds.), New Tools for Spatial Data Analysis. CSISS.  

**Methodological Background**  
- de Smith, M., Goodchild, M., Longley, P. (2015). *Geospatial Analysis* (5th edition).  
- Rey, S.J. & Anselin, L. (2010). *PySAL: A Python Library of Spatial Analytical Methods*. In Fischer & Getis (Eds.), Handbook of Applied Spatial Analysis. Springer.  
- Caldas de Castro, M. & Singer, B.H. (2006). *Controlling the False Discovery Rate: A New Application to Account for Multiple and Dependent Tests in Local Statistics of Spatial Association*. Geographical Analysis, 38(2), 180–208. https://doi.org/10.1111/j.0016-7363.2006.00682.x

**Original Plugin Citation**  
_Oxoli, D., Prestifilippo, G., Bertocchi, D., Zurbaràn, M. (2017).  
Enabling spatial autocorrelation mapping in QGIS: The Hotspot Analysis Plugin.  
GEAM. GEOINGEGNERIA AMBIENTALE E MINERARIA, 151(2), 45–50._

---

## Additional Material

An user guide with demo exercises is included here: https://github.com/danioxoli/HotSpotAnalysis_Plugin/blob/master/test_data/Hotspot_Analysis_UserGuide.pdf

Latest presentation available here: http://www.slideshare.net/danieleoxoli/hotspot-analysis-with-qgis-foss4git-2017

**Note**: part of this material is based on earlier versions of the plugin and may not reflect the current Processing-based interface.

---

## Future work

- Improve and update the User Guide for Processing-based interface
- Add support for additional spatial weights types
- Add batch processing examples and model templates
- Explore integration with additional libpysal statistics

---

## How to cite

If you use this plugin in published work, please cite the plugin version and the original publication:

> Cereda Junior, A., Oxoli, D., Prestifilippo, G., Bertocchi, D., Zurbaràn, M. (2026). *Hotspot Analysis: LISA statistics for QGIS*, version 4.1.0. https://github.com/geografiadascoisas/HotSpotAnalysis_Plugin

> Oxoli, D., Prestifilippo, G., Bertocchi, D., Zurbaràn, M. (2017). Enabling spatial autocorrelation mapping in QGIS: The Hotspot Analysis Plugin. *GEAM. Geoingegneria Ambientale e Mineraria*, 151(2), 45–50.

The repository includes a `CITATION.cff` file, so GitHub also offers this citation under *Cite this repository*.

---

## License

_The Hotspot Analysis plugin is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation._

Copyright © 2026 Abimael Cereda Junior - [Geografia das Coisas]  
Copyright © 2021 Daniele Oxoli - [Politecnico Di Milano] | Gabriele Prestifilippo - [GISdevio]

E-mail (maintainer): ceredajunior@geografiadascoisas.com.br  
E-mail (original author): daniele.oxoli@polimi.it

___

 [GISdevio]: <https://gisdev.io/en?lang=en>
 [Politecnico Di Milano]: <https://www.polimi.it/>
 [Geografia das Coisas]: <https://github.com/geografiadascoisas>
