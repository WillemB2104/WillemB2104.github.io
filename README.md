# willemb2104.github.io

Source for my personal academic website: **<https://willembruin.nl>**

Built with [Jekyll](https://jekyllrb.com/) and the
[Minimal Mistakes](https://github.com/mmistakes/minimal-mistakes) theme (used as
a remote theme), hosted on GitHub Pages.

---

## Publications update themselves

The publication list is **not** maintained by hand. A scheduled GitHub Action
reads my [ORCID record](https://orcid.org/0000-0002-0672-8903), enriches each
entry with author lists and citation counts from
[Crossref](https://www.crossref.org/), and writes `_data/publications.yml`,
which the site renders. A second step asks [OpenAlex](https://openalex.org/)
which institutions co-authored each paper and writes
`_data/collaborations.yml`, which draws the collaboration map.

| | |
|---|---|
| Scripts | [`scripts/fetch_orcid.py`](scripts/fetch_orcid.py), [`scripts/fetch_collaborations.py`](scripts/fetch_collaborations.py) |
| Workflow | [`.github/workflows/update-publications.yml`](.github/workflows/update-publications.yml) |
| Generated data | `_data/publications.yml`, `_data/collaborations.yml` (do not edit by hand) |
| Page | [`_pages/publications.md`](_pages/publications.md) |
| Schedule | Weekly, Mondays 05:00 UTC |

The script also collapses duplicate records (a preprint and its published
version often both sit on an ORCID record), drops correction and erratum
notices, and shortens long consortium author lists.

**To refresh manually:** Actions → *Update publications from ORCID* → *Run
workflow*.

**If nothing appears:** check that works are set to *Everyone* visibility in
ORCID privacy settings, and that Settings → Actions → General → Workflow
permissions is set to *Read and write*.

To add a publication, add it to ORCID, not to this repo. The two newest papers
also appear under *Latest papers* on the homepage, automatically.

---

## The homepage

| Part | Where to edit it |
|---|---|
| Question, intro and caption in the hero | `index.html` front matter, under `hero_scan` |
| The scan animation | `assets/js/home-scan.js`; slices in `assets/data/brain-axial.json` |
| About section and portrait | `index.html`, below the front matter |
| The four research strands: text, figures, captions, colour keys | [`_data/strands.yml`](_data/strands.yml) |
| How the strands are laid out | `_includes/home-strands.html`; styles under *LANDING PAGE* in `assets/css/main.scss` |
| Latest papers | `_includes/home-latest.html` (reads `_data/publications.yml`) |

The animations stop for visitors who have *reduce motion* switched on, and the
*Pause animations* link stops them for everyone else.

---

## Figures made by code

Some figures are drawn by scripts in `scripts/`, so they can be redrawn when
the data or the design changes. Each script explains itself at the top.

| Figure | Script | Input |
|---|---|---|
| Brain slices in the hero (`assets/data/brain-axial.json`) | `make_brain_slices.py` | `assets/data/brain.nii.gz` |
| OCD connectome (`fig-ocd-network-chord.png`) | `ocd_edges_from_lme.py`, then `plot_ocd_chord.py --edges` | `LME_results.csv` from the ENIGMA-OCD study |
| Generalisation result, interactive (`assets/data/generalisation-folds.json`, drawn by `assets/js/generalisation-plot.js`) | `make_generalisation_data.py` | Cross-validation results of Bruin et al. (2020): `.npz` files for nine classifiers, fold AUCs of the neural network |
| Generalisation result, static fallback (`fig-generalisation-ranges.png`) | `plot_generalisation.py` | `assets/data/generalisation-folds.json` |

They need Python with `numpy pandas matplotlib nibabel nilearn pycirclize`:

```bash
pip install numpy pandas matplotlib nibabel nilearn pycirclize
```

### Redrawing the OCD connectome

The figure shows every pair of brain regions whose connectivity differed
between people with OCD and controls in
[Bruin et al. (2023), *Molecular Psychiatry*](https://doi.org/10.1038/s41380-023-02077-0),
at the threshold of the paper's circle plots (FDR q < 0.05/24). The analysis
code is in [Bruin-2023-MP](https://github.com/WillemB2104/Bruin-2023-MP); its
`LME_results.csv` numbers the region pairs (`i_feature`) but does not name them.
`scripts/data/bruin2023_roi_order.tsv` holds the 318 regions in the order of
the connectivity matrix, recovered from that repository's notebooks, so:

```bash
python scripts/ocd_edges_from_lme.py path/to/LME_results.csv
python scripts/plot_ocd_chord.py --edges scripts/data/ocd_fc_significant_pairs.csv
```

The first command writes the significant pairs with region and network names
to `scripts/data/ocd_fc_significant_pairs.csv`; the second draws them, one line
per pair, around a ring of Yeo's 17 networks, with the atlas on the brain's
surface below. Run without `--edges`, `plot_ocd_chord.py` draws the network
pairs named in the paper's text instead.

---

## Layout

```
_config.yml                 site settings, author profile, social links
_data/navigation.yml        top navigation bar
_data/publications.yml      generated, see above
_data/collaborations.yml    generated, see above
_data/strands.yml           the four research strands on the homepage
_pages/                     about, research, publications, talks & media, my brain, cv, contact
_includes/                  theme overrides and custom markup, including the homepage parts
assets/css/main.scss        all styling, with the adjustable values at the top
assets/js/home-scan.js      the homepage animations
assets/data/                my scan (brain.nii.gz) and the slices drawn from it
assets/images/              portrait, profile photo, thesis cover, figures
scripts/                    data fetchers and figure scripts (excluded from the built site)
index.html                  landing page, including its hero content
```

### Look and feel

The adjustable values sit at the top of `assets/css/main.scss`: colours
(slate background; teal for what is expected and amber for deviation, as on my
thesis cover) and fonts. The text is set in
[Literata](https://fonts.google.com/specimen/Literata) and labels in
[Atkinson Hyperlegible](https://fonts.google.com/specimen/Atkinson+Hyperlegible),
both loaded in `_includes/head/custom.html`. Bold text is amber, so it is used
for at most one key phrase per paragraph.

---

## Licence

Several different things live in this repo, under different licences.

| | |
|---|---|
| Prose on the site (`_pages/`, `index.html`, `_data/strands.yml`) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) feel free to reuse it, credit me |
| Code (Liquid includes, `main.scss`, `assets/js/`, the `/brain/` viewer script, `scripts/`) | MIT |
| `assets/data/brain.nii.gz` and `brain-axial.json` | My own defaced T1 and slices drawn from it, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Mine to give, and deliberately given. |
| `scripts/data/` | Region labels and summary statistics from Bruin et al. (2023), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), like the paper. |
| Figures drawn by `scripts/` (`fig-ocd-network-chord.png`, `fig-generalisation-ranges.png`, the interactive generalisation figure and its data) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), credit me and the paper each one draws on. |
| Other figures in `assets/images/figures/` | Rights sit with the publisher. Licence via `_includes/figure-credit.html`. |
| Photographs (`hero-portrait.*`, `profile*.jpg`, `bio-photo.jpg`, `thesis-cover.jpg`) | All rights reserved. |

Creative Commons licences are not designed for software, which is why the code
is MIT rather than folded into the CC BY line.

The Minimal Mistakes theme is
[MIT licensed](https://github.com/mmistakes/minimal-mistakes/blob/master/LICENSE),
copyright (c) 2013-2024 Michael Rose and contributors.

[NiiVue](https://github.com/niivue/niivue) (BSD-2-Clause) powers the `/brain/`
viewer, and [D3](https://d3js.org/) (ISC) draws the interactive generalisation figure. [pyCirclize](https://github.com/moshi4/pyCirclize) (MIT) and
[nilearn](https://nilearn.github.io/) (BSD-3-Clause) draw the connectome figure,
with the [Schaefer 2018](https://github.com/ThomasYeoLab/CBIG/tree/master/stable_projects/brain_parcellation/Schaefer2018_LocalGlobal)
atlas (MIT) on nilearn's fsaverage5 surface.
