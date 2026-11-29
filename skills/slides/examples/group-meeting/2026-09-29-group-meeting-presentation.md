---
type: presentation
title: Group meeting presentation
date: 2026-09-29
woven: false
tags: []
deck-title: Ashton Lu Shim Group Presentation
deck-date: 2026-09-30
deck-affiliation: mig
assisted:
  - 2026-10-03: added the TikZ pipeline slide (test sketch and its TikZ redraw) at Ashton's request
---
## Cover
%% template: cover %%

title: Shim Group Meeting Presentation


## Recap: Introduction to FlexiDeconv
%% template: two-column %%

- Spatial transcriptomics (ST) maps cell type expression spatially (i.e. by location) within a tissue sample.

![[amsi-connect-fig-01.png]]
Figure: Spatial data visualisation from Miller et al. (2022)

- Cell type deconvolution estimates the proportion of cell types within each pixel.

![[amsi-connect-fig-02.png]]
Figure: Cell type deconvolution visualisation



## Recap: Input spatial data and output deconvolution goal
%% template: two-column %%

Input spatial data

|  | Isoform 1 | Isoform 2 | … | Isoform $I$ | **Sum** |
|---|---:|---:|---:|---:|---:|
| Pixel 1 | 5 | 0 | … | 6 | **305** |
| Pixel 2 | 13 | 14 | … | 9 | **274** |
| Pixel 3 | 8 | 2 | … | 13 | **139** |
| … | … | … | … | … | **…** |
| Pixel D | 11 | 5 | … | 10 | **772** |

Figure: ST dataset input matrix ($C$) of dimension $D \times I$ with each entry $C_{di}$ as the count of isoform $i$ in pixel $d$.

Output deconvolution goal:


|         | Cell Type 1 | Cell Type 2 | …   | Cell Type K |
| ------- | ----------- | ----------- | --- | ----------- |
| Pixel 1 | 0.1         | 0.6         | …   | 0.001       |
| Pixel 2 | 0.8         | 0.19        | …   | 0.00        |
| Pixel 3 | 0.3         | 0.3         | …   | 0.3         |
| …       | …           | …           | …   | …           |
| Pixel D | ?           | ?           | …   | ?           |

Figure: Goal output matrix showcasing cell type proportion distribution for each pixel of dimension $D \times K$ with each entry $p_{dk}$ as the proportion of cell type $k$ in pixel $d$

## Recap: Existing Methodology
%% template: [suggested] %%
- Reference free method ignores reference to infer distinct cell types independently.
  - E.g. STDeconvolve
- Reference based method entirely relies on reference to identify distinct cell types.
  - E.g. RCTD

![[amsi-connect-fig-04.png|a) Ground Truth]]
![[amsi-connect-fig-05.png|b) RCTD with healthy tissue reference]]
Figure: (a) Ground truth carcinoma ST data compared to (b) RCTD deconvolution results using healthy tissue reference showcasing tumour cells (red), immune cells (cyan), muscle cells (purple), endothelial (green) and fibroblast (blue).


> [!note]
> Explain the 2 key existing methodologies:
>
> Referencee free drawback is that it fails to distinguish between small cell type signal differences
> Reference based drawback is that it cannot infer new cell types and availability of suitable reference not always available.

## Recap: Motivation of FlexiDeconv
%% template: [suggested] %%
- During cell type deconvolution we incorporate reference flexibly without fully trusting it.
- The update formula for cell type proportion is thus a weighted combination of ST data and prior reference for more accurate deconvolution results.

![[amsi-connect-fig-06.png]]
Figure: Visual understanding of FlexiDeconv update

> [!note]
> Suggest its role as a best of both worlds angle

## Recap: How to incorporate the reference
%% template: [suggested] %%

