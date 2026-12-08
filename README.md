[![CC BY-NC-ND 4.0][cc-by-nc-nd-shield]][cc-by-nc-nd]

# [LOMS Judd–Ofelt Parameters Database][LOMSDB]

This repository hosts the interactive online database of experimentally reported Judd–Ofelt (JO) intensity parameters. The platform aggregates literature-derived Ω₂, Ω₄, and Ω₆ values together with compositional, spectroscopic, and publication metadata. It is designed to support validation, benchmarking, and meta-analysis of rare-earth optical materials.

<p align="center">
  <a href="https://www.loms.cz/jo-db/">
    <img src="demo/search_ui.png" width="30%" />
  </a>
  <a href="https://www.loms.cz/jo-db/?row-highlight=2">
    <img src="demo/record_details.png" width="30%" />
  </a>
  <a href="https://www.loms.cz/jo-db/?row-highlight=2&pub-details=true">
    <img src="demo/publication_details.png" width="30%" />
  </a>
</p>

The database integrates tightly with the LOMS [Judd–Ofelt analysis suite][jo], enabling cross-validation of calculated results against published datasets. The LOMS Judd–Ofelt database is described and documented in our publication: [J. Hrabovsky, R. Krystufek, P. Varak, *Sci. Data* (2026)](https://doi.org/10.1038/s41597-026-08025-1 "LOMS.cz: An open dynamic database of Judd-Ofelt spectroscopic parameters for rare-earth-doped materials").

## Features

- Structured storage of JO parameters (Ω₂, Ω₄, Ω₆) with units and uncertainty notes
- Detailed composition handling (component and element-wise mol%, wt%, at%)
- Rare-earth ion concentration range support
- DOI-based publication metadata lookup and integration
- Advanced search and filtering:
  - Component-based filtering
  - Concentration range queries
  - Data quality and availability indicators (e.g., σFS, MD correction, RME inclusion)
- Multiple export formats:
  - CSV data export
  - Citation export (APA / BibTeX / RIS)
- LOMS JO & recalculation file import support and record re-analysis using the [Judd–Ofelt analysis suite][jo]
- Firebase-based contributor authentication and review workflow
- Public [REST API](https://www.loms.cz/jo-db/api/) with OpenAPI specification for programmatic access to JO records, publications, and export endpoints

The system is built using a PHP + MySQL backend with a modular JavaScript front-end interface optimized for interactive filtering and structured data export. Examples of data scrubbing and re-analysis implemented in Python are [included][demo]. For the live demo, visit the LOMS [database website][LOMSDB].

## Credits

LOMS Judd–Ofelt Parameters Database was created by J. Hrabovsky, P. Varak, and R. Krystufek, and improved by a growing list of contributors. Following libraries and their dependencies were used:

- CookieConsent v3 — https://github.com/orestbida/cookieconsent/blob/master/LICENSE
- Firebase JavaScript SDK — https://github.com/firebase/firebase-js-sdk
- Boxicons — https://github.com/atisawd/boxicons
- Font Awesome — https://github.com/FortAwesome/Font-Awesome
- Scalar API Reference — https://github.com/scalar/scalar

[![publication timeline][publication-timeline]][publication-timeline-link]

This project builds upon literature datasets contributed by the rare-earth spectroscopy community. These contributions are gratefully acknowledged, with full citation information provided for each entry. Component entries are cross-checked against the [refractiveindex.info][refractive-index-info] database, maintained by Mikhail Polyanskiy, and provide direct links to the corresponding records. Chemical interpretation of the record components is performed with the help of [PubChem PUG REST API][pubchem].

## License

This work is licensed under a [Creative Commons Attribution-NonCommercial-NoDerivatives 4.0 International License][cc-by-nc-nd]. See the [LICENSE][licence] file for more information.

[![CC BY-NC-ND 4.0][cc-by-nc-nd-image]][cc-by-nc-nd]

[LOMSDB]: https://www.loms.cz/jo-db/
[licence]: https://github.com/robinkrystufek/LOMS-JO/blob/main/LICENSE
[cc-by-nc-nd]: https://creativecommons.org/licenses/by-nc-nd/4.0/
[cc-by-nc-nd-image]: https://licensebuttons.net/l/by-nc-nd/4.0/88x31.png
[cc-by-nc-nd-shield]: https://img.shields.io/badge/License-CC%20BY--NC--ND%204.0-lightgrey.svg
[publication-timeline]: demo/publication_credits.png
[demo]: demo/
[publication-timeline-link]: https://www.loms.cz/jo-db/demo/jo_pub_timeline.html
[refractive-index-info]: https://github.com/polyanskiy/refractiveindex.info-database
[pubchem]: https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest
[jo]: https://www.loms.cz/jo/
