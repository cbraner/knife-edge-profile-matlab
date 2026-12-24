# Knife Edge Profile MATLAB Code

This repository contains MATLAB code used for image processing and optical profile extraction in a master's thesis on the optical detection of defects in knife blades used for ritual slaughter.

The code was developed as a research tool for processing blade images, performing geometric calibration, extracting a one-dimensional reflected-light intensity profile along the blade edge, and comparing optical results with microscopic documentation.

## Main MATLAB files

### `makeBladeProfile_clean.m`

Main wrapper program for the reflected-light blade profile analysis.

This script manages the workflow:

* selecting a Nikon RAW/NEF image;
* entering geometric calibration points;
* defining the blade-edge line;
* setting sampling and smoothing parameters;
* creating and saving a `session` file;
* running the profile extraction process.

The program allows either a new analysis or a repeated run using the last saved session with different sampling or smoothing parameters.

### `raw2green.m`

Pre-processing function for extracting the green channel from the RAW image.

The reflected-light profile analysis is performed on the green-channel intensity data rather than on a processed RGB/JPG image. The extracted green image is stored in the session file and used as the basis for profile measurement.

### `rerunProfile_clean_v2.m`

Core profile extraction function.

This function loads the saved session, maps the blade-edge endpoints into the rectified coordinate system, samples the green-channel intensity along the blade edge, applies optional smoothing, plots the profile, and saves the numerical and graphical output.

The output includes:

* `x_mm` — position along the blade edge in millimeters;
* `profile_raw` — raw intensity profile;
* `profile_smooth` — smoothed intensity profile;
* analysis parameters and related metadata.

### `showRectifiedGreenImage.m`

Utility script for visual quality control of the geometric calibration.

This script displays the rectified green-channel image and marks the calibration rectangle and the blade-edge line used for sampling. It was used to verify that the calibration transform and blade-edge coordinates were correctly defined.

### `plotProfileSegment_simple.m`

Utility script for plotting selected segments of an already computed profile.

This script loads a saved profile file and allows the user to display only a selected interval along the blade, such as 20–30 mm. It can display the raw profile, the smoothed profile, or both, and can save the selected segment as a new figure and data table.

### `KnifeEdgeAnalyzer.m`

Utility script for analyzing microscope images of blade-edge defects.

This script was used to measure local defect geometry in microscope images. It detects the blade edge in a selected region, allows the user to define baseline regions on both sides of a defect, calculates the maximum defect depth relative to the fitted baseline, and converts the result from pixels to millimeters according to the microscope-image scale.

This tool was used as a complementary method for documenting and measuring defects observed under the microscope, and for comparison with the reflected-light profile results.

### `plotLeveledKnifeProfile_v4.m`

Plots the baseline-corrected profile and the original profile with its local baseline. Run the script in MATLAB and select one of the supplied profile MAT files when prompted by the file picker. Set the coordinates and processing options at the top of the script for the specific plot.

## Reproduce the final quantitative analysis

The MATLAB tools extract and inspect optical profiles. The Python script in `quantification` applies the final analysis in thesis Sections 4.3.6 and 5.7 to four saved profiles and the comparison observations.

| Blade | Nikon RAW file | Saved profile |
| --- | --- | --- |
| 1 | `DSC_1970.NEF` | `DSC_1970_profile_knife1_linear_gauss7` |
| 2 | `DSC_1975.NEF` | `DSC_1975_profile_knife2_linear_gauss7` |
| 3 | `DSC_1977.NEF` | `DSC_1977_profile_knife3_window_gauss7` |
| 4 | `DSC_1979.NEF` | `DSC_1979_profile_knife4_linear_gauss7` |

The MATLAB workflow was developed with MATLAB R2025b and Image Processing Toolbox. To run the final analysis with Python 3.10 or later from the repository root, use these commands.

```sh
python -m pip install -r quantification/requirements.txt
python quantification/recalculate.py --output-dir quantification/generated
```

`quantification/data` contains exported MATLAB profile arrays and numerical CSV inputs for Python. The input CSV columns are position along the blade in millimeters and smoothed reflected-light intensity. The comparison inventory in `observations.json` records 46 microscopic locations or intervals and 21 tactile observations. Interval endpoints are in millimeters.

`quantification/results` contains the reference outputs. The generated `per_knife.csv` and `totals.csv` correspond to Tables 6 and 7, and `profiles_height30.png` and `profiles_height40.png` correspond to Figures 70 and 71. The heights and units refer to the baseline-corrected intensity profiles. See `quantification/results/method.txt` for the rules for selection and matching.

| Height threshold above mean | Retained optical peaks | Matched microscopic findings | Matched tactile observations |
| --- | ---: | ---: | ---: |
| 30% | 61 | 36/46 | 17/21 |
| 40% | 55 | 33/46 | 16/21 |

## Archive folder

The `archive` folder contains earlier or experimental MATLAB code versions.

These files were used during development and testing, including attempts at more automatic edge detection or interactive point selection. They were not used as the basis for the final quantitative analysis in the thesis.

## Analysis inputs

The supplied profiles support reproduction of the final quantitative analysis. To start from a camera image, use the corresponding Nikon NEF file with `makeBladeProfile_clean.m` and provide the calibration marks and blade-edge endpoints.

## Repository purpose

This repository serves as a digital appendix to the thesis. It documents the MATLAB code used for:

* optical profile extraction along knife blade edges;
* geometric calibration and rectification;
* reflected-light intensity analysis;
* profile smoothing and segment inspection;
* microscope-image defect measurement;
* quantitative comparison of optical peaks with microscopic and tactile observations.
