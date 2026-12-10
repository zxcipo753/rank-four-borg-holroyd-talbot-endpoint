# The rank-four endpoint of the Borg and Holroyd–Talbot conjectures

**Qian Peng and Peiwei Wu** · December 11, 2026

**Version DOI** · [10.5281/zenodo.25064788](https://doi.org/10.5281/zenodo.25064788)

[Manuscript (PDF)](rank_four_borg_holroyd_talbot_endpoint.pdf) · [LaTeX source](rank_four_borg_holroyd_talbot_endpoint.tex)

For every finite hereditary family whose smallest facet has at least eight vertices, an intersecting family of four-element faces has size at most that of the largest fourth-level star. This settles rank four of Borg's conjecture and, by taking graph independence complexes, of the Holroyd–Talbot conjecture. On seven vertices all 35 four-sets intersect and a star has size 20.

From nine vertices per facet, every uniform maximizer is a full maximum star. At eight the simplex has exactly $2^{35}$ labelled uniform maximizers, one choice from each complementary pair. For positive rank weights, every maximizer is already a full maximum-weight star at eight whenever the admitted ranks include four and at least one of the ranks one, two and three.

## Proof and finite calculations

Theorem 2 bounds $|\mathcal A|-d_{\mathcal A}(C)$ by 59 at a three-cover $C$ when every other triple has at most four extensions. A family with no heavy triple consequently has at most 63 members. Theorem 3 gives the previously reported bound $m(4)\le64$ from these counts. The attribution and a proof independent of the forthcoming estimate are both in the manuscript. [Prior report, equation (1.4)](https://arxiv.org/abs/2606.01817)

For larger selections, maximality identifies heavy triples with cofacial three-covers. The proof treats the unspanned pair-cover systems and gives all fourteen surviving spanned systems, together with the argument for each. The seven-label bound applies to the support of the heavy triples. The host and the selected four-sets may use additional vertices.

The complete-ground hosting input is Frankl and Wang's theorem at covering number at least three. The companion preprint contains the earlier strict rank-four theorem, the $449r/160$ all-rank bound, and the original small-support dual certificates. [Frankl and Wang](https://arxiv.org/abs/2605.08603) · [Companion paper](https://doi.org/10.5281/zenodo.25061465) · [Uniform trace inequalities](https://doi.org/10.5281/zenodo.25019793)

## Reproduce the certificates

From this directory, run either command with Python 3.8 or later. The suite uses the standard library and the included compressed certificate data.

~~~sh
python3 -I -B verify_all.py
python3 -O verify_all.py
~~~

| Verifier in `verifiers/` | What it checks |
| --- | --- |
| `verify_cover_four.py` | Transversal patterns and the degree-one, two and three bounds 37, 62 and 63. In the proof, degree four adds the unique avoiding member to the three-cover bound of 63. |
| `verify_rows.py` | Two-cover counts, the three row envelopes, and the simplex examples. |
| `verify_heavy_links.py` | Subcubic graph transversals and inequalities for the links of heavy triples. |
| `verify_spanned_kernels.py` | An unrestricted template enumeration, a comparison with 4,165 labelled graph pairs, and the elimination bounds for fourteen isomorphism classes. |
| `verify_pair_absorption.py` | Missing pairs in a six-point block, the seven-defect calculation, subcubic graphs, and the 17-label example. |
| `verify_inherited_endpoint.py` | Both unspanned orbits, all 840 labelled systems, the Pasch conflicts, and the two-host and three-block counts. |
| `verify_inherited_traces.py` | Coefficientwise integer verification of 26 six-label duals, 1,208 seven-label duals and 33 conflict duals. The 604 ordinary seven-label orbits account for 1,278,686 intersecting systems. |

The optional command below compares the bundled data byte for byte with the canonical JSON reconstructed from the three original certificate collections. Set the directory to the companion repository's `verifiers` folder, which contains `verify_six_core.py`, `verify_seven_core.py` and `verify_triple_kernels.py`. [Original collections](https://github.com/zxcipo753/hereditary-ekr-below-three-r/tree/main/verifiers)

~~~sh
python3 -I -B verifiers/verify_inherited_traces.py --compare-archive-only --archive-dir /path/to/companion/verifiers
~~~

Build the manuscript with `tectonic rank_four_borg_holroyd_talbot_endpoint.tex`.

## Authors and licenses

Qian Peng (corresponding author), qianpeng@student.unimelb.edu.au. [ORCID](https://orcid.org/0009-0009-2486-2485)  
Peiwei Wu. [ORCID](https://orcid.org/0009-0008-3096-1669)

The manuscript is available under CC BY 4.0. The verification suite and certificate data use the MIT license. [License terms](LICENSE)
