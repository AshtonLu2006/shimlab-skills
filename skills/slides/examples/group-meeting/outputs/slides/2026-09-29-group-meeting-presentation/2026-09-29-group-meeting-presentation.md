---
marp: true
theme: brain
paginate: true
math: mathjax
lang: en-AU
title: "Ashton Lu Shim Group Presentation"
---

<!-- _class: cover -->
<!-- _paginate: skip -->

# Shim Group Meeting Presentation

<hr>

Ashton Lu · 30 September 2026 · Melbourne Integrative Genomics, The University of Melbourne

---

<!-- _class: two-column -->

## Recap: Introduction to FlexiDeconv

<div class="cols">
<div>

- Spatial transcriptomics (ST) maps cell type expression spatially (i.e. by location) within a tissue sample.

<figure>
<img src="assets/2026-09-29-group-meeting-presentation-fig-01.webp" alt="Tissue section overlaid with a grid of spots, one spot enlarged to show several cells">
<figcaption>

**Figure 1.** Spatial data visualisation from Miller et al. (2022)

</figcaption>
</figure>

</div>
<div>

- Cell type deconvolution estimates the proportion of cell types within each pixel.

<figure>
<img src="assets/2026-09-29-group-meeting-presentation-fig-02.webp" alt="A pixel containing cells of three types, with estimated proportions of about 2/6, 3/6 and 1/6">
<figcaption>

**Figure 2.** Cell type deconvolution visualisation

</figcaption>
</figure>

</div>
</div>

---

<!-- _class: two-column -->

## Recap: Input spatial data and output deconvolution goal

<div class="cols">
<div>

Input spatial data

<figure>

|  | Isoform 1 | Isoform 2 | … | Isoform $I$ | **Sum** |
|---|---:|---:|---:|---:|---:|
| Pixel 1 | 5 | 0 | … | 6 | **305** |
| Pixel 2 | 13 | 14 | … | 9 | **274** |
| Pixel 3 | 8 | 2 | … | 13 | **139** |
| … | … | … | … | … | **…** |
| Pixel D | 11 | 5 | … | 10 | **772** |

<figcaption>

**Figure 3.** ST dataset input matrix ($C$) of dimension $D \times I$ with each entry $C_{di}$ as the count of isoform $i$ in pixel $d$.

</figcaption>
</figure>

</div>
<div>

Output deconvolution goal:

<figure>

|  | Cell Type 1 | Cell Type 2 | … | Cell Type K |
|---|---:|---:|---|---:|
| Pixel 1 | 0.1 | 0.6 | … | 0.001 |
| Pixel 2 | 0.8 | 0.19 | … | 0.00 |
| Pixel 3 | 0.3 | 0.3 | … | 0.3 |
| … | … | … | … | … |
| Pixel D | ? | ? | … | ? |

<figcaption>

**Figure 4.** Goal output matrix showcasing cell type proportion distribution for each pixel of dimension $D \times K$ with each entry $p_{dk}$ as the proportion of cell type $k$ in pixel $d$

</figcaption>
</figure>

</div>
</div>

---

<!-- _class: figure-pair -->

## Recap: Existing Methodology

- Reference free method ignores reference to infer distinct cell types independently.
  - E.g. STDeconvolve
- Reference based method entirely relies on reference to identify distinct cell types.
  - E.g. RCTD

<figure>
<div class="subs">
<div class="sub">
<p><strong>a) Ground Truth</strong></p>
<img src="assets/2026-09-29-group-meeting-presentation-fig-03.webp" alt="Ground-truth spot map of carcinoma tissue coloured by cell type">
</div>
<div class="sub">
<p><strong>b) RCTD with healthy tissue reference</strong></p>
<img src="assets/2026-09-29-group-meeting-presentation-fig-04.webp" alt="RCTD deconvolution of the same tissue using a healthy reference, coloured by cell type">
</div>
</div>
<figcaption>

**Figure 5.** (a) Ground truth carcinoma ST data compared to (b) RCTD deconvolution results using healthy tissue reference showcasing tumour cells (red), immune cells (cyan), muscle cells (purple), endothelial (green) and fibroblast (blue).

</figcaption>
</figure>

<!--
Explain the 2 key existing methodologies:

Referencee free drawback is that it fails to distinguish between small cell type signal differences
Reference based drawback is that it cannot infer new cell types and availability of suitable reference not always available.
-->

---

<!-- _class: figure -->

## Recap: Motivation of FlexiDeconv

- During cell type deconvolution we incorporate reference flexibly without fully trusting it.
- The update formula for cell type proportion is thus a weighted combination of ST data and prior reference for more accurate deconvolution results.

