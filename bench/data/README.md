# Monthly Mauna Loa CO₂ means

This benchmark uses a fixed extract of the [NOAA Global Monitoring Laboratory monthly series](https://gml.noaa.gov/ccgg/trends/data.html) from December 2009 through December 2021. The file contains 145 consecutive monthly means in parts per million. The source authors are Xin Lan (NOAA/GML) and Ralph Keeling (Scripps Institution of Oceanography).

The [upstream CSV](https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_mm_mlo.csv) identified its creation date as 19 November 2026. Its SHA-256 at extraction was `163cadae3baa6dec7d3ae066108b50d1018a78447b1b6fc2b6e3936465549d16`. Upstream data can be revised. The project distributes this extract separately from the software license and credits the original providers.

To reconstruct this extract from that snapshot, skip comment lines, filter the inclusive period above and combine year and month as YYYY-MM. Copy the average column at its original precision, without seasonal adjustment. All included months have positive observation counts and nonnegative uncertainty. Write ASCII CSV with LF endings and a final newline.

The [extract](mauna_loa_monthly.csv) has SHA-256 `adb809de72ab4bd53a86bf0178ea2e5cbddc2ba43fb4e15477b195f15358ed70` with LF line endings. The [evaluation](../../docs/comparisons.md) uses the first 25 months for history and the remaining 120 for scoring. This is a retrospective exercise with one data vintage. It cannot reconstruct exactly what forecasters knew at the time.