|  | Gene 1 | Gene 2 | … | Gene $G$ |
|---|---:|---:|---:|---:|
| Cell type 1 | 0% | 2.5% | … | 3.5% |
| Cell type 2 | 10% | 2% | … | 0% |
| … | … | … | … | … |
| Cell type $K$ | 8% | 1% | … | 2% |

Figure: Reference dataset input matrix ($R$) of dimension $K \times G$ with each entry $R_{kg}$ as the probability of observing isoform $i$ in cell type $K$.

- Prior information $p(\beta)$ is set to be:

$$
p(\beta_k) = \operatorname{Dir}(b \cdot \eta_k) \quad \text{for} \quad k = 1, 2, \ldots, K
$$

- Where $b$ is the ‘prior weight’, controlling the influence of the reference.
- $\eta_k$ is the known distribution of genes for cell type $k$ in a reference tissue sample.

## FlexiDeconv: Gene vs Isoform
%% template: [suggested] %%
- Illustration of existing implementations
![[Pasted image 20260930101045.png]]
Figure: Describing the cardinality

> [!note]
> Focus on the illustration of the difference between Yichen's gene level implementation and my 

## FlexiDeconv: Generative process of LDA model (Gene vs Isoform)
%% template: [suggested] %%
![[Pasted image 20260930102219.png]]
![[Pasted image 20260930102238.png]]
Figure: (a) Generative process of gene-level reference $\eta_k$ with gene-level spatial data $w_{dm}$ (b) Generative process of gene-level reference $\eta_k$ with isoform-level spatial data $i_{dm}$

## FlexiDeconv: Matrix Illustration of gene/isoform reference and spatial dataset
%% template: [suggested] %%

- By extending FlexiDeconv to support isoform-level spatial data, we can leverage the 'information' through greater resolution of the spatial data because that it is not available with current methods

![[Pasted image 20260930114802.png]]
Figure: Illustration of the use case for an isoform extension of FlexiDeconv

## FlexiDeconv: Experimental Design Goals of the Simulation Study
%% template: [suggested] %%
- 1) Are there gains in cell type deconvolution accuracy between gene and isoform level spatial data for a fixed gene-level reference?
	- i.e. Are there particular cases where gene A is non-differentially expressed but isoform A1 and A2 are?
- 2) How do different approaches to handling isoform spatial data affect cell type deconvolution outputs
	- Uniform Baseline: Deaggregate gene-level reference into 'isoform-level' reference by imposing a uniform isoform distribution for each gene
	- Informed Baseline: Deaggregate gene-level reference into 'isoform-level' reference by using the spatial data distribution as an imposed isoform distribution for each gene
	- FlexiDeconv Approach: Flexibly incorporate the gene-level reference in the generative process

## FlexiDeconv: Design Goal 2 illustrated

![[Pasted image 20260930114037.png]]
Figure: Figure 2 illustration of comparison between Uniform Baseline, Informed Baseline and FlexiDeconv isoform


## Simulation Study Results with Perfect Reference
%% template: [suggested] %%
- To begin testing, we examined the cell type deconvolution output of these approaches in the following:
	- Gene reference + isoform spatial (FlexiDeconv isoform level)
	- Gene reference + isoform spatial (Uniform Baseline)


## Simulation Study Deconvolution Outputs
%% template: [suggested] %%
![[Pasted image 20260930115508.png]]
![[Pasted image 20260930115357.png]]
![[Pasted image 20260930115428.png]]
Figure: Cell Type deconvolution plots for (a) Ground truth, (b) FlexiDeconv approach and (c) Uniform Baseline approach to dealing with gene level reference but isoform level data

## Simulation Study Correlation Outputs:
%% template: [suggested] %%
![[Pasted image 20260930115633.png]]
![[Pasted image 20260930115653.png]]

![[Pasted image 20260930120819.png]]
Figure: Correlation matrices for (a) Ground truth, (b) FlexiDeconv approach and (c) Uniform Baseline approach to dealing with gene level reference but isoform level data

