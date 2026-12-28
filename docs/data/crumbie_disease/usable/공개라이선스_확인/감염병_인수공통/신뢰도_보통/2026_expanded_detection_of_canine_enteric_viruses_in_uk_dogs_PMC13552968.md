---
title: Expanded detection of canine enteric viruses in UK dogs with diarrhoea
category: disease
species: dog
source_org: Microbial Genomics
source_url: https://doi.org/10.1099/mgen.0.001799
license_note: CC BY 4.0
source_updated_on: 2026
review_status: source_screened
---

# Expanded detection of canine enteric viruses in UK dogs with diarrhoea

> 원문: [Microbial Genomics](https://doi.org/10.1099/mgen.0.001799) (PMC13552968)
> 변경: XML 원문을 md로 변환(본문·표·그림 설명·참고문헌 보존). 원문 요약·재작성 없음.

## Abstract

Canine enteric viruses are an important cause of gastrointestinal disease in pet dogs worldwide. Routine diagnosis often relies on pathogen-specific PCR assays, which may fail to detect some viruses, particularly neglected pathogens or genetically divergent variants of established threats. This limits both clinical characterization of affected patients and broader understanding of disease ecology. To address these limitations, we applied metagenomics and a viral discovery bioinformatics pipeline to faecal samples from diarrhoeic dogs in the UK that had been submitted routinely for PCR-based diagnostic testing. Across 80 dogs, we identified 12 viruses known to infect canids, 9 of which have not previously been reported in UK dogs. Among these, several taxa with prior associations to gastrointestinal disease were identified, including canine sapovirus and canine minute virus. By contrast, for other viruses newly detected in the UK, including bufavirus and rotavirus C, clinical relevance in dogs remains unclear. Notably, an identified protoparvovirus fell within the same species as human–canine-associated parvovirus 1, a recently described lineage detected in both canine and human oropharyngeal samples. We also identified a canine parvovirus 2 strain that clustered with a predominantly wildlife-associated lineage, consistent with occasional exposure at the domestic–wildlife interface rather than established circulation in dogs. These two detections illustrate how genome-level surveillance can help prioritize viruses for targeted investigation of host range and transmission context. Overall, these data broaden the catalogue of viruses associated with diarrhoeic dogs in the UK and support periodic review of diagnostic targets informed by viral metagenomic surveillance, while highlighting the need for controlled studies to assess causality and clinical relevance.

## Data Summary

All raw sequencing reads and assembled viral genomes generated in this study are archived in the European Nucleotide Archive (ENA) under BioProject accession PRJEB75387. Additional per-sample metadata, diagnostic PCR results and metagenomic virus detections are provided in Table S1. Virus sequences and raw reads are available at the ENA under project accession number PRJEB75387.

## Introduction

Canine diarrhoea is among the most frequent clinical symptoms encountered in small-animal practice and remains a common reason for diagnostic investigation and antimicrobial prescribing [1]. Aetiology of diarrhoea spans dietary and inflammatory causes, as well as infectious agents, including viruses, bacteria and parasites [2]. Although several viral enteropathogens are recognized in dogs, disease expression ranges widely and can be influenced by co-infections and host-related factors that shape the likelihood of clinical signs [3, 4]. Many ill dogs test negative for known pathogens on conventional assays, suggesting that new or variant viruses are likely [5]. A robust understanding of which enteric viruses are circulating locally is therefore relevant both to case investigation and to population-level veterinary surveillance.

Routine diagnostic work-up for diarrhoeic dogs is typically centred on targeted approaches, including culture-based assays for selected bacterial enteropathogens (e.g. Salmonella spp. and Campylobacter spp.) and commercial PCR panels restricted to predefined viral and bacterial targets [1, 6]. These approaches are valuable for rapid first-line testing, but they are intrinsically limited to expected agents and to the genomic regions targeted by PCR primers. As a result, viruses that are not represented on panels, or that are sufficiently distinct from reference lineages used during assay development, may be under-detected. In addition, for many canine enteric viruses, UK genomic data remain sparse relative to the diversity described internationally, limiting the ability to interpret introductions, lineage turnover and the potential for emergence of divergent variants.

Viral metagenomic sequencing provides a complementary framework for enteric virus surveillance by enabling unbiased and broad detection of viruses in clinical material while also generating genome-scale data for phylogenetic and variant-level analyses, as well as informing periodic refinement of PCR assay design [7]. Metagenomic investigations of canine enteric disease in other settings have expanded the recognized diversity of viruses detected in dogs [8–11], but comparable studies from UK clinical submissions remain limited.

Here, we applied viral metagenomics to a cohort of diarrhoeic canine faecal samples to (i) characterize the spectrum of viruses detected in clinical submissions, (ii) recover genomes to enable phylogenetic placement of key detected taxa and (iii) identify viruses not represented in routine diagnostic panels that merit targeted follow-up. Collectively, these data provide a baseline genomic resource for UK canine enteric virus surveillance and inform the design of subsequent epidemiological studies aimed at resolving disease association and transmission interfaces.

## Methods

### Sample collection

Faecal samples were obtained through the Small Animal Veterinary Surveillance Network virtual biobank, which enables expedited retrieval of surplus clinical specimens from diagnostic laboratories after completion of diagnostic testing and prior to disposal. Samples were received in February 2022 from the biobank and stored at −80 °C until further processing. For this project, residual faecal samples were obtained from 80 dogs presenting with diarrhoea that had previously been screened using the Canine Diarrhoea PCR Panel (CDPP; IDEXX Laboratories), which tests for canine parvovirus-2, canine enteric coronavirus (CECoV), canine distemper virus, Giardia spp., Cryptosporidium spp., Clostridium perfringens and Salmonella spp. Although all samples had reportedly undergone CDPP testing, associated diagnostic records could only be retrieved for 74 samples. Samples were selected to include the following: (i) samples in which no pathogen was detected by the CDPP panel, to assess whether additional agents may have been present (n=18); (ii) a small subset that had previously undergone CECoV RT-PCR screening targeting the membrane (M) gene in a previous study (n=12) [12] was included as external controls; and (iii) samples with single or mixed infections identified by the CDPP panel, to investigate whether other potential infectious causes may also have been present (n=44). Where available, accompanying metadata, including sex, breed, sampling date and postcode, were collated for downstream comparative analyses (Table S1, available in the online Supplementary Material).

### Viral enrichment, nucleic acid extraction and amplification

Faecal samples were processed for viral enrichment, nucleic acid extraction and sequence-independent amplification as described previously [13], with minor modifications. Briefly, 10% faecal suspensions in PBS were clarified by centrifugation, sequentially filtered through 0.8 µm and 0.45 µm membranes, before treatment with Baseline-ZERO DNase (Cambio), TURBO DNase (Thermo Fisher Scientific/Ambion) and RNase ONE Ribonuclease (Promega), to remove unprotected nucleic acids prior to extraction. Total RNA and DNA were extracted using the QIAamp Viral RNA Mini Kit (Qiagen) without carrier RNA or the use of DNase I before performing sequence-independent single-primer amplification (SISPA) [14], with AMPure XP (Beckman Coulter) bead clean-up between stages using a 1.8× bead-to-sample ratio. PBS-only negative controls were used alongside the samples.

### Library preparation and Illumina sequencing

Sequencing libraries were prepared from amplified material using the NEBNext Ultra II FS DNA Library Prep Kit (New England Biolabs) with dual indexing (NEBNext Multiplex Oligos for Illumina). Libraries were sequenced on an Illumina MiSeq platform using 2×250 bp paired-end chemistry, generating a total of 20.6 million reads.

### Read processing and assembly

Adapter and SISPA primer sequences were removed from raw reads using Cutadapt v4.5 [15], followed by quality trimming (minimum sliding-window quality score of 20). De novo assembly was performed using MEGAHIT v1.2.9 [16] with default parameters, and contigs shorter than 1,000 nt were excluded from downstream analyses.

### Viral contig identification and curation

To provide an initial overview of viral content, reads were profiled using Kraken2 v2.1.2 [17] against the viral RefSeq database (downloaded on 24 April 2025), and the proportion of viral reads per library was assessed. For contig-level virus discovery, putative viral sequences were identified using complementary homology- and signature-based approaches. Contigs were queried against the Virus-Host DB protein database [18] (downloaded on 8 November 2024) using BLAST+ v2.15.0 [19] with an e-value threshold of 1×10⁻⁵ and minimum query coverage per high-scoring segment of 30%. In parallel, VirSorter2 v2.2.3 [20] was used with default parameters to detect viral contigs; contigs identified by either method were retained for downstream refinement.

Candidate viral contigs were extended using Contig Overlap Based Re-Assembly [21]. Coding sequences were predicted using Prodigal v2.6.3 [22] in metagenomic mode, and translated proteins were screened against RVDB-prot v29.0 [23] using HMMER v3.3.2 [24]; contigs encoding proteins consistent with recognized viral families (e-value ≤1×10⁻⁵) were retained. Genome completeness was assessed using ViralQC [25], retaining contigs with estimated completeness ≥50%. Contigs not scored by ViralQC were evaluated using a secondary classification approach based on MMseqs2 v14.7 [26] searches against an International Committee on Taxonomy of Viruses (ICTV)-derived protein database and a lowest common ancestor assignment framework, applying the same completeness threshold. The resulting high-confidence contig set was dereplicated using dRep v3.4.0 [27] (primary clustering 90% ANI; secondary clustering 95% ANI), and only genomes containing at least one complete open reading frame were retained.

Provisional contig annotations were generated using BLASTx against the Virus-Host DB (e-value ≤1×10⁻⁵; minimum query coverage 30%) to guide downstream phylogenetic placement. Reads were mapped to assembled contigs for all retained genomes using bwa-mem2 v2.2.1 [28] to assess read support and coverage across assemblies. Where genomes were incomplete, reads were additionally mapped to the closest available reference genome sharing ≥90% nucleotide identity to support scaffold-guided extension and local gap filling. Read alignments were processed using the mpileup function implemented in SAMtools [29] to assess breadth of coverage and refine genome sequences. Final assemblies were inspected manually in IGV v2.12.3 [30].

### Phylogenetic analysis and taxonomic assignment

Phylogenetic inference was conducted on dereplicated contigs representing either complete genomes (Circoviridae) or complete marker protein sequences from key taxa: Parvoviridae NS1, kobuvirus polyprotein, Astroviridae capsid, CECoV RdRp, sapovirus polyprotein and rotavirus VP2. Marker open reading frames were compared against the NCBI nr database using BLASTp, with closely related sequences retrieved alongside representative ICTV reference taxa for each group. For marker genes with documented recombination within particular viral taxa (e.g. astrovirus capsid protein), recombination screening was performed using RDP5 [31]. Recombination events were evaluated using multiple detection methods implemented (RDP, GENECONV, MaxChi, Chimaera, SiScan and 3Seq), with multiple-testing correction applied. Sequences were classified as recombinant only when supported by at least four independent methods under a corrected significance threshold (P<0.05). Sequences identified as recombinant under these criteria were excluded from downstream phylogenetic analysis. Phylogenetic tree reconstruction was performed as described previously [32]. Briefly, sequences were aligned using MAFFT v7.047 [33], trimmed to remove poorly aligned regions, and maximum-likelihood phylogenies were inferred using IQ-TREE v1.6.12 [34] with ultrafast bootstrap support. Trees were subsequently visualized in RStudio v2024.09.0 [35] using the ggtree package [36].

### Targeted comparative analysis

For selected viruses exhibiting atypical divergence patterns or features of interest, similarity plots were generated in RStudio [35] using a custom sliding-window nucleotide identity script (Supplementary Results) applied to MAFFT [33] alignments (200 nt window; 20 nt steps). Plots were produced using ggplot2 [37]. For Protoparvovirus Dog/89740/UK/2022, a 3D structural model of the core capsid region (VP2) was generated using AlphaFold 3 [38], and key amino-acid differences relative to the closest reference sequence were mapped onto the model.

### Viral abundance, distribution and co-occurrence analyses

Viral abundance was estimated by mapping reads from all libraries to the final dereplicated viral contig set using bwa-mem2 v2.2.1 [28] and summarizing coverage and read counts with CoverM v0.7.0 [39]. A contig was considered present in a library if ≥50% of its length was covered by mapped reads, and contig read counts were aggregated to generate abundance matrices for visualization using pheatmap [40]. To assess the sensitivity of this threshold, supplementary analyses were also performed using relaxed breadth-of-coverage criteria of ≥20% and ≥10% of contig length covered by mapped reads (Table S2). Geographic distributions of viral detections were mapped in R using postcodes for the veterinary practice that submitted the original sample through the postcodes.io API (https://postcodes.io/docs/api/). Maps were generated using Natural Earth UK basemap polygons (via rnaturalearth) and plotted with ggplot2 [37].

## Results

### Summary of viral metagenomic sequencing

Viral metagenomic sequencing of 80 canine faecal samples yielded (near-) complete viral genomes in 27 out of 80 samples (33.8%). Across all 80 libraries, sequencing generated a mean of 128,646 read pairs per sample (median 117,888; IQR 98,787–140,619), of which a mean of 12,161 read pairs (9.19%) were classified as viral by Kraken2 (median viral fraction 4.08%; IQR 1.91–10.4%; Fig. 1, Table S3). Of virus-positive samples, 7 out of 27 (25.9%) contained more than 1 virus. After dereplication to collapse redundant near-identical sequences, 14 high-confidence viral genomes were retained, representing 12 species across 7 families, comprising both RNA and DNA viruses (Fig. 2, Table 1).

**Table 1. Viral genomes recovered from faecal samples. Mean depth coverage refers to dereplicated genomes**
| Virus | Taxonomy (family; genus) | Detections (n) | GenBank accession IDs | Length (nt) | Mean coverage depth (×) |
| --- | --- | --- | --- | --- | --- |
| Canine enteric coronavirus | Coronaviridae; Alphacoronavirus | 13 | OZ453977.1, OZ453979.1, OZ453836.1 | 28,092–29,139 | 55–125 |
| Canine circovirus | Circoviridae; Circovirus | 5 | OZ453982.1 | 2,063 | 305 |
| Canine kobuvirus | Picornaviridae; Kobuvirus | 5 | OZ453980.1 | 8,012 | 216 |
| Canine bufavirus | Parvoviridae; Protoparvovirus | 4 | OZ453981.1 | 4,515 | 205 |
| Canine astrovirus genogroup I | Astroviridae; Mamastrovirus | 2 | OZ453984.1 | 6,554 | 4,330 |
| Canine astrovirus genogroup II | Astroviridae; Mamastrovirus | 1 | OZ453978.1 | 6,345 | 225 |
| Rotavirus C | Reoviridae; Rotavirus | 2 | OZ454010.1- OZ454020.1 | 13,059 | 6 |
| Sapovirus | Caliciviridae; Sapovirus | 1 | OZ454013.1 | 2,895 | 64 |
| Canine minute virus (Carnivore bocaparvovirus 1) | Parvoviridae; Bocaparvovirus | 1 | OZ453835.1 | 5,163 | 2,538 |
| Canine bocavirus 3 | Parvoviridae; Bocaparvovirus | 1 | OZ453983.1 | 5,165 | 1,370 |
| Canine parvovirus 2 | Parvoviridae; Protoparvovirus | 1 | OZ453693.1 | 4,775 | 446 |
| Protoparvovirus Dog/89740/UK/2022 (human–canine-associated parvovirus 1) | Parvoviridae; Protoparvovirus | 1 | OZ453985.1 | 4,775 | 180 |

> Fig. 1.: (a) Geographic distribution of collected canine faecal samples. (b) The number of reads in each sample and the proportion identified as viral, as identified by Kraken2.

> Fig. 2.: (a) UK distribution of putative canine enteric viruses. Canine bocavirus 3 and canine parvovirus 2 detections are not mapped due to lack of available metadata. (b) Heatmap showing viruses detected in samples and respective read counts.

The most frequently detected viruses were CECoV (13 detections), canine circovirus and canine kobuvirus (5 each), canine bufavirus (4), canine astrovirus (3) and rotavirus C (RVC; 2). Single detections were observed for canine minute virus, canine bocavirus 3, canine parvovirus 2, human–canine-associated parvovirus 1 (HCAPV-1) and sapovirus (Table 1). Per-sample metadata, diagnostic PCR panel results and viral metagenomic detections are provided in Table S1.

## DNA viruses

### Canine parvovirus type 2

A single canine parvovirus type 2 (CPV-2) genome (CPV-2 Dog/5365/UK/2022) was detected in a sample negative by the diagnostic PCR panel (Fig. 3b). Full-length VP2 phylogenetic analysis placed the strain within one of three basal lineages outside the CPV-2a/2b/2c clade, the predominant domestic dog clade since the 1970s (Fig. 4a). This group is designated here as ‘raccoon-associated’ due to over-representation of Procyon lotor–derived sequences, although it is best interpreted more broadly as a wildlife-associated CPV-like lineage, with occasional sequences from other wildlife hosts (such as fisher and bobcat) and a single report from a domestic dog in the USA (OR063911.1). Consistent with this phylogenetic placement, VP2 residue profiling (used for CPV typing) identified 426N at the key discriminatory site that distinguishes CPV-2a/2b/2c variants. However, ancestral residues were retained at 300 and 305 (300D/305D) rather than the canonical CPV-2a/2b/2c background (300G/305Y), consistent with early-diverging CPV genotypes (Fig. 4b). Compiling all UK VP2 CPV-2 sequences, most were placed in CPV-2a or 2b, with CPV-2 Dog/5365/UK/2022 being the first example of this earlier-diverging lineage in the UK and most closely related to Procyon lotor parvovirus strain Tufts (MW365734.1), sharing 99.31% nucleotide identity.

> Fig. 3.: Phylogenetic analysis of ssDNA viruses detected in this study (black stars). For Circovirus (a), whole genomes were used (nucleotide); for Parvoviridae (b), NS1 protein sequences were used. The tree includes the nearest database matches and representative ICTV genera. Branch lengths reflect estimated substitutions per site.

> Fig. 4.: (a) Phylogenetic reconstruction of VP2 capsid protein (1,755 nucleotides). Blue leaves, UK sequences; black stars, this study. (b) Capsid amino acid residues associated with canine parvovirus 2 (CPV-2) lineages isolated from raccoons and bobcat (Raccoon A, B and C), which includes the dog sequence from this study (*). Also included are the sequences for feline parvovirus (FPV) and the CPV-2a-, b- and c-related prototypes.

### Human–canine-associated parvovirus 1

Another complete protoparvovirus sp. genome (Protoparvovirus Dog/89740/UK/2022) was recovered from a single individual. Under current ICTV demarcation criteria, this virus falls within the same species as the recently described HCAPV-1 (NS1: 89% aa identity to HCAPV-1.2, PQ310105.1; species threshold: 85%). In NS1 phylogenetic analysis, this species falls as a sister to Protoparvovirus carnivoran 5, which encompasses the recently described Newlavirus, a highly prevalent virus of foxes and less commonly dogs (Fig. 3b). The genome architecture of Protoparvovirus Dog/89740/UK/2022 was conserved relative to the closest HCAPV-1-related references (Fig. 5a). Despite species-level relatedness, capsid comparison showed non-uniform divergence. The N-terminal VP1u region was highly similar (~99% amino acid identity) between the UK canine and HCAPV-1 sequences, whereas divergence increased across the VP2-shared capsid core (82% amino acid identity) (Fig. 5b). Alignment-based mapping identified four discrete regions of elevated amino-acid divergence, and structural projection onto the UK VP2-core model showed that these correspond to predicted surface-exposed segments (loops 1–4) (Fig. 5c). In addition, loops 2–4 showed lower pLDDT (predicted Local Distance Difference Test) scores than the VP2 core, a pattern expected for exposed loop regions that are less tightly constrained by local packing interactions than the capsid core.

> Fig. 5.: (a) Genome organization for Protoparvovirus Dog/89740/UK/2022 and its closest known relatives, HCAPV-1. (b) Similarity plot analysis comparing nucleotide identity of HCAPV-1.2 and Newlavirus. (c) AlphaFold 3D reconstruction of the VP2 capsid protein for Protoparvovirus Dog/89740/UK/2022. pLDDT, per-residue confidence metric.

In addition to Protoparvovirus Dog/89740/UK/2022 and CPV-2 Dog/5365/UK/2022, another protoparvovirus, canine bufavirus, was detected in four dogs. Furthermore, two bocaparvoviruses were also recovered, assigned to canine minute virus (also known as Carnivore bocaparvovirus 1; CBoV-1) and canine bocavirus 3 (CBoV-3), based on NS1 phylogenetic placement (Fig. 3b). The CBoV-3 strain (CBoV-3 Dog/786412/UK/2022) shared 98.9% nucleotide identity with the only other publicly available complete genome from a dog in the USA (NC_076995.1). The CBoV-1 strain, on the other hand, grouped with multiple European lineages, with the closest reference (Canine minute virus isolate 4033/Italy/2012; MN947833.1) at 99.3% nucleotide identity.

### Canine circovirus

A complete canine circovirus was detected in dog 89740. Whole-genome phylogenetic analysis placed the strain within the diversity of previously reported canine circoviruses with no evidence of a distinct lineage (Fig. 3a). Read mapping identified the virus in four additional libraries.

## RNA viruses

### Canine enteric coronaviruses

Three CECoV genomes were recovered. Comparison with 2022 UK CECoV reference genomes from our previous study [12], which included stool samples collected in the same year, showed that two were near-identical to previously characterized strains (Fig. 6b). Specifically, CECoV Dog 8288/2022 was nearly identical to CECoV Dog 10/2022 (OX335534.1 [12]; >99.9% nucleotide identity), while CECoV Dog 14875/2022 was 100% identical to CECoV Dog 61/2022 (OX335623.1 [12]), previously generated from the same faecal sample [12]. In contrast, the third genome, CECoV Dog 68866/2022, was markedly divergent, with an average nucleotide identity of 96% to its nearest UK-related reference (OX335541.1 [12], Dog 11/2022). Similarity profiling indicated that this divergence was not uniform across the genome, with the strongest signal localized to ORF1a and the nucleocapsid (N) gene, and more modest reductions in the S N-terminal domain–proximal region and the M gene (Fig. S1A). Within ORF1a, the largest drop in identity mapped to nonstructural protein 3 (nsp3), falling below 75% across the macro domain.

> Fig. 6.: Phylogenetic analysis of ssRNA viruses detected in this study (black stars), based on (a) Rotavirus C (VP2), (b) Alphacoronavirus (RdRp), (c) Kobuvirus (polyprotein), (d) Mamastrovirus (capsid) and (e) Sapovirus (polyprotein). The analysis includes the closest matching sequences and representative members from ICTV-designated genera. Branch lengths reflect evolutionary divergence, measured by the number of amino acid substitutions per site.

### Kobuvirus

A complete canine kobuvirus genome was detected clustering within recognized canine kobuvirus diversity (Fig. 6c). Consistent with the limited variation reported for this group, polyprotein sequences showed low divergence (mean pairwise amino-acid identity=98.5%). This represents a re-detection of canine kobuvirus in the UK since its first report in 2008 [41]. Of the four kobuvirus detections, two were from Scotland (Ayr and Edinburgh) with the other two from South Yorkshire.

### Sapovirus

A partial sapovirus genome of 2,953 nt (of ~7.4 kb) was recovered from the same dog where Protoparvovirus Dog/89740/UK/2022 was also detected. The recovered fragment mapped within the polyprotein region rather than the capsid (VP1). Phylogenetic placement based on this region assigned the virus to genogroup GXIII, a clade comprising viruses reported from canids (Fig. 6e). The nearest available reference sequence was JN387134.2 (USA, 2009), sharing 90.2% nucleotide identity.

### Rotavirus C

RVC was detected in 2 dogs (Dogs 86900 and 4163) from South Yorkshire and Buckinghamshire, with all 11 genome segments recovered for strain characterization from Dog 86900. Segment-based phylogenies placed the UK strain within the canid-associated RVC lineage, clustering with previously described domestic dog strains; where available, related raccoon dog sequences also grouped within this clade (Figs 6a and S2).

### Canine astrovirus

Three dogs were positive for canine astrovirus (Dogs 20240, 20997 and 4019), with two recovered dereplicated genomes showing the canonical astrovirus organization (5′–ORF1a–ORF1b–ORF2–3′). ORF2 (capsid)-based phylogenetic inference placed one strain (20240/UK/2022) in canine astrovirus genogroup I and the other (4019/UK/2022) in genogroup II; genogroup I is predominantly represented by canine sequences, whereas genogroup II is less frequently reported in dogs (Fig. 6d). The highest homology references for the genogroup II strain were from dogs in Hungary and Australia (KX599354.1 and PV418557.1), with 95.3% nucleotide identity to the partial Hungarian genome region and 91.1% to the complete Australian genome. Similarity plot analysis revealed a genome-wide divergence pattern with no discrete ORF2 breakpoint, consistent with background evolutionary distance rather than a capsid-localized event (e.g. recent ORF2 recombination) (Fig. S1B). Sensitivity analyses using relaxed criteria for viral detection identified additional low-level canine astrovirus genogroup I detections. Detections increased from 2 at the primary ≥50% breadth threshold to 7 and 16 at the ≥20% and ≥10% thresholds, respectively (Table S2).

### Comparison with routine diagnostic PCR and high-throughput sequencing co-detections

Comparison between high-throughput sequencing (HTS) and the IDEXX diagnostic PCR was possible only for CECoV and CPV-2, the only two viruses represented in both methods. For CECoV, detection by HTS was significantly associated with PCR positivity (Fisher’s exact test, P<0.001), although some discordant samples showed limited HTS mapping support or fell below the breadth threshold used for HTS detection (Supplementary Results; Fig. S3). For CPV-2, cross-platform comparison was limited, with only two discordant observations: one sample was PCR-positive/HTS-negative, and one was HTS-positive/PCR-negative. Within the HTS dataset, multiple viruses were detected in 7 out of 27 virus-positive samples, but no virus–virus co-detection associations remained significant after FDR correction (Supplementary Results; Fig. S3).

## Discussion

Despite advances in HTS, routine veterinary diagnostic uptake remains constrained by cost, workflow complexity and specialist bioinformatic requirements [42]. In this study, HTS broadened virus detection beyond predefined targets and has helped prioritize candidates for further investigation to clarify clinical relevance [7]. Accordingly, from this cohort, we detected 12 viruses using HTS, including several not previously reported in UK dogs with known or suspected enteric pathogenic potential.

### Parvovirus diversity beyond typical domestic dog lineages

CPV-2 is a major cause of acute haemorrhagic gastroenteritis in dogs, as well as a long-standing target of routine vaccination programmes [43]. Following the emergence of the original CPV-2 lineage in the late 1970s, contemporary circulation of strains in domestic dogs has been dominated by CPV-2a/2b/2c lineages [44], which harbour capsid (VP2) substitutions associated with efficient infection and sustained transmission in dogs. A previous large survey of CPV-2 in the UK identified only CPV-2a and -2b [45]. In the present study, we recovered a single divergent CPV-2 strain outside these CPV-2a/2b/2c clades, in a position consistent with prior phylogenies in which wildlife-derived CPV-like viruses branch basal to these domestic dog lineages [46]. In keeping with this, prior experimental work has identified the VP2 300-loop as a major host-range determinant: wildlife-associated CPV variants carrying VP2-300D show reduced infectivity in canine cells, whereas a single 300D→300G substitution can restore infection of canine cells in vitro [47]. Accordingly, the presence of VP2-300D in CPV-2 Dog/5365/UK/2022 may provide one plausible explanation for limited establishment in domestic dog populations. However, our detection and a further report from a domestic dog in the USA (OR063911.1) confirm that canine infection by such wildlife-associated variants can nevertheless occur. As a result of these detections in domestic dogs being rare, the clinical relevance of this lineage in pets remains unclear.

This pattern is consistent with occasional spillover into dogs at the domestic–wildlife interface. The absence of raccoons in the UK suggests a broader sylvatic reservoir. Given reports of this clade in non-procyonid carnivores (e.g. mustelids and felids) [48], and evidence for recurrent cross-species transmission among diverse carnivore hosts [46], a priority is coordinated surveillance across domestic and sylvatic animals. In the UK, mustelids such as badgers, pine martens and otters represent practical initial targets for such efforts.

A further important observation was the recovery of a protoparvovirus (Protoparvovirus Dog/89740/UK/2022) that meets ICTV species criteria [49] for HCAPV-1. HCAPV-1 was first reported in China from human oropharyngeal secretions, with additional detections in canine tissues and oropharyngeal swabs [50]. However, in the subset of pet dogs and their close human contacts, HCAPV-1-positive humans and dogs were not identified within the same matched human–dog pairs, limiting inference about direct transmission. Genomic comparison of Protoparvovirus Dog/89740/UK/2022 with available HCAPV-1 sequences suggests that capsid divergence is concentrated in predicted surface-exposed regions, focusing attention on these sites as candidates for potential effects on host interaction and immune recognition. Notably, we detected this virus in faeces, whereas the initial report was based primarily on oropharyngeal secretions and lymph node tissue. Accordingly, tissue tropism cannot be inferred, and faecal detection could reflect enteric replication, systemic shedding or transient passage. Priority follow-up should focus on case-control studies in dogs to evaluate disease association, alongside in vitro studies assessing potential host range using cell culture systems.

### Detection of an additional CECoV lineage during the 2022 UK outbreak

Another common virus, CECoV, was detected in several of the dogs sampled. These genomes were obtained from samples collected in 2022 when contemporaneous genomic analyses identified circulation of a CECoV lineage closely related to the virus associated with a 2020 UK vomiting outbreak but carrying additional spike-gene recombination [12, 51]. Within our dataset, one genome corresponded to this recombinant 2022 lineage, one clustered with the clade containing the 2020 minor variant, and a third fell within this minor-variant clade but showed additional divergence concentrated in ORF1a (including nsp3). Variation in the nsp3 macrodomain, a region associated with ADP-ribosylation–mediated antiviral responses [52], underscores the value of whole-genome surveillance for identifying emergent variants that may have distinct viral fitness impacts and may be missed by single-locus typing. This complements our earlier outbreak work showing that reliance on single-gene sequencing alone can fail to resolve key genome-wide differences, including recombination signals that are only apparent from whole-genome comparisons [12].

### Reference gaps and complex infection dynamics

Further detections in this study highlight that publicly available reference genomes for canine enteric viruses remain uneven, with several taxa and lineages still underrepresented. Viral metagenomic screening therefore has particular value for establishing baseline circulation and identifying candidates for prioritized follow-up. More broadly, the capacity to characterize co-detections supports a shift away from strict one-pathogen/one-syndrome interpretations of canine enteric disease, where viral burden, host factors and coinfections jointly shape clinical expression [3, 5, 53, 54]. In that regard, detections of viruses with potential immunomodulatory relevance warrant consideration as contextual modifiers in future studies. For example, it has been suggested that canine circovirus–CPV-2 co-detections, like those detected in this study, have been proposed to enhance CPV-2 replication by promoting immunosuppression, potentially via canine circovirus antagonism of type I IFN (IFN-I) responses [55].

### Interpreting UK-first detections in dogs

Our data provide several examples of viruses that may be overlooked by current surveillance strategies. Although RVC has previously been reported in humans in the UK [56], we report the first detections locally of canine sapovirus, canine astrovirus genogroup II, canine bufavirus, canine minute virus and canine bocavirus 3 (Table S4). Several of these detections justify targeted follow-up because there are prior signals of clinical relevance. For example, canine bocavirus 3 has been detected previously in the liver of a dog following severe illness and death, supporting pathogenic potential [57]. Similarly, canine sapovirus has been detected in dogs with acute gastroenteritis but not in healthy controls, supporting a possible association with clinical disease [58]. Furthermore, the first UK detection of the known pathogen canine minute virus (CnMV/CPV-1) [59] indicates the extent to which internationally recognized canine viruses may be missed locally, supporting periodic, HTS-guided updating of PCR targets.

Other viruses warrant follow-up because sparse genomic representation in dogs likely reflects limited investigation and/or poor detectability with existing panels. For instance, the RVC detection in this study is consistent with the presence of a canid-associated clade [60] that remains poorly represented in available sequence data, despite extensive molecular characterization of RVC in pigs and humans and, to a lesser extent, cattle [61]. Similarly, although sapoviruses are most extensively characterized in humans and pigs [62, 63], our partial genome adds to the limited sequence data available for the canid-associated genogroup GXIII lineage [9, 64].

Despite these findings, virus detection alone does not establish causation in individual diarrhoeal cases [65]. Accordingly, this study primarily informs virus circulation and genomic diversity, not attributable risk. For several taxa identified here (including kobuvirus and bufavirus), published epidemiological evidence for disease association remains unclear [41, 58, 66], and interpretation in the present study is further constrained by the absence of matched healthy controls. Nevertheless, these data provide a useful snapshot of viruses detected in UK clinical submissions. From a diagnostic perspective, these findings help prioritize additional targets for evaluation and possible inclusion in testing workflows. However, as economic and operational barriers continue to decline, HTS may become increasingly feasible for routine veterinary surveillance and, in some settings, shift from an adjunct to a first-line detection approach [42].

## Conclusion

In summary, we have expanded the known circulating viral diversity of UK domestic dogs, including seven taxa not previously reported in UK dogs. While detection alone cannot establish disease causation, these findings indicate that routine targeted testing may under-represent circulating enteric viral diversity and support an adaptive diagnostic approach that combines PCR screening with periodic genome-informed recalibration, helping to define priorities for targeted epidemiological and functional follow-up.

## Declaration of generative AI use

During the preparation of this manuscript, J.P. used GPT-5.4 (OpenAI) to assist with language refinement and sentence restructuring. After using this tool, the authors reviewed and edited the content as needed and take full responsibility for the content of the published article.

## Supplementary material

## References

1. 1. O’NeillDG PriskLJ BrodbeltDC ChurchDB AllertonF Epidemiology and clinical management of acute diarrhoea in dogs under primary veterinary care in the UKPLoS One202520e032420310.1371/journal.pone.032420340498704PMC12156985
2. 2. VolkmannM SteinerJM FosgateGT ZentekJ HartmannS et al Chronic diarrhea in dogs - Retrospective study in 136 casesJ Vet Intern Med2017311043105510.1111/jvim.1473928703447PMC5508351
3. 3. GizziAB da R OliveiraST LeuteneggerCM EstradaM KozemjakinDA et al Presence of infectious agents and co-infections in diarrheic dogs determined with a real-time polymerase chain reaction-based panelBMC Vet Res2014102310.1186/1746-6148-10-2324433321PMC3896730
4. 4. HoustonDM RibbleCS HeadLL Risk factors associated with parvovirus enteritis in dogs: 283 cases (1982-1991)J Am Vet Med Assoc19962085425468603904
5. 5. DuijvestijnM Mughini-GrasL SchuurmanN SchijfW WagenaarJA et al Enteropathogen infections in canine puppies: (Co-)occurrence, clinical relevance and risk factorsVet Microbiol201619511512210.1016/j.vetmic.2016.09.00627771056PMC7130724
6. 6. MarksSL RankinSC ByrneBA WeeseJS Enteropathogenic bacteria in dogs and cats: diagnosis, epidemiology, treatment, and controlJ Vet Intern Med2011251195120810.1111/j.1939-1676.2011.00821.x22092607
7. 7. RussellT FormiconiE CaseyM McElroyM MallonPWG et al Viral Metagenomic next-generation sequencing for one health discovery and surveillance of (Re)emerging viruses: a deep reviewInt J Mol Sci202526983110.3390/ijms2619983141097095PMC12524960
8. 8. WangH LiZ LiC MaY SunQ et al Viral metagenomic analysis of the fecal samples in domestic dogs (Canis lupus familiaris)Viruses20231568510.3390/v1503068536992396PMC10058366
9. 9. MifsudJCO HarveyE Van BrusselK OlssonA PitcherBJ et al Diverse viral pathogens in Australian canines: limited geographic structure and the first detection of an RNA virus in dingoesVirus Evol202511veaf04210.1093/ve/veaf04240584255PMC12202209
10. 10. FahsbenderE AltanE SeguinMA YoungP EstradaM et al Chapparvovirus DNA found in 4% of dogs with diarrheaViruses20191139810.3390/v1105039831035625PMC6563200
11. 11. MorenoPS WagnerJ MansfieldCS StevensM GilkersonJR et al Characterisation of the canine faecal virome in healthy dogs and dogs with acute diarrhoea using shotgun metagenomicsPLoS One201712e017843310.1371/journal.pone.017843328570584PMC5453527
12. 12. Cunningham-OakesE PilgrimJ DarbyAC AppletonC JewellC et al Emerging variants of canine enteric coronavirus associated with outbreaks of gastroenteric diseaseEmerg Infect Dis2024301240124410.3201/eid3006.23118438782018PMC11139001
13. 13. PilgrimJ SeechurnN Cunningham-OakesE DobbsP LopezJ et al Emergence risks from within? Metagenomic analysis of mosquito viromes from two zoos reveals mosquito-associated orthobunyaviruses in the UK Genomics 202510.1101/2025.05.01.651672
14. 14. GreningerAL NaccacheSN FedermanS YuG MbalaP et al Rapid metagenomic identification of viral pathogens in clinical samples by real-time nanopore sequencing analysisGenome Med201579910.1186/s13073-015-0220-926416663PMC4587849
15. 15. MartinM Cutadapt removes adapter sequences from high-throughput sequencing reads EMBnet J 2011171010.14806/ej.17.1.200
16. 16. LiD LiuC-M LuoR SadakaneK LamT-W MEGAHIT: an ultra-fast single-node solution for large and complex metagenomics assembly via succinct de Bruijn graphBioinformatics2015311674167610.1093/bioinformatics/btv03325609793
17. 17. WoodDE LuJ LangmeadB Improved metagenomic analysis with Kraken 2Genome Biol20192025710.1186/s13059-019-1891-031779668PMC6883579
18. 18. MiharaT NishimuraY ShimizuY NishiyamaH YoshikawaG et al Linking virus genomes with host taxonomyViruses201686610.3390/v803006626938550PMC4810256
19. 19. CamachoC CoulourisG AvagyanV MaN PapadopoulosJ et al BLAST+: architecture and applicationsBMC Bioinformatics2009104212000350010.1186/1471-2105-10-421PMC2803857
20. 20. GuoJ BolducB ZayedAA VarsaniA Dominguez-HuertaG et al VirSorter2: a multi-classifier, expert-guided approach to detect diverse DNA and RNA virusesMicrobiome202193710.1186/s40168-020-00990-y33522966PMC7852108
21. 21. ChenL BanfieldJF COBRA improves the completeness and contiguity of viral genomes assembled from metagenomesNat Microbiol2024973775010.1038/s41564-023-01598-238321183PMC10914622
22. 22. HyattD ChenG-L LocascioPF LandML LarimerFW et al Prodigal: prokaryotic gene recognition and translation initiation site identificationBMC Bioinformatics20101111910.1186/1471-2105-11-11920211023PMC2848648
23. 23. BigotT TemmamS PérotP EloitM RVDB-prot, a reference viral protein database and its HMM profilesF1000Res2019853010.12688/f1000research.18776.232983411PMC7492780
24. 24. FinnRD ClementsJ EddySR HMMER web server: interactive sequence similarity searchingNucleic Acids Res201139W293710.1093/nar/gkr36721593126PMC3125773
25. 25. PengC ShangJ GuanJ SunY ViralQC: a tool for assessing completeness and contamination of predicted viral contigsArXiv202510.1093/bioinformatics/btag463PMC1350130342635218
26. 26. SteineggerM SödingJ MMseqs2 enables sensitive protein sequence searching for the analysis of massive data setsNat Biotechnol2017351026102810.1038/nbt.398829035372
27. 27. OlmMR BrownCT BrooksB BanfieldJF dRep: a tool for fast and accurate genomic comparisons that enables improved genome recovery from metagenomes through de-replicationISME J2017112864286810.1038/ismej.2017.12628742071PMC5702732
28. 28. VasimuddinM MisraS LiH AluruS Efficient architecture-aware acceleration of BWA-MEM for multicore systems2019 IEEE International Parallel and Distributed Processing Symposium (IPDPS)Rio de Janeiro, BrazilIEEE201931432410.1109/IPDPS.2019.00041
29. 29. LiH HandsakerB WysokerA FennellT RuanJ et al The Sequence Alignment/Map format and SAMtoolsBioinformatics2009252078207910.1093/bioinformatics/btp35219505943PMC2723002
30. 30. RobinsonJT ThorvaldsdóttirH WincklerW GuttmanM LanderES et al Integrative genomics viewerNat Biotechnol201129242610.1038/nbt.175421221095PMC3346182
31. 31. MartinDP VarsaniA RoumagnacP BothaG MaslamoneyS et al RDP5: a computer program for analyzing recombination in, and removing signals of recombination from, nucleotide sequence datasetsVirus Evol20217veaa08710.1093/ve/veaa08733936774PMC8062008
32. 32. PilgrimJ WidlakeE WilsonR VauxAGC MedlockJM et al Mosquito viromes across England and Wales reveal hidden arbovirus signals and limited ecological structuringFront Microbiol202617174922810.3389/fmicb.2026.174922841657910PMC12872884
33. 33. KatohK MisawaK KumaK MiyataT MAFFT: a novel method for rapid multiple sequence alignment based on fast Fourier transformNucleic Acids Res2002303059306610.1093/nar/gkf43612136088PMC135756
34. 34. NguyenL-T SchmidtHA von HaeselerA MinhBQ IQ-TREE: a fast and effective stochastic algorithm for estimating maximum-likelihood phylogeniesMol Biol Evol20153226827410.1093/molbev/msu30025371430PMC4271533
35. 35. Posit Team RStudio: Integrated Development Environment for RBoston, MAPosit Software, PBC2025
36. 36. YuG Using ggtree to visualize data on tree-like structuresCurr Protoc Bioinform202069e9610.1002/cpbi.9632162851
37. 37. WickhamH ggplot2New York, NYSpringer New York2009
38. 38. AbramsonJ AdlerJ DungerJ EvansR GreenT et al Accurate structure prediction of biomolecular interactions with AlphaFold 3Nature202463049350010.1038/s41586-024-07487-w38718835PMC11168924
39. 39. AroneySTN NewellRJP NissenJN CamargoAP TysonGW et al CoverM: read alignment statistics for metagenomicsBioinformatics202541btaf14710.1093/bioinformatics/btaf14740193404PMC11993303
40. 40. KoldeR pheatmap: Pretty Heatmaps [Internet]. R package version 1.0.12n.dhttps://cran.r-project.org/package=pheatmap
41. 41. Carmona-VicenteN BuesaJ BrownPA MergaJY DarbyAC et al Phylogeny and prevalence of kobuviruses in dogs and cats in the UKVet Microbiol201316424625210.1016/j.vetmic.2013.02.01423490561PMC7127238
42. 42. Maljkovic BerryI MelendrezMC Bishop-LillyKA RutvisuttinuntW PollettS et al Next generation sequencing and bioinformatics methodologies for infectious disease research and public health: approaches, applications, and considerations for development of laboratory capacityJ Infect Dis2020221S292S30710.1093/infdis/jiz28631612214
43. 43. DecaroN BuonavogliaC Canine parvovirus--A review of epidemiological and diagnostic aspects, with emphasis on type 2CVet Microbiol201215511210.1016/j.vetmic.2011.09.00721962408PMC7173204
44. 44. HaoX LiY XiaoX ChenB ZhouP et al The changes in canine parvovirus variants over the yearsIJMS2022231154010.3390/ijms23191154036232841PMC9569878
45. 45. CleggSR CoyneKP ParkerJ DawsonS GodsallSA et al Molecular epidemiology and phylogeny reveal complex spatial dynamics in areas where canine parvovirus is endemicJ Virol2011857892789910.1128/JVI.01576-1021593180PMC3147911
46. 46. AllisonAB KohlerDJ FoxKA BrownJD GerholdRW et al Frequent cross-species transmission of parvoviruses among diverse carnivore hostsJ Virol2013872342234710.1128/JVI.02428-1223221559PMC3571474
47. 47. AllisonAB OrgantiniLJ ZhangS HafensteinSL HolmesEC et al Single mutations in the VP2 300 loop region of the three-fold spike of the carnivore parvovirus capsid can determine host rangeJ Virol20169075376710.1128/JVI.02636-1526512077PMC4702700
48. 48. AllisonAB KohlerDJ OrtegaA HooverEA GroveDM et al Host-specific parvovirus evolution in nature is recapitulated by in vitro adaptation to different carnivore speciesPLoS Pathog201410e100447510.1371/journal.ppat.100447525375184PMC4223063
49. 49. CotmoreSF Agbandje-McKennaM CanutiM ChioriniJA Eis-HubingerA-M et al ICTV Virus taxonomy profile: parvoviridaeJ Gen Virol201910036736810.1099/jgv.0.00121230672729PMC6537627
50. 50. LuX KongN WangC LuJ LiW et al A novel parvovirus circulating in canine populations and sporadically detected in human oropharyngeal samplesMicrobiol Spectr202614e033272510.1128/spectrum.03327-2541660847PMC12955472
51. 51. RadfordAD SingletonDA JewellC AppletonC RowlingsonB et al Outbreak of severe vomiting in dogs associated with a canine enteric coronavirus, United Kingdom Emerg Infect Dis 20212751752810.3201/eid2702.20245233496240PMC7853541
52. 52. HochNC Host ADP-ribosylation and the SARS-CoV-2 macrodomainBiochem Soc Trans2021491711172110.1042/BST2020121234351418PMC8421052
53. 53. Loor-GilerA Castillo-ReyesS Santander-ParraS CamposM Mena-PérezR et al Molecular detection and quantification of canine parvovirus 2 using a fast and sensitive SYBR® green-based quantitative polymerase chain reaction assay in dogs affected with gastroenteritisVet World20242286229410.14202/vetworld.2024.2286-229439619927PMC11606284
54. 54. SabyrzhanT KumarM KydyrmanovA KassymbekovY KlivleyevaN et al Co-infection of canine parvovirus and circovirus in fatal gastroenteritis outbreak among service dogs in Kazakhstan, 2023Front Cell Infect Microbiol20231510.3389/fcimb.2025.1645697PMC1249780041059036
55. 55. HaoX LiY ChenH ChenB LiuR et al Canine circovirus suppresses the type i interferon response and protein expression but promotes CPV-2 replicationInt J Mol Sci202223638210.3390/ijms2312638235742826PMC9224199
56. 56. CaulEO AshleyCR DarvilleJM BridgerJC Group C rotavirus associated with fatal enteritis in a family outbreakJ Med Virol19903020120510.1002/jmv.18903003112341836
57. 57. LiL PesaventoPA LeuteneggerCM EstradaM CoffeyLL et al A novel bocavirus in canine liverVirol J2013105410.1186/1743-422X-10-5423402347PMC3577433
58. 58. BodnarL Di MartinoB Di ProfioF MelegariI LanaveG et al Detection and molecular characterization of sapoviruses in dogsInfect Genet Evol20163881210.1016/j.meegid.2015.11.03426658065PMC7106069
59. 59. CarmichaelLE SchlaferDH HashimotoA Minute virus of canines (MVC, canine parvovirus type-1): pathogenicity for pups and seroprevalence estimateJ Vet Diagn Invest1994616517410.1177/1040638794006002068068747
60. 60. MartonS Mihalov-KovácsE DóróR CsataT FehérE et al Canine rotavirus C strain detected in Hungary shows marked genotype diversityJ Gen Virol2015963059307110.1099/jgv.0.00023726297005
61. 61. TrovãoNS ShepherdFK HerzbergK JarvisMC LamHC et al Evolution of rotavirus c in humans and several domestic animal speciesZoonoses Public Health2019665465573084807610.1111/zph.12575PMC6629501
62. 62. OkaT WangQ KatayamaK SaifLJ Comprehensive review of human sapovirusesClin Microbiol Rev20152832532556722110.1128/CMR.00011-14PMC4284302
63. 63. WangQ AryalB PetznickT SaifLJ Porcine sapovirus: history, epidemiology, etiology and pathogenesis, and diagnosisVeterinary Virology of Domestic and Pet AnimalsChamSpringer Nature Switzerland2025120
64. 64. LiL PesaventoPA ShanT LeuteneggerCM WangC et al Viruses in diarrhoeic dogs include novel kobuviruses and sapovirusesJ Gen Virol2011922534254110.1099/vir.0.034611-021775584PMC3352364
65. 65. CaddySL New viruses associated with canine gastroenteritisVet J2018232576410.1016/j.tvjl.2017.12.00929428093PMC7110870
66. 66. MartellaV LanaveG Mihalov-KovácsE MartonS Varga-KuglerR et al Novel parvovirus related to primate bufaviruses in dogsEmerg Infect Dis2018241061106810.3201/eid2406.17196529774829PMC6004837