<figure>
<img src="assets/2026-09-29-group-meeting-presentation-fig-05.webp" alt="Three bars: reference-free is all spatial data, reference-based is all reference, FlexiDeconv mixes both">
<figcaption>

**Figure 6.** Visual understanding of FlexiDeconv update

</figcaption>
</figure>

<!--
Suggest its role as a best of both worlds angle
-->

---

<!-- _class: table -->

## Recap: How to incorporate the reference

<figure>

|  | Gene 1 | Gene 2 | … | Gene $G$ |
|---|---:|---:|---:|---:|
| Cell type 1 | 0% | 2.5% | … | 3.5% |
| Cell type 2 | 10% | 2% | … | 0% |
| … | … | … | … | … |
| Cell type $K$ | 8% | 1% | … | 2% |

<figcaption>

**Figure 7.** Reference dataset input matrix ($R$) of dimension $K \times G$ with each entry $R_{kg}$ as the probability of observing isoform $i$ in cell type $K$.

</figcaption>
</figure>

- Prior information $p(\beta)$ is set to be:

$$
p(\beta_k) = \operatorname{Dir}(b \cdot \eta_k) \quad \text{for} \quad k = 1, 2, \ldots, K
$$

- Where $b$ is the ‘prior weight’, controlling the influence of the reference.
- $\eta_k$ is the known distribution of genes for cell type $k$ in a reference tissue sample.

---

<!-- _class: figure -->

## FlexiDeconv: Gene vs Isoform

- Illustration of existing implementations

<figure>
<img src="assets/2026-09-29-group-meeting-presentation-fig-06.webp" alt="Mapping from cell types to genes to isoforms, bracketing the gene-level implementation (Yichen) and the isoform-level implementation">
<figcaption>

**Figure 8.** Describing the cardinality

</figcaption>
</figure>

<!--
Focus on the illustration of the difference between Yichen's gene level implementation and my
-->

---

<!-- _class: figure-pair -->

## FlexiDeconv: Generative process of LDA model (Gene vs Isoform)

<figure>
<div class="subs">
<div class="sub">
<img src="assets/2026-09-29-group-meeting-presentation-fig-07.webp" alt="LDA generative process with a gene-level reference and gene-level spatial data">
</div>
<div class="sub">
<img src="assets/2026-09-29-group-meeting-presentation-fig-08.webp" alt="LDA generative process with a gene-level reference and isoform-level spatial data">
</div>
</div>
<figcaption>

**Figure 9.** (a) Generative process of gene-level reference $\eta_k$ with gene-level spatial data $w_{dm}$ (b) Generative process of gene-level reference $\eta_k$ with isoform-level spatial data $i_{dm}$

</figcaption>
</figure>

---

<!-- _class: figure -->

## FlexiDeconv: Matrix Illustration of gene/isoform reference and spatial dataset

- By extending FlexiDeconv to support isoform-level spatial data, we can leverage the 'information' through greater resolution of the spatial data because that it is not available with current methods

<figure>
<img src="assets/2026-09-29-group-meeting-presentation-fig-09.webp" alt="Table of reference level against spatial data level: which combinations existing methods and FlexiDeconv cover">
<figcaption>

**Figure 10.** Illustration of the use case for an isoform extension of FlexiDeconv

</figcaption>
</figure>

---

## FlexiDeconv: Experimental Design Goals of the Simulation Study

- 1) Are there gains in cell type deconvolution accuracy between gene and isoform level spatial data for a fixed gene-level reference?
  - i.e. Are there particular cases where gene A is non-differentially expressed but isoform A1 and A2 are?
- 2) How do different approaches to handling isoform spatial data affect cell type deconvolution outputs
  - Uniform Baseline: Deaggregate gene-level reference into 'isoform-level' reference by imposing a uniform isoform distribution for each gene
  - Informed Baseline: Deaggregate gene-level reference into 'isoform-level' reference by using the spatial data distribution as an imposed isoform distribution for each gene
  - FlexiDeconv Approach: Flexibly incorporate the gene-level reference in the generative process

---

<!-- _class: figure fill -->

## FlexiDeconv: Design Goal 2 illustrated

<figure>
<img src="assets/2026-09-29-group-meeting-presentation-fig-10.webp" alt="A gene-level T-cell reference deaggregated to isoforms by the Uniform baseline, the Informed baseline and FlexiDeconv">
<figcaption>

**Figure 11.** Figure 2 illustration of comparison between Uniform Baseline, Informed Baseline and FlexiDeconv isoform

</figcaption>
</figure>

---

## Simulation Study Results with Perfect Reference

- To begin testing, we examined the cell type deconvolution output of these approaches in the following:
  - Gene reference + isoform spatial (FlexiDeconv isoform level)
  - Gene reference + isoform spatial (Uniform Baseline)

---

<!-- _class: figure -->

## Simulation Study Deconvolution Outputs

<figure>
<img src="assets/2026-09-29-group-meeting-presentation-edit-01.webp" alt="Cell type proportion maps of the mouse brain section for the ground truth, FlexiDeconv and the Uniform Baseline, with one cell type legend">
<figcaption>

**Figure 12.** Cell Type deconvolution plots for (a) Ground truth, (b) FlexiDeconv approach and (c) Uniform Baseline approach to dealing with gene level reference but isoform level data

</figcaption>
</figure>

---

<!-- _class: figure-pair -->

## Simulation Study Correlation Outputs:

<figure>
<div class="subs three">
<div class="sub">
<img src="assets/2026-09-29-group-meeting-presentation-edit-02.webp" alt="Ground-truth transcriptional correlation matrix between cell types">
</div>
<div class="sub">
<img src="assets/2026-09-29-group-meeting-presentation-edit-03.webp" alt="FlexiDeconv transcriptional correlation matrix between cell types">
</div>
<div class="sub">
<img src="assets/2026-09-29-group-meeting-presentation-edit-04.webp" alt="Uniform Baseline transcriptional correlation matrix between cell types, with its colour scale">
</div>
</div>
<figcaption>

**Figure 13.** Correlation matrices for (a) Ground truth, (b) FlexiDeconv approach and (c) Uniform Baseline approach to dealing with gene level reference but isoform level data

</figcaption>
</figure>

---

## Takeaway:

- These comparisons so far for VisiumHD dataset are for Uniform Baseline compared to FlexiDeconv approach, still need to run so for the 'Informed Baseline approach'
  - Of 5 seed runs for Uniform baseline, only 1 converged properly suggesting that implementing this uniform baseline is quite disruptive to the 'prior' that you impart and hence much less likely to reach the 'global maximum' in variational inference
- The runtimes for isoform level convergence is much longer, due to the much larger search space that isoform data brings about

---

<!-- _class: two-column small-code -->

## FlexiDeconv: Algorithm Runtime optimisation

<figure>
<div class="cols">
<div>

```r
phi.update <- function(pixel.count, ct.count, gene.count, gamma.p, tau.p) {
  new.phi <- array(0, dim = c(pixel.count, gene.count, ct.count))

  gamma.vec <- digamma(rowSums(gamma.p))
  gamma.mat <- matrix(rep(gamma.vec, each = ct.count), ncol = ct.count,
                      byrow = TRUE)
  new.gamma <- digamma(gamma.p) - gamma.mat

  tau.vec <- digamma(rowSums(tau.p))
  tau.mat <- matrix(rep(tau.vec, each = gene.count), ncol = gene.count,
                    byrow = TRUE)
  new.tau <- digamma(tau.p) - tau.mat

  for (i in 1:pixel.count) {
    gamma.vec <- new.gamma[i,]
    gamma.matrix <- matrix(rep(gamma.vec, each = gene.count), nrow = gene.count)
    tau.matrix <- t(new.tau)
    new.phi[i,,] <- as.matrix(exp(gamma.matrix + tau.matrix))
    new.phi[i,,] <- new.phi[i,,] / rowSums(new.phi[i,,])
  }

  new.phi
}
```

</div>
<div>

```r
phi.update <- function(pixel.count, ct.count, gene.count, gamma.p, tau.p) {
  new.phi <- array(0, dim = c(pixel.count, gene.count, ct.count))

  new.gamma  <- digamma(gamma.p) - digamma(rowSums(gamma.p))  # pixel x ct
  new.tau    <- digamma(tau.p)   - digamma(rowSums(tau.p))    # ct x gene
  tau.matrix <- t(new.tau)                                    # gene x ct, computed once

  for (k in 1:ct.count) {
    new.phi[,,k] <- exp(outer(new.gamma[,k], tau.matrix[,k], "+"))
  }

  # normalize across cell types (3rd dim) for every (pixel, gene) at once
  row.sum <- new.phi[,,1]
  for (k in 2:ct.count) row.sum <- row.sum + new.phi[,,k]
  for (k in 1:ct.count) new.phi[,,k] <- new.phi[,,k] / row.sum

  new.phi
}
```

</div>
</div>
<figcaption>

**Figure 14.** (a) Original `phi.update` with iterative looping, (b) Vectorised `phi.update` with more efficient term computations

</figcaption>
</figure>

---

<!-- _class: table -->