## Takeaway:
%% template: [suggested] %%
- These comparisons so far for VisiumHD dataset are for Uniform Baseline compared to FlexiDeconv approach, still need to run so for the 'Informed Baseline approach'
	- Of 5 seed runs for Uniform baseline, only 1 converged properly suggesting that implementing this uniform baseline is quite disruptive to the 'prior' that you impart and hence much less likely to reach the 'global maximum' in variational inference
- The runtimes for isoform level convergence is much longer, due to the much larger search space that isoform data brings about

## FlexiDeconv: Algorithm Runtime optimisation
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
  Figure: (a) Original `phi.update` with iterative looping, (b) Vectorised `phi.update` with more efficient term computations


## FlexiDeconv: Overall Runtime improvements
%% template: [suggested] %%

| Job type                                            | Original_VI_Algorithm  | Faster_VI_Algorithm | HPC_VI_Algorithm |
| --------------------------------------------------- | ---------------------- | ------------------- | ---------------- |
| gene reference + gene spatial                       | 2d 5:17:44             | 11:43:53            | 9:12:59          |
| isoform reference + isoform spatial                 | — (not run)            | 11:48:14            | 14:16:26         |
| gene reference + isoform spatial (FlexiDeconv)      | 2d 22:05:13* (cut-off) | 1d 6:40:10          | 2d 1:35:37       |
| gene reference + isoform spatial (Uniform Baseline) | — (not run)            | 1d 17:36:16         | 1d 8:32:17       |
Figure: Overall runtime improvements in FlexiDeconv iteration on Visium HD[^1] dataset when run on SPARTAN
[^1]: https://epi2me.nanoporetech.com/visium_hd_2025.06/

## FlexiDeconv: Average iteration time improvements
%% template: [suggested] %%

| Job                              | Original_VI_Algorithm | Faster_VI_Algorithm | HPC_VI_Algorithm |
| -------------------------------- | --------------------- | ------------------- | ---------------- |
| gene_wfsc_pw_1.0                 | 57.083                | 12.313              | 9.601            |
| iso_deagg_LogSpace_pw_1.0        | 47.961* (cut-off)     | 20.418              | 33.222           |
| iso_deagg_uniformBaseline_pw_1.0 | 29.040† (n=1)         | 21.702              | 16.865           |
| iso_wfsc_LogSpace_pw_1.0         | —                     | 14.088              | 17.061           |
Figure: Average runtime improvement per VI iteration on Visium HD [^1] dataset when run on SPARTAN
[^1]: https://epi2me.nanoporetech.com/visium_hd_2025.06/

## FlexiDeconv: Pipeline from data to deconvolution

![[flexideconv-pipeline-sketch.excalidraw]]

```tikz
\begin{tikzpicture}[node distance=14mm, every node/.style={font=\small}, box/.style={draw, rounded corners=2pt, minimum width=24mm, minimum height=9mm, align=center}]
\node[box, fill=accent1!15, draw=accent1] (st) {Spatial data\\$C \in \mathbb{N}^{D\times I}$};
\node[box, right=of st] (ref) {Reference\\$R \in [0,1]^{K\times G}$};
\node[box, fill=accent2!12, draw=accent2, below=12mm of $(st)!0.5!(ref)$] (fd) {FlexiDeconv\\$p(\beta_k)=\mathrm{Dir}(b\,\eta_k)$};
\node[box, fill=accent3!20, draw=accent3!80!black, below=of fd] (out) {Proportions $p_{dk}$};
\draw[-{Stealth}, thick, accent1] (st) -- (fd);
\draw[-{Stealth}, thick, dashed] (ref) -- node[right, font=\footnotesize] {weight $b$} (fd);
\draw[-{Stealth}, thick] (fd) -- (out);
\end{tikzpicture}
```
Figure: The FlexiDeconv pipeline, drawn in TikZ from a sketch.

## Questions?
%% template: end %%