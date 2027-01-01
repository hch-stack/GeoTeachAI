<img src="logo.svg" width="68" alt="GeoTeachAI">

# GeoTeachAI · Geography for teachers and AI

**Find the source, check the numbers and make a map you can explain.** Created by **HgeoH** for geography classrooms. The site is free and primarily in Traditional Chinese. Python runs in the browser without a paid AI account. The site and both data collections share a single repository with a 900 MB budget for tracked files.

[Open the site](https://hch-stack.github.io/GeoTeachAI/) · [Browse data](https://hch-stack.github.io/GeoTeachAI/directory.html) · [Taiwan curriculum](https://hch-stack.github.io/GeoTeachAI/curriculum.html) · [Map studio](https://hch-stack.github.io/GeoTeachAI/stats.html) · [繁體中文](README.md)

## Try a classroom question

Which district of Taichung had the most registered residents aged 65 or older at the end of 2025? Which had the highest **share**?

[Compare counts](https://hch-stack.github.io/GeoTeachAI/stats.html?map=C08-2025-age65-symbol-%E8%87%BA%E4%B8%AD%E5%B8%82) · [Compare percentages](https://hch-stack.github.io/GeoTeachAI/stats.html?map=C49-2025-rate-shade-%E8%87%BA%E4%B8%AD%E5%B8%82) · [Download the CSV](https://hch-stack.github.io/GeoTeachAI/samples/C49.csv) · [30-second walkthrough in Chinese](https://hch-stack.github.io/GeoTeachAI/docs/media/taichung.mp4)

Beitun led by count with 50,133 people. Dongshi led by share with 11,821 out of 46,488, or 25.43%. The [household registration data](https://data.gov.tw/dataset/77132) alone cannot tell us how many people live there year-round or need care. See the [source card](https://hch-stack.github.io/GeoTeachAI/data/C49.html) for field definitions and a local copy.

For handouts, use **下載黑白版 SVG** to download the monochrome vector chart, or **列印預覽** to print or save an A4 PDF. Both versions use the same data and class breaks. [Sample monochrome map](https://hch-stack.github.io/GeoTeachAI/C49-bw.svg)

To try this with a web-enabled AI, paste the following prompt.

```text
Use https://hch-stack.github.io/GeoTeachAI/read.html
Compare the counts and shares of registered residents aged 65+ across
Taichung districts at the end of 2025. Cite the source and denominator.
Use Python to map both. If you cannot run Python, return the matching
browser map URLs from the statistical map catalog. Flag missing evidence.
```

If your AI cannot fetch the site, use the [handoff page](https://hch-stack.github.io/GeoTeachAI/handoff.html) or supply the CSV directly.

## Choose a map

| [Choropleth · age shares](https://hch-stack.github.io/GeoTeachAI/stats.html?map=C08-2025-rate-shade-county) | [Graduated symbols · population](https://hch-stack.github.io/GeoTeachAI/stats.html?map=C08-2025-total-symbol-town) |
|---|---|
| ![Age shares across Taiwan](docs/media/age.png) | ![Population by township](docs/media/population.png) |
| [Dot density · rice cultivation](https://hch-stack.github.io/GeoTeachAI/stats.html?map=FARMRICEC-2025-area-dot-county) | [Contours · Himalayan elevation](https://hch-stack.github.io/GeoTeachAI/stats.html?map=ETOPO-2022-height-contour-himalaya) |
| ![Rice area by county](docs/media/rice.png) | ![Elevation contours](docs/media/elevation.png) |

Check class breaks when comparing maps. Symbols represent size classes. Dots are randomly placed within reporting units and do not locate fields. Elevation contours use a 0.25° sample of NOAA ETOPO 2022.

[Bring your own Excel or CSV file](https://hch-stack.github.io/GeoTeachAI/?custom=1#map) for a percentage choropleth. Use three-letter country codes or full Taiwanese administrative names. Enter 20 for 20%. The browser selects the geographic extent and processes the file locally. An internet connection is required to load Python.

## Coverage and evidence

<!-- counts -->
| Original topics | All cards | CSV tables | Curriculum items | With tables | Map settings |
|---:|---:|---:|---:|---:|---:|
| 11 | 7,717 | 6,571 | 280 | 220 | 8,312 |
<!-- /counts -->

Totals include the [new core library](https://hch-stack.github.io/GeoTeachAI/core.html) and the original catalog. The [AI guide](https://hch-stack.github.io/GeoTeachAI/core/guide.json) links to terrain transects, paired historical station averages, monthly and annual township records, World Bank regional aggregates, economy profiles and world indicators.

The source directory identifies publishers. The [spatial catalog](https://hch-stack.github.io/GeoTeachAI/atlas.html) points to boundaries, imagery and services. Selected tables are distributed as snapshots with provenance and reuse conditions. Several cards can share a source, and one table can support multiple maps.

Check dates, units, denominators, boundary versions and licenses. Missing values must stay distinct from zero. Spatial association alone cannot establish causation. Cite the original provider and disclose transformations.

## AI access and contributions

Start with the [reader index](https://hch-stack.github.io/GeoTeachAI/read/index.json). For browser maps, open the card's `links` in the [map catalog](https://hch-stack.github.io/GeoTeachAI/api/stat-maps.json), check the year, area, unit and map type, and return the matching `url` unchanged.

[Report a correction](https://forms.gle/mjpzQpvxg2ZSvfqYA) or [open an issue](https://github.com/hch-stack/GeoTeachAI/issues) with a card ID and source URL. Exclude personal information. See the [contribution guide](CONTRIBUTING.md), [data rules](AI-READY.md) and [technical guide](docs/access.md) in Chinese.

[Licensing and attribution](NOTICE.md) · Original code under [MIT](LICENSE). Original teaching text and vocabulary compilation by HgeoH under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Third-party licenses remain in force. Logo rights reserved.