## FlexiDeconv: Overall Runtime improvements

<figure>

| Job type | Original_VI_Algorithm | Faster_VI_Algorithm | HPC_VI_Algorithm |
|---|---:|---:|---:|
| gene reference + gene spatial | 2d 5:17:44 | 11:43:53 | 9:12:59 |
| isoform reference + isoform spatial | — (not run) | 11:48:14 | 14:16:26 |
| gene reference + isoform spatial (FlexiDeconv) | 2d 22:05:13* (cut-off) | 1d 6:40:10 | 2d 1:35:37 |
| gene reference + isoform spatial (Uniform Baseline) | — (not run) | 1d 17:36:16 | 1d 8:32:17 |

<figcaption>

**Figure 15.** Overall runtime improvements in FlexiDeconv iteration on Visium HD<sup>1</sup> dataset when run on SPARTAN

</figcaption>
</figure>

<p class="footnotes"><sup>1</sup> https://epi2me.nanoporetech.com/visium_hd_2025.06/</p>

---

<!-- _class: table -->

## FlexiDeconv: Average iteration time improvements

<figure>

| Job | Original_VI_Algorithm | Faster_VI_Algorithm | HPC_VI_Algorithm |
|---|---:|---:|---:|
| gene_wfsc_pw_1.0 | 57.083 | 12.313 | 9.601 |
| iso_deagg_LogSpace_pw_1.0 | 47.961* (cut-off) | 20.418 | 33.222 |
| iso_deagg_uniformBaseline_pw_1.0 | 29.040† (n=1) | 21.702 | 16.865 |
| iso_wfsc_LogSpace_pw_1.0 | — | 14.088 | 17.061 |

<figcaption>

**Figure 16.** Average runtime improvement per VI iteration on Visium HD <sup>1</sup> dataset when run on SPARTAN

</figcaption>
</figure>

<p class="footnotes"><sup>1</sup> https://epi2me.nanoporetech.com/visium_hd_2025.06/</p>

---

<!-- _class: figure -->

## FlexiDeconv: Pipeline from data to deconvolution



<figure>
<img src="assets/2026-09-29-group-meeting-presentation-tikz-4becfcc76b.svg" alt="The FlexiDeconv pipeline, drawn in TikZ from a sketch.">
<figcaption>

**Figure 17.** The FlexiDeconv pipeline, drawn in TikZ from a sketch.

</figcaption>
</figure>

---

<!-- _class: end -->
<!-- _paginate: skip -->

# Questions?

<hr>

<div class="end-body">
<div class="contact">
<p>Ashton Lu</p>
<p>ashtonl@student.unimelb.edu.au</p>
</div>
<img class="portrait" src="assets/2026-09-29-group-meeting-presentation-fig-11.jpg" alt="Ashton Lu">
</div>

<div class="logos">
<img src="assets/2026-09-29-group-meeting-presentation-fig-12.webp" alt="Melbourne Integrative Genomics">
<span class="rule"></span>
<img src="assets/2026-09-29-group-meeting-presentation-fig-13.svg" alt="The University of Melbourne">
</div>

<!--
build-deck data (for the /slides skill; removed before rendering)
{
  "generated-by": "build-deck 1.0.0",
  "source": "notes/research/amsi/group-meeting/2026-09-29-group-meeting-presentation.md",
  "source-sha256": "b644732b7792dd4fc2c5f366e1f8b2ae3ba9b23ed5a84e334880eb0f4685a3a9",
  "order": [
    "Cover",
    "Recap: Introduction to FlexiDeconv",
    "Recap: Input spatial data and output deconvolution goal",
    "Recap: Existing Methodology",
    "Recap: Motivation of FlexiDeconv",
    "Recap: How to incorporate the reference",
    "FlexiDeconv: Gene vs Isoform",
    "FlexiDeconv: Generative process of LDA model (Gene vs Isoform)",
    "FlexiDeconv: Matrix Illustration of gene/isoform reference and spatial dataset",
    "FlexiDeconv: Experimental Design Goals of the Simulation Study",
    "FlexiDeconv: Design Goal 2 illustrated",
    "Simulation Study Results with Perfect Reference",
    "Simulation Study Deconvolution Outputs",
    "Simulation Study Correlation Outputs:",
    "Takeaway:",
    "FlexiDeconv: Algorithm Runtime optimisation",
    "FlexiDeconv: Overall Runtime improvements",
    "FlexiDeconv: Average iteration time improvements",
    "FlexiDeconv: Pipeline from data to deconvolution",
    "Questions?"
  ],
  "slides": {
    "Cover": {
      "template": "cover",
      "modifiers": []
    },
    "Recap: Introduction to FlexiDeconv": {
      "template": "two-column",
      "modifiers": [],
      "alt": {
        "amsi-connect-fig-01.png": "Tissue section overlaid with a grid of spots, one spot enlarged to show several cells",
        "amsi-connect-fig-02.png": "A pixel containing cells of three types, with estimated proportions of about 2/6, 3/6 and 1/6"
      }
    },
    "Recap: Input spatial data and output deconvolution goal": {
      "template": "two-column",
      "modifiers": []
    },
    "Recap: Existing Methodology": {
      "template": "figure-pair",
      "modifiers": [],
      "alt": {
        "amsi-connect-fig-04.png": "Ground-truth spot map of carcinoma tissue coloured by cell type",
        "amsi-connect-fig-05.png": "RCTD deconvolution of the same tissue using a healthy reference, coloured by cell type"
      }
    },
    "Recap: Motivation of FlexiDeconv": {
      "template": "figure",
      "modifiers": [],
      "alt": {
        "amsi-connect-fig-06.png": "Three bars: reference-free is all spatial data, reference-based is all reference, FlexiDeconv mixes both"
      }
    },
    "Recap: How to incorporate the reference": {
      "template": "table",
      "modifiers": []
    },
    "FlexiDeconv: Gene vs Isoform": {
      "template": "figure",
      "modifiers": [],
      "alt": {
        "Pasted image 20260930101045.png": "Mapping from cell types to genes to isoforms, bracketing the gene-level implementation (Yichen) and the isoform-level implementation"
      }
    },
    "FlexiDeconv: Generative process of LDA model (Gene vs Isoform)": {
      "template": "figure-pair",
      "modifiers": [],
      "alt": {
        "Pasted image 20260930102219.png": "LDA generative process with a gene-level reference and gene-level spatial data",
        "Pasted image 20260930102238.png": "LDA generative process with a gene-level reference and isoform-level spatial data"
      }
    },
    "FlexiDeconv: Matrix Illustration of gene/isoform reference and spatial dataset": {
      "template": "figure",
      "modifiers": [],
      "alt": {
        "Pasted image 20260930114802.png": "Table of reference level against spatial data level: which combinations existing methods and FlexiDeconv cover"
      }
    },
    "FlexiDeconv: Experimental Design Goals of the Simulation Study": {
      "template": "bullets",
      "modifiers": []
    },
    "FlexiDeconv: Design Goal 2 illustrated": {
      "template": "figure",
      "modifiers": [
        "fill"
      ],
      "alt": {
        "Pasted image 20260930114037.png": "A gene-level T-cell reference deaggregated to isoforms by the Uniform baseline, the Informed baseline and FlexiDeconv"
      }
    },
    "Simulation Study Results with Perfect Reference": {
      "template": "bullets",
      "modifiers": []
    },
    "Simulation Study Deconvolution Outputs": {
      "template": "figure",
      "modifiers": [],
      "images": [
        {
          "file": "assets/2026-09-29-group-meeting-presentation-edit-01.webp",
          "label": "",
          "alt": "Cell type proportion maps of the mouse brain section for the ground truth, FlexiDeconv and the Uniform Baseline, with one cell type legend"
        }
      ]
    },
    "Simulation Study Correlation Outputs:": {
      "template": "figure-pair",
      "modifiers": [],
      "images": [
        {
          "file": "assets/2026-09-29-group-meeting-presentation-edit-02.webp",
          "label": "",
          "alt": "Ground-truth transcriptional correlation matrix between cell types"
        },
        {
          "file": "assets/2026-09-29-group-meeting-presentation-edit-03.webp",
          "label": "",
          "alt": "FlexiDeconv transcriptional correlation matrix between cell types"
        },
        {
          "file": "assets/2026-09-29-group-meeting-presentation-edit-04.webp",
          "label": "",
          "alt": "Uniform Baseline transcriptional correlation matrix between cell types, with its colour scale"
        }
      ]
    },
    "Takeaway:": {
      "template": "bullets",
      "modifiers": []
    },
    "FlexiDeconv: Algorithm Runtime optimisation": {
      "template": "two-column",
      "modifiers": [
        "small-code"
      ]
    },
    "FlexiDeconv: Overall Runtime improvements": {
      "template": "table",
      "modifiers": []
    },
    "FlexiDeconv: Average iteration time improvements": {
      "template": "table",
      "modifiers": []
    },
    "FlexiDeconv: Pipeline from data to deconvolution": {
      "template": "figure",
      "modifiers": []
    },
    "Questions?": {
      "template": "end",
      "modifiers": []
    }
  }
}
-->
