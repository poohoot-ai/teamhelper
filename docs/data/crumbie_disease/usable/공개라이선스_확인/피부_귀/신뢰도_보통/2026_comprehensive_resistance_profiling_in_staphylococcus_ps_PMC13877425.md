---
title: "Comprehensive resistance profiling in Staphylococcus pseudintermedius from canine pyoderma: integrating whole genome and phenotypic data"
category: disease
species: dog
source_org: Frontiers in Veterinary Science
source_url: https://doi.org/10.3389/fvets.2026.2013649
license_note: CC BY 4.0
source_updated_on: 2026
review_status: source_verified
---

# Comprehensive resistance profiling in Staphylococcus pseudintermedius from canine pyoderma: integrating whole genome and phenotypic data

> 원문: [Frontiers in Veterinary Science](https://doi.org/10.3389/fvets.2026.2013649) (PMC13877425)
> 변경: XML 원문을 md로 변환(본문·표·그림 설명·참고문헌 보존). 원문 요약·재작성 없음.

## Abstract

Staphylococcus pseudintermedius is the leading cause of canine pyoderma, and methicillin-resistant (MRSP) and multidrug-resistant (MDR) strains pose a growing therapeutic and zoonotic concern. Genomic approaches increasingly complement phenotypic susceptibility testing, but genotype-phenotype concordance varies across antimicrobial classes and populations. This study evaluated the performance of genotypic antimicrobial resistance prediction against phenotypic susceptibility in 60 S. pseudintermedius isolates recovered from 58 dogs with pyoderma in Spain. Isolates were characterized by Oxford Nanopore whole-genome sequencing, and resistance genes and point mutations were identified using Solu (AMRFinderPlus). Minimum inhibitory concentrations were determined for 17 antimicrobials and interpreted using EUCAST epidemiological cut-off values (ECOFFs). The collection showed high genomic diversity, with no predominant sequence type, and 11.7% of isolates were MRSP. Sensitivity and specificity of genotypic prediction were generally high, exceeding 80% for most antimicrobials, but lower sensitivity was observed for trimethoprim, sulfamethoxazole, mupirocin, and fusidic acid, and lower specificity for penicillin. Targeted analysis of resistance-associated point mutations in DHFR, FolP, IleS, and FusA improved sensitivity for these antimicrobials, markedly so for sulfamethoxazole, mupirocin, and fusidic acid. After incorporating these additional determinants, most genotype-phenotype discordances were resolved, although a subset of phenotypically resistant isolates remained without an identifiable genetic basis, suggesting the involvement of yet uncharacterized resistance mechanisms. These findings support the use of genome-based resistance prediction as a promising screening tool for canine pyoderma management, while underscoring the continued need for combined genotypic-phenotypic testing and improved resistance gene databases for S. pseudintermedius.

## Introduction

Staphylococcus pseudintermedius is a commensal bacterium commonly found on canine skin and mucous membranes and is the main causative agent of pyoderma in dogs (1). This staphylococcal species is considered one of the most clinically relevant antimicrobial-resistant bacteria in the European Union in dogs and cats (2).

In this context, the emergence of multidrug-resistant (MDR) strains and especially methicillin-resistant S. pseudintermedius (MRSP), which are resistant to all β-lactam antibiotics, is a growing concern due to the limited therapeutic options available, as well as the potential zoonotic risk they pose to humans (3). A key strategy to mitigate antimicrobial resistance is the reduction and rational use of antibiotics in veterinary medicine (4, 5).

According to the International Society for Companion Animal Infectious Diseases (ISCAID), first-line antimicrobial agents for canine pyoderma (when systemic therapy is indicated) include amoxicillin-clavulanate, first-generation cephalosporins (cephalexin and cefadroxil), and clindamycin (or lincomycin if clindamycin is unavailable). Second-line options include third-generation cephalosporins (cefovecin and cefpodoxime), fluoroquinolones (enrofloxacin, marbofloxacin, orbifloxacin, pradofloxacin, and levofloxacin), tetracyclines (doxycycline and minocycline), and potentiated sulfonamides (e.g., trimethoprim-sulfamethoxazole) (6).

Rifampicin, aminoglycosides (amikacin and gentamicin), and chloramphenicol are categorized as reserved antimicrobials, which are recommended only for infections caused by MRSP-MDR strains. Importantly, linezolid and vancomycin are strongly discouraged, as they are not licensed for use in animals and are of critical importance in human medicine (6).

In addition to systemic therapy, mupirocin and fusidic acid may be used as topical anti-staphylococcal agents in canine pyoderma (6).

Alongside these challenges, advances in genomics have enabled the rapid identification of resistance genes and mutations in bacterial genomes. Consequently, genomic data are increasingly being used to infer phenotypic resistance in several bacterial species (7). Long-read sequencing technologies, such as Oxford Nanopore Technologies, facilitate the assembly of genomes and the characterization, location, and genomic context of virulence and resistance genes (8).

However, previous studies have assessed genotype-phenotype concordance in S. pseudintermedius using populations that differ from the one investigated here, including isolates from healthy dogs (8), exclusively MRSP from dogs with pyoderma (9), or isolates associated with a broader range of infections (10). In addition, discrepancies between genotypic data and phenotypic resistance have been reported for certain antimicrobial classes, including beta-lactams (7, 8, 10), tetracyclines (10), and aminoglycosides (7–10). Notably, none of these previous studies included methicillin-susceptible S. pseudintermedius (MSSP) isolates from dogs with pyoderma in their genotype-phenotype analyses.

The objective of this study was to evaluate the performance of genotypic data in predicting phenotypic antimicrobial resistance in a population of S. pseudintermedius from dogs with pyoderma, including both MSSP and MRSP.

## Materials and methods

### Samples

The present study was carried out on 63 cultures of S. pseudintermedius isolated from the skin of 58 dogs diagnosed with pyoderma from Spain. Skin swabs were collected aseptically from cutaneous lesions compatible with pyoderma (papules, pustules, epidermal collarettes, and suppurative draining tracts). Swabs of pure cultures were transported from Ojer Pharma (Pamplona, Spain) to the laboratory in Amies transport medium (which is a modified Stuart’s medium) and plated on Columbia blood agar.

### DNA extraction and sequencing

DNA was extracted with ZymoBIOMICS™ DNA Miniprep Kit (Zymo Research; Irvine, CA, USA). DNA quality and quantity were assessed with a NanoDrop 2000 Spectrophotometer and a Qubit™ dsDNA BR Assay Kit (Fisher Scientific SL; Madrid, Spain). The sequencing libraries were prepared from approximately 200 ng of DNA, which was subjected to transposase fragmentation using the Rapid Barcoding Kit 24 (SQK-RBK114.24; Oxford Nanopore Technologies, ONT, Oxford, UK). Up to 24 barcoded samples were loaded in a MinION FLO-MIN114 v10.4.1 flow cell (ONT) and sequenced for 24 h in a GridION under manufacturer conditions (ONT). The fast5 files were basecalled (sup model) and demultiplexed, and the adapters trimmed using Dorado (v0.7.2 and v0.8.0) (ONT). See Supplementary Table S1 for detailed technical information per isolate.

### Bioinformatic genome sequencing analysis

Genomes were de novo assembled using N1H-Assemblatron v2.1.1 (Nano1Health SL; Barcelona, Spain), discarding reads with a quality score <10 by Filtlong v0.2.1. Briefly, run summary statistics were obtained with NanoPlot (v1.42.0) (11). Flye (v2.9.3) (12) was used for de novo assembly. Autocycler (v0.8.0) (13) was additionally used for genomes that could not be closed and plasmid misassemblies generated by Flye. Contigs were polished with Medaka (v2.0.0) (ONT). Genome completeness and contamination were assessed with CheckM (v1.2.2) (14) and BUSCO (v5.7.0) (15). For genomes assembled with Flye, Circlator (v1.5.5) (16) was used to identify the origin (fixing the start with the dnaA gene, when possible) and the reverse complementary sequences. Genomes were annotated with Prokka (v1.14.6) (17). Sequence types (STs) were assigned with PubMLST (18), based on seven housekeeping genes (ack, cpn60, fdh, pta, purA, sar, and tuf), using the S. pseudintermedius multilocus sequence typing (MLST) database1, and novel alleles and/or STs were designated by the curator Vincent Perreten. Pairwise single nucleotide polymorphism (SNP) distances between the 63 genome assemblies were computed from a multiple sequence alignment using snp-sites and snp-dists, and isolates were grouped into genomic clusters by 20-SNP single-linkage clustering threshold, as implemented in the Solu platform (19).

Isolates obtained from the same dog were compared based on assembly characteristics (contig number and length, and plasmid presence) and genomic content (including antimicrobial resistance genes). When no relevant genomic differences were identified, only the isolate collected at the later date was included for subsequent analyses.

### Genotypic antimicrobial resistance

Genomes were analyzed with Solu (19) using AMRFinderPlus (v4.0.23) and its associated Reference Gene Catalog (v2025-07-16.1) (20) to determine the presence of antimicrobial resistance genes (ARGs) and point mutations, applying a threshold of identity and coverage ≥90%. Isolates were classified as MRSP based on the presence of mecA, independent of cefoxitin phenotype, and this classification was used consistently throughout the manuscript. MDR isolates were defined as those harboring resistance mechanisms for at least three different antimicrobial classes. For this classification, antimicrobial categories were defined as follows: beta-lactams (penicillin and cefoxitin) were considered as a single class, trimethoprim and sulfamethoxazole were categorized as folate pathway inhibitors (21), and aminoglycosides (gentamicin and kanamycin) were grouped as a separate category from streptomycin (22). Streptothricin and quaternary ammonium were excluded from the MDR classification to ensure consistency with the phenotypic results.

Regulatory genes identified by Solu (blaI, blaR1 for blaZ and mecI, mecR1 for mecA) were removed from the outputs for clarity, with blaPC1 being renamed to blaZ for consistency.

To determine whether multiple copies of the same gene within a genome represented true duplications or assembly artifacts, sequencing reads were mapped to the corresponding genome assemblies, and the resulting alignments were visually inspected using the Integrative Genomics Viewer (IGV; v2.19.7) (23).

For GyrA and GrlA, all amino acid sequences were aligned using MEGA (v12.1.2) (24) and screened for substitutions beyond the quinolone-resistance determining region (QRDR). The corresponding sequence of S. pseudintermedius Dog029_1 (GenBank accession no. CP120150.1) was used as reference.

Tn5405-like element was predicted with MobileElementFinder (v1.1.2) (25) and confirmed with BLAST+ (v2.17.0+) (26), using a S. pseudintermedius-specific Tn5405 sequence (GenBank accession no. JF909978.1) as reference (27).

### Antimicrobial susceptibility testing

Minimum inhibitory concentration (MIC) assays were carried out for 17 antimicrobial compounds, using Sensititre® EUST2 plates (Fisher Scientific SL; Madrid, Spain) (Supplementary Table S2), following the recommendations of EUCAST and the International Standards Organization (ISO 20776-1:2019) (28). Briefly, for each isolate 0.5 McFarland standards were prepared in demineralized water and diluted in cation-adjusted Mueller-Hinton broth to obtain a final inoculum of 5 × 105 colony-forming units (CFU)/mL. Thereafter, 100 μL was inoculated in each well; the plate was sealed and incubated at 37 °C overnight. For each inoculum, a 50 μL loop was plated on blood agar medium to ensure the purity of the inoculum, and serial dilutions followed by CFU counts were performed to check that the correct density was used. The quality control strain Staphylococcus aureus ATCC 29213 was included to verify that MIC values fell within acceptable two-fold dilution limits.

MIC values were interpreted according to EUCAST species-specific epidemiological cut-off values (ECOFFs) for S. pseudintermedius2 when available: penicillin, ≤0.03 mg/L; erythromycin, ≤0.5 mg/L; clindamycin, ≤0.25 mg/L; tetracycline, ≤1 mg/L; sulfamethoxazole, ≤32 mg/L; and gentamicin, ≤0.25 mg/L. In the absence of established ECOFFs for this species, the corresponding values defined for S. aureus were applied: cefoxitin, ≤4 mg/L; trimethoprim, ≤2 mg/L; kanamycin, ≤8 mg/L; streptomycin, ≤16 mg/L; chloramphenicol, ≤16 mg/L; rifampicin, ≤0.03 mg/L; vancomycin, ≤2 mg/L; linezolid, ≤4 mg/L; mupirocin, ≤1 mg/L; and fusidic acid, ≤0.5 mg/L. For ciprofloxacin, the enrofloxacin ECOFF for S. pseudintermedius was used (≤0.5 mg/L). ECOFFs are used to define isolates as wild-type (no acquired phenotypically detectable resistance mechanism) or non-wild-type (29); however, for clarity, wild-type and non-wild-type isolates are hereafter referred to as susceptible and resistant, respectively. For penicillin, gentamicin, and sulfamethoxazole, the ECOFFs (≤0.03, ≤0.25, and ≤32 mg/L, respectively) were below the lower limit of the MIC dilution range (0.06, 0.5, and 64 mg/L, respectively). Therefore, isolates with MIC values below the lowest concentration tested (<0.06, <0.5, and <64, respectively) were classified as non-resistant.

MDR isolates were defined as those exhibiting phenotypic resistance to at least three antimicrobials from different classes, using the same antimicrobial grouping criteria described above.

### Assessment of concordance between genotypic and phenotypic antimicrobial resistance

To assess resistance genotype-phenotype concordance, the resistance phenotypes based on MIC assays were compared with the genotypes identified by the presence of resistance genes and resistance-associated mutations. Sensitivity and specificity were calculated using Python (v3.14.5) and the statsmodels library (v0.14.6) (30), and results were reported with 95% confidence intervals (CIs), calculated using the Wilson method. Sensitivity was defined as the proportion of phenotypically resistant isolates correctly identified by genotypic prediction (true positives), whereas specificity was the proportion of phenotypically susceptible isolates correctly identified (true negatives). Discordant results were further classified as major errors (phenotypic susceptibility despite the presence of a resistance determinant) or very major errors (phenotypic resistance without an identifiable genetic determinant), following the standard EUCAST terminology (31, 32).

When the sensitivity of genomic prediction for a given antibiotic was ≤50%, genomic sequences were further examined for the presence of point mutations potentially associated with antimicrobial resistance. Analysis of amino acid changes was conducted using MEGA (v12.1.2) (24) and the corresponding sequence of S. pseudintermedius Dog029_1 (GenBank accession no. CP120150.1) was used as reference. For proteins with previously characterized resistance-associated substitutions in S. aureus, sequences were additionally aligned against the corresponding sequence of S. aureus NCTC 8325 (GenBank accession no. CP000253.1). Read-level support for these amino acid changes was assessed by aligning the raw Nanopore reads against the Bakta-annotated (v1.11.3) (33) genome assembly of each isolate with minimap2 (v2.27) (34), and extracting per-site nucleotide read counts with SAMtools (v1.21) (35) using a custom Python (v3.14.5) script (Supplementary Table S3).

No further genomic analysis was performed for antimicrobials to which isolates were phenotypically susceptible and for which no resistance genes or point mutations were detected by Solu.

An exception was made for linezolid, for which previously reported resistance-associated variants were manually inspected, as these markers were not comprehensively represented for S. pseudintermedius in the AMRFinderPlus Reference Gene Catalog.

## Results

Sixty-three S. pseudintermedius isolates recovered from the skin of 58 dogs diagnosed with pyoderma were nanopore sequenced and genomes de novo assembled. Two isolates were obtained from each of five dogs (SP342/SP344, SP358/SP359, SP362/SP363, SP385/SP386, and SP384/SP393). Following genomic comparison, SP344, SP359, and SP363 were excluded from subsequent analyses because no relevant genomic differences were identified between them and their corresponding isolates from the same dog. The most relevant genomic data for the 60 S. pseudintermedius isolates included in subsequent analyses are summarized in Table 1.

**Table 1 Results of nanopore sequencing and de novo assembly of the 60 Staphylococcus pseudintermedius isolates, including the following parameters: isolate, genome size, multilocus sequence types (MLST), methicillin-resistant S. pseudintermedius (MRSP), number of antimicrobial resistance genes (ARGs) identified, and multidrug-resistant (MDR) genotype.**
| Isolate | Genome size (bp) | MLST | MRSP | ARGs | MDR genotype |
| --- | --- | --- | --- | --- | --- |
| SP327 | 2,725,274 | 3175 | Yes | 9 | Yes |
| SP334 | 2,723,347 | 1095 | Yes | 11 | Yes |
| SP339 | 2,781,645 | 71 | Yes | 10 | Yes |
| SP340 | 2,646,739 | 258 | Yes | 10 | Yes |
| SP366 | 2,645,966 | 311 | Yes | 12 | Yes |
| SP384 | 2,729,885 | 551 | Yes | 12 | Yes |
| SP392 | 2,732,763 | 551 | Yes | 12 | Yes |
| SP330 | 2,604,050 | 659 | No | 3 | Yes |
| SP331 | 2,618,944 | 3176 | No | 7 | Yes |
| SP333 | 2,676,576 | 3207 | No | 6 | Yes |
| SP336 | 2,584,696 | 3208 | No | 3 | Yes |
| SP348 | 2,683,086 | 3180 | No | 3 | Yes |
| SP352 | 2,599,084 | 3186 | No | 8 | Yes |
| SP354 | 2,576,951 | 3210 | No | 6 | Yes |
| SP367 | 2,562,035 | 3193 | No | 5 | Yes |
| SP328 | 2,599,989 | 3206 | No | 1 | No |
| SP329 | 2,565,336 | 455 | No | 0 | No |
| SP332 | 2,539,712 | 610 | No | 1 | No |
| SP335 | 2,541,847 | 3177 | No | 0 | No |
| SP337 | 2,571,095 | 3178 | No | 1 | No |
| SP338 | 2,537,786 | 3179 | No | 1 | No |
| SP341 | 2,664,186 | 3180 | No | 2 | No |
| SP342 | 2,642,731 | 264 | No | 2 | No |
| SP343 | 2,553,139 | 3181 | No | 0 | No |
| SP345 | 2,548,150 | 3182 | No | 2 | No |
| SP346 | 2,609,576 | 3183 | No | 2 | No |
| SP347 | 2,595,110 | 1079 | No | 1 | No |
| SP349 | 2,629,547 | 3184 | No | 2 | No |
| SP350 | 2,614,149 | 3209 | No | 1 | No |
| SP351 | 2,681,753 | 3185 | No | 3 | No |
| SP353 | 2,568,110 | 3187 | No | 1 | No |
| SP355 | 2,506,977 | 3188 | No | 0 | No |
| SP356 | 2,506,977 | 3188 | No | 0 | No |
| SP357 | 2,711,803 | 3189 | No | 0 | No |
| SP358 | 2,534,008 | 3190 | No | 2 | No |
| SP360 | 2,540,965 | 3191 | No | 0 | No |
| SP361 | 2,537,796 | 3211 | No | 1 | No |
| SP362 | 2,592,835 | 1248 | No | 0 | No |
| SP364 | 2,540,934 | 3192 | No | 0 | No |
| SP368 | 2,558,245 | 3194 | No | 2 | No |
| SP369 | 2,530,300 | 3195 | No | 0 | No |
| SP371 | 2,547,885 | 662 | No | 1 | No |
| SP372 | 2,601,631 | 3196 | No | 1 | No |
| SP373 | 2,688,669 | 3197 | No | 2 | No |
| SP375 | 2,525,940 | 3195 | No | 0 | No |
| SP376 | 2,575,051 | 3198 | No | 0 | No |
| SP377 | 2,541,088 | 662 | No | 1 | No |
| SP378 | 2,572,387 | 3212 | No | 1 | No |
| SP379 | 2,619,549 | 3199 | No | 2 | No |
| SP380 | 2,702,119 | 3180 | No | 2 | No |
| SP381 | 2,510,563 | 747 | No | 1 | No |
| SP382 | 2,537,985 | 592 | No | 0 | No |
| SP383 | 2,571,981 | 3200 | No | 1 | No |
| SP385 | 2,528,768 | 3201 | No | 0 | No |
| SP386 | 2,571,011 | 3201 | No | 0 | No |
| SP387 | 2,526,308 | 3192 | No | 0 | No |
| SP388 | 2,526,310 | 3192 | No | 0 | No |
| SP390 | 2,559,347 | 3213 | No | 0 | No |
| SP391 | 2,535,417 | 3302 | No | 1 | No |
| SP393 | 2,559,347 | 3213 | No | 0 | No |

Considering all 60 isolates together, the average genome size of S. pseudintermedius was 2.6 Mbp. Sixteen isolates were assigned to 14 previously described STs and 44 isolates were assigned to 36 new STs. Although some STs were detected more than once, none predominated among the isolates. Notably, SP339 was assigned to ST71, and SP340 to ST258, two sequence types associated with the most prevalent clonal complexes (CCs) reported in Europe; and SP384 and SP392 corresponded to ST551, considered an emerging lineage across multiple continents (36). Within the S. pseudintermedius population isolated herein, 11.7% (7/60) were MRSP.

The isolates in this study exhibited high genetic diversity, since 52 out of the 60 isolates did not cluster with any other isolate based on SNPs (Supplementary Table S5). The remaining 8 isolates grouped in four different clusters with two isolates per cluster (SP355/SP356, SP385/SP386, SP387/SP388, SP390/SP393), indicating the absence of large clonal clusters within this collection. In one of these clusters, both isolates (SP385 and SP386) originated from the same dog but were collected at different time points, and both were included because SP386 harbored a plasmid not detected in SP385. The remaining three clusters comprised isolates obtained from different dogs. Additionally, two isolates recovered from the same dog (SP384 and SP393) were not grouped within the same SNP cluster.

Among the 60 isolates, 31.7% (19/60) did not harbor any genotypic resistance, 33.3% (20/60) showed a single resistance gene or mutation, and 35.0% (21/60) harbored more than one resistance mechanism. A total of 15 ARGs in addition to two resistance-associated mutations were identified among the isolates (Figure 1). The most common resistance genes identified were blaZ and tet(M) (65.0% and 36.7%, respectively, corresponding to 39 blaZ genes found in 34 isolates and 22 tet(M) genes found in 21 isolates).

> Figure 1: Distribution of antimicrobial resistance genes (ARGs) and resistance-associated mutations among the 60 Staphylococcus pseudintermedius isolates, colored by antimicrobial class, except for erythromycin and clindamycin, which share a single color because the erm(B) gene confers resistance to both antimicrobials. Isolates with two confirmed copies of the same gene are marked with “×2” (see Materials and methods for verification of gene duplication). The bottom row indicates the prevalence (%) of each gene or mutation in this collection, calculated by counting multiple gene copies.

An MDR genomic profile was observed in 25.0% (15/60) of the isolates, with seven of them harboring the mecA gene. Sixteen distinct resistance gene combinations were detected among the 60 S. pseudintermedius isolates. The genotypic resistance profiles were highly diverse. The most frequent resistance gene combination comprised blaZ and tet(M), and was identified in four isolates. Among the other combinations, only two occurred in more than one isolate, and both corresponded to MDR genotypes: blaZ, erm(B), aph(3′)-IIIa, ant(6)-Ia, sat4, and catA (present in SP333 and SP354); blaZ, mecA, erm(B), tet(M), tet(K), dfrG, aac(6′)-Ie/aph(2″)-Ia, aph(3′)-IIIa, ant(6)-Ia, and sat4, together with mutations in gyrA and grlA (present in SP384 and SP392).

Regarding the phenotypic resistance profile, among the 60 isolates, 33.3% (20/60) were pan-susceptible, 28.3% (17/60) were resistant to a single antimicrobial, and 38.3% (23/60) exhibited resistance to more than one antimicrobial. The distribution of phenotypic resistance in this collection of isolates is shown in Table 2. See Supplementary Table S2 for isolate-level details.

**Table 2 Phenotypic resistance prevalence determined by minimum inhibitory concentration (MIC) testing for 17 antimicrobials across 60 Staphylococcus pseudintermedius isolates, expressed as n (%).**
| Antimicrobial | n (%) |
| --- | --- |
| Penicillin | 16 (26.7) |
| Cefoxitin | 2 (3.3) |
| Erythromycin | 13 (21.7) |
| Clindamycin | 10 (16.7) |
| Ciprofloxacin | 7 (11.7) |
| Tetracycline | 24 (40.0) |
| Trimethoprim | 16 (26.7) |
| Sulfamethoxazole | 12 (20.0) |
| Gentamicin | 7 (11.7) |
| Kanamycin | 11 (18.3) |
| Streptomycin | 12 (20.0) |
| Chloramphenicol | 5 (8.3) |
| Rifampicin | 0 (0.0) |
| Vancomycin | 0 (0.0) |
| Linezolid | 0 (0.0) |
| Mupirocin | 2 (3.3) |
| Fusidic acid | 1 (1.7) |

Phenotypic resistance profiles were likewise highly diverse. An MDR profile was described in 23.3% (14/60) of the isolates. The MDR profiles were largely unique, with only one resistance combination observed in more than one isolate. This combination, resistance to penicillin, erythromycin, clindamycin, ciprofloxacin, tetracycline, gentamicin, kanamycin, streptomycin, trimethoprim, and sulfamethoxazole, was detected in isolates SP384 and SP392, both of which belonged to ST551.

The results of the concordance assessment between genotypic and phenotypic antimicrobial resistance are shown in Table 3.

**Table 3 Evaluation of genotypic prediction of phenotypic resistance to 17 antimicrobials in 60 Staphylococcus pseudintermedius isolates using sensitivity and specificity.**
| Antimicrobial | Analysis approach | Phen S | Phen R | Sensitivity (%) | Specificity (%) |  |  |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Gen R | Gen S | Gen R | Gen S | (95% CI) | (95% CI) |  |  |
| Penicillin | Database | 19 | 25 | 15 | 1 | 93.75 | 56.82 |
| (71.67–98.89) | (42.22–70.32) |  |  |  |  |  |  |
| Cefoxitin | Database | 5 | 53 | 2 | 0 | 100.00 | 91.38 |
| (34.24–100.00) | (81.36–96.26) |  |  |  |  |  |  |
| Erythromycin | Database | 0 | 47 | 11 | 2 | 84.62 | 100.00 |
| (57.77–95.67) | (92.44–100.00) |  |  |  |  |  |  |
| Clindamycin | Database | 2 | 48 | 9 | 1 | 90.00 | 96.00 |
| (59.58–98.21) | (86.54–99.00) |  |  |  |  |  |  |
| Ciprofloxacin | Database | 1 | 52 | 7 | 0 | 100.00 | 98.11 |
| (64.57–100.00) | (90.06–99.67) |  |  |  |  |  |  |
| Tetracycline | Database | 1 | 35 | 20 | 4 | 83.33 | 97.22 |
| (64.15–93.32) | (85.83–99.51) |  |  |  |  |  |  |
| Trimethoprim | Database | 0 | 44 | 8 | 8 | 50.00 | 100.00 |
| (28.00–72.00) | (91.97–100.00) |  |  |  |  |  |  |
| Targeted | 0 | 44 | 9 | 7 | 56.25 | 100.00 |  |
| (33.18–76.90) | (91.97–100.00) |  |  |  |  |  |  |
| Sulfamethoxazole | Database | 0 | 48 | 0 | 12 | 0.00 | 100.00 |
| (0.00–24.25) | (92.59–100.00) |  |  |  |  |  |  |
| Targeted | 6 | 42 | 12 | 0 | 100.00 | 87.50 |  |
| (75.75–100.00) | (75.30–94.14) |  |  |  |  |  |  |
| Gentamicin | Database | 0 | 53 | 7 | 0 | 100.00 | 100.00 |
| (64.57–100.00) | (93.24–100.00) |  |  |  |  |  |  |
| Kanamycin | Database | 2 | 47 | 11 | 0 | 100.00 | 95.92 |
| (74.12–100.00) | (86.29–98.87) |  |  |  |  |  |  |
| Streptomycin | Database | 0 | 48 | 12 | 0 | 100.00 | 100.00 |
| (75.75–100.00) | (92.59–100.00) |  |  |  |  |  |  |
| Chloramphenicol | Database | 1 | 54 | 4 | 1 | 80.00 | 98.18 |
| (37.55–96.38) | (90.39–99.68) |  |  |  |  |  |  |
| Rifampicin | Database | 0 | 60 | 0 | 0 | n/a | 100.00 |
| (93.98–100.00) |  |  |  |  |  |  |  |
| Vancomycin | Database | 0 | 60 | 0 | 0 | n/a | 100.00 |
| (93.98–100.00) |  |  |  |  |  |  |  |
| Linezolid | Database | 0 | 60 | 0 | 0 | n/a | 100.00 |
| (93.98–100.00) |  |  |  |  |  |  |  |
| Mupirocin | Database | 0 | 58 | 1 | 1 | 50.00 | 100.00 |
| (9.45–90.55) | (93.79–100.00) |  |  |  |  |  |  |
| Targeted | 0 | 58 | 2 | 0 | 100.00 | 100.00 |  |
| (34.24–100.00) | (93.79–100.00) |  |  |  |  |  |  |
| Fusidic acid | Database | 0 | 59 | 0 | 1 | 0.00 | 100.00 |
| (0.00–79.35) | (93.89–100.00) |  |  |  |  |  |  |
| Targeted | 0 | 59 | 1 | 0 | 100.00 | 100.00 |  |
| (20.65–100.00) | (93.89–100.00) |  |  |  |  |  |  |

In general, sensitivity and specificity were high for most antimicrobials tested, with a few exceptions. Sensitivity was ≥90% for penicillin, cefoxitin, clindamycin, ciprofloxacin, gentamicin, kanamycin, and streptomycin, and ranged from 80% to <90% for erythromycin, tetracycline, and chloramphenicol. Trimethoprim and mupirocin showed sensitivity of 50% (95% CI: 28.00–72.00% and 9.45–90.55%, respectively). Since no resistance mechanisms were detected for sulfamethoxazole and fusidic acid despite the presence of phenotypic resistance in some of the isolates, sensitivity for these antimicrobials was 0% (95% CI: 0–24.25% and 0–79.35%, respectively). Sensitivity could not be determined for rifampicin, vancomycin, and linezolid, as no phenotypic resistance to these antimicrobials was observed. Specificity was >90% for all antimicrobials tested, except for penicillin, for which it was 56.82% (95% CI: 42.22–70.32%).

After targeted analysis of resistance-associated point mutations, sensitivity improved for trimethoprim, from 50% to 56.25% (95% CI: 33.18–76.90%); sulfamethoxazole, from 0% to 100% (95% CI: 75.75–100%); mupirocin, from 50% to 100% (95% CI: 34.24–100%); and fusidic acid, from 0% to 100% (95% CI: 20.65–100%). Specificity remained 100% for trimethoprim (95% CI: 91.97–100%), mupirocin (93.79–100%), and fusidic acid (93.89–100%), but decreased for sulfamethoxazole, from 100% (92.59–100%) to 87.50% (95% CI: 75.30–94.14%).

The distribution of concordant and discordant results across individual isolates, both for the original database-based prediction and after targeted analysis, is shown in Figure 2. To assess whether these discordances reflected biological mechanisms rather than cut-off placement or the inherent ±1 dilution variability of MIC testing, the MIC distribution for each antimicrobial was examined, stratified by presence or absence of the corresponding resistance determinant(s) (Supplementary Figure S1).

> Figure 2: Genotype-phenotype concordance for 17 antimicrobials across 60 Staphylococcus pseudintermedius isolates from the original database-based prediction (A) and following targeted analysis of resistance-associated point mutations (B). Each cell represents the concordance category assigned to a given isolate-antimicrobial combination: Concordant resistance, concordant susceptibility, major error, or very major error (see Materials and methods for classification criteria).

Overall, after targeted analysis, the major error rate was 4.2% (37/882 susceptible isolate-antimicrobial combinations), and the very major error rate was 11.6% (16/138 resistant isolate-antimicrobial combinations) (Table 3).

### Beta-lactam resistance

MIC values were evaluated for penicillin and cefoxitin, and resistance was observed in 16 and 2 isolates, respectively (Supplementary Table S2). Solu identified two genes associated with resistance to these antibiotics, blaZ and mecA. Seven of the 16 penicillin-resistant isolates harbored both blaZ and mecA, and another eight carried blaZ only. However, isolate SP364 did not carry penicillin resistance-associated genes despite its phenotypic resistance. In contrast, 19 additional isolates contained the complete and full-length bla operon, including blaZ, blaR1, and blaI, but were phenotypically susceptible to penicillin (MIC ≤0.06 mg/L). Penicillin MICs among the five isolates carrying two blaZ copies on the same chromosomal contig (SP340, SP341, SP368, SP379, and SP380) spanned the full tested range (≤0.06 to >1 mg/L), suggesting no apparent relationship between blaZ copy number and penicillin MIC. The mecA gene was identified in both isolates showing phenotypic resistance to cefoxitin, SP334 and SP340. However, mecA was also present in five cefoxitin-susceptible isolates.

### Erythromycin and clindamycin resistance

Phenotypic co-resistance to erythromycin and clindamycin was observed in nine isolates, whereas four isolates were resistant only to erythromycin, and one to clindamycin (Supplementary Table S2). All the isolates resistant to both erythromycin and clindamycin harbored the erm(B) gene, which was also detected in two of the other four erythromycin-resistant isolates (SP327 and SP352). In contrast, no gene conferring resistance to erythromycin or clindamycin was identified in the remaining two erythromycin-resistant isolates (SP329 and SP364) or in the clindamycin-resistant isolate (SP367).

### Fluoroquinolone resistance

Seven isolates exhibited resistance to ciprofloxacin (Supplementary Table S2). Mutations in the QRDR of gyrA and grlA genes, encoding DNA gyrase subunit A (GyrA) and DNA topoisomerase IV subunit A (GrlA) proteins, respectively, have previously been related to fluoroquinolone resistance (27, 37). C251T (serine-to-leucine at position 84, S84L) in gyrA (Supplementary Table S6) and G239T (serine-to-isoleucine at position 80, S80I) in grlA (Supplementary Table S7) were present in seven ciprofloxacin-resistant isolates of this collection. In contrast, one ciprofloxacin-susceptible isolate (SP330) carried the gyrA C251T mutation but lacked the grlA G239T. Extra amino acid changes outside the QRDR were present in some ciprofloxacin-resistant isolates, including threonine-to-alanine at position 678 (T678A) and glutamate-to-lysine at position 714 (E714K) in GyrA (SP339), and arginine-to-cysteine at position 163 (R163C) and glutamate-to-lysine at position 821 (E821K) in GyrA, together with glycine-to-serine at position 621 (G621S) in GrlA (SP367). Additionally, the ciprofloxacin-susceptible isolate SP330 harbored a valine-to-isoleucine substitution at position 763 (V763I) in GrlA.

### Tetracycline resistance

Phenotypic resistance to tetracycline was observed in 24 isolates (Supplementary Table S2). Among these, 18 harbored tet(M), and two carried tet(M) in combination with tet(K). The remaining four tetracycline-resistant isolates (SP329, SP348, SP390, and SP393) did not carry any known tetracycline resistance genes. Moreover, tet(M) was found full-length and intact in one tetracycline-susceptible isolate (SP391).

### Trimethoprim resistance

Genotypic prediction of trimethoprim resistance initially showed limited sensitivity. A total of 16 isolates were phenotypically resistant to trimethoprim (Supplementary Table S2), but the acquired dfrG gene was found in eight of them. Another isolate (SP373) bore a point mutation in the dfrB gene, resulting in a phenylalanine-to-tyrosine substitution at position 100 (F100Y) in the dihydrofolate reductase (DHFR) (Supplementary Table S8). This amino acid change is equivalent to the F98Y/F99Y substitution previously reported in S. aureus and associated with trimethoprim resistance (38, 39). In contrast, the remaining seven isolates classified as phenotypically trimethoprim-resistant did not harbor any known related resistance mechanisms, such as acquired dfrG, dfrA, or dfrK genes, or mutations in dfrB (40). In addition to F100Y, a leucine-to-isoleucine substitution at position 21 (L21I) was identified in the same isolate (SP373). Mutations affecting the same residue (L20V/L21V) have previously been reported in combination with F98Y/F99Y mutations (38, 39), and were suggested to contribute additively to trimethoprim resistance (39). However, the role of the L21I substitution remained unknown.

### Sulfamethoxazole resistance

Lack of correlation was observed for sulfamethoxazole in the initial analysis. Twelve isolates showed phenotypic resistance (Supplementary Table S2), although no known resistance genes were identified using Solu. Subsequent analysis revealed a four-amino-acid insertion of EEVT (glutamate-glutamate-valine-threonine) following residue T59 in dihydropteroate synthase (FolP) in all 12 resistant isolates (Supplementary Table S9). However, this insertion was also observed in FolP sequences from six out of 48 sulfamethoxazole-susceptible isolates.

### Aminoglycoside resistance

Aminoglycosides tested included gentamicin, kanamycin, and streptomycin, and resistance was observed in 7, 11, and 12 isolates, respectively (Supplementary Table S2). All isolates resistant to gentamicin harbored the aac(6′)-Ie/aph(2″)-Ia gene. Similarly, ant(6)-Ia was found in all but one of the streptomycin-resistant isolates. The remaining isolate (SP367) carried the str gene, which was located on a plasmid (Supplementary Table S4). The aac(6′)-Ie/aph(2″)-Ia and/or aph(3′)-IIIa genes were identified in all kanamycin-resistant isolates. In contrast, two kanamycin-susceptible isolates harbored ARGs, one of them aph(3′)-IIIa (SP331), and the other one aadD1 (SP348).

### Phenicol resistance

Phenotypic resistance to chloramphenicol was observed in five isolates (Supplementary Table S2). The catA gene was detected in four of them. In addition to cat genes, fexA and cfr are also known to confer resistance to phenicols in staphylococci (41). However, neither of these genes was detected in the remaining chloramphenicol-resistant isolate (SP378). In contrast, catA was found full-length and intact in one chloramphenicol-susceptible isolate (SP354).

### Rifampicin resistance

No rifampicin-resistant phenotypic profile was found (Supplementary Table S2). Mutations in the coding region of the rpoB gene have been described as the genetic basis of rifampicin resistance (42, 43). In agreement with the phenotypic results, none of the rpoB mutations currently described to confer rifampicin resistance in S. pseudintermedius were detected among the isolates.

### Vancomycin resistance

All isolates were susceptible to vancomycin (Supplementary Table S2). Accordingly, neither vanA nor any other van determinants conferring resistance to vancomycin (44) were detected in any of the genomes.

### Linezolid resistance

None of the isolates were resistant to linezolid (Supplementary Table S2). Linezolid resistance mediated by cfr genes, optrA and poxtA, mutations in the 23S ribosomal RNA, and mutations in the rplC, rplD, and rplV genes have been reported in S. aureus (45). In accordance with the phenotypic results, no known genetic determinants associated with linezolid resistance were identified in this collection.

### Mupirocin resistance

Two isolates exhibited phenotypic resistance to mupirocin (Supplementary Table S2). SP348 harbored the gene mupA (also known as ileS2). In the remaining mupirocin-resistant isolate SP327, targeted analysis for point mutations in the ileS gene identified a histidine-to-glutamine substitution at position 67 (H67Q) in the isoleucyl-tRNA synthetase (IleS) (Supplementary Table S10). The same mutation has previously been associated with mupirocin resistance in S. aureus (46). An additional proline-to-serine substitution at position 606 (P606S) was identified in the same isolate; however, no association between this substitution and mupirocin resistance has been reported to date.

### Fusidic acid resistance

Phenotypic resistance to fusidic acid was observed only in isolate SP327 (Supplementary Table S2), although it did not harbor any known resistance mechanisms according to Solu. Targeted analysis of the fusA gene, which encodes elongation factor G (EF-G), revealed a histidine-to-tyrosine substitution at position 457 (H457Y) in FusA in the resistant isolate (Supplementary Table S11). This mutation is consistent with that previously described in S. aureus (47, 48). In addition to the resistance-associated H457Y substitution, the same isolate carried a threonine-to-alanine substitution at position 260 (T260A) in FusA, which has not been previously linked to fusidic acid resistance.

### Genes not tested phenotypically

As shown in Figure 1, a total of 11 isolates harbored the gene sat4, which encodes a streptothricin acetyltransferase. In all cases, sat4 co-occurred with ant(6)-Ia and aph(3′)-IIIa. However, the genotype-phenotype concordance was not assessed, since streptothricin was not tested phenotypically. Because MICs for quaternary ammonium compounds were not determined, no concordance analysis was performed for qacG. This gene, which was located on a plasmid, was identified in isolates SP340, SP349, and SP351 (Supplementary Table S4).

### Tn5405-like element

Despite the high diversity of genotypic resistance profiles, the genes aph(3′)-IIIa, ant(6)-Ia, sat4, and erm(B) co-occurred in 11 isolates (seven MRSP and four MSSP). The genomic location of these genes was confirmed by aligning the Prokka-predicted gene sequences against each isolate’s own long-read assembly. In all 11 isolates carrying the cluster, the four genes were located on a single contig within a 6–7 kb region, which fell entirely within the region matched by BLASTn against the erm(B)-Tn5405-like reference sequence JF909978.1 (7–9 kb; 95.8–100% identity; 82.8–100% coverage). See Supplementary Tables S12 and S13 for more details. Among the seven MRSP isolates carrying the cluster, dfrG was tightly linked (2.8 kb from the cluster) in four (SP334, SP339, SP384, and SP392), but located elsewhere on the chromosome in two (SP340, ~659 kb away; SP366, ~1.68 Mb away); in isolate SP327 linkage could not be determined because dfrG and the erm(B)-Tn5405-like cluster fell on two separate, non-circularized chromosomal contigs. Of the five isolates additionally carrying catA (SP331, SP333, SP352, SP354, and SP366), the gene was consistently located 3.4 kb from the cluster.

## Discussion

This study provides a comprehensive assessment of the concordance between genotypic predictions and phenotypic antimicrobial resistances in 60 S. pseudintermedius isolates obtained from dogs with pyoderma.

Staphylococcus pseudintermedius is the predominant bacterial agent of canine pyoderma (49). The emergence of MRSP strains (1), together with their frequent association with MDR (50, 51), represents a major therapeutic challenge.

In general, this isolate collection showed high genomic diversity, with no predominant ST. Although the most prevalent and emerging MRSP clones in Europe, ST71, ST258, and ST551 (36), were identified herein, most isolates belonged to new STs, suggesting that canine pyoderma can be caused by a wide variety of S. pseudintermedius lineages.

The proportion of MRSP in canine S. pseudintermedius isolates observed in the current study (11.7%) was among the lowest values documented across Europe. Previous studies in dogs with a range of clinical conditions have reported MRSP proportions ranging from 7.1–12.2% in Germany (52–54), 16.9% in France (55), 18.0–33.0% in Italy (56–58), 19.3% in Hungary (59), 21.0% in the United Kingdom (60), 27.4% in Serbia (61), 28.0% in Spain (62), 29.0% in Bosnia and Herzegovina (63), and 29.4% in Lithuania (64). A markedly higher percentage (66.6%) was reported in S. pseudintermedius from dogs with pyoderma from Spain, Italy, and Argentina (65). It should be noted that, to facilitate comparison across studies, canine-specific MRSP proportions were calculated from the data provided in the original publications when they were not explicitly reported. The differences among studies likely reflect variability in the proportion of MRSP among clinical isolates across geographic regions and clinical settings (66). Importantly, despite the relatively low proportion of MRSP observed, all MRSP isolates exhibited an MDR phenotype, consistent with previous reports in which all MRSP isolates were also MDR (67). Moreover, MDR was also detected in MSSP isolates (7/53, 13.2%), supporting previous observations that MDR is not restricted to MRSP strains and may also occur in MSSP isolates (68).

The confirmed physical clustering of aph(3′)-IIIa, ant(6)-Ia, sat4, and erm(B) within a single genomic region in 11 isolates is consistent with the Tn5405-like elements previously described in S. pseudintermedius, in which erm(B) is linked to the aph(3′)-IIIa–sat4–ant(6)-Ia resistance gene cluster (27, 50, 51, 69). Consistent with previous reports (50), the presence of dfrG and catA was variable.

Overall, after resolving the genotype-phenotype discrepancies identified during the initial analysis, a high level of agreement was observed for most antibiotics. Several resistant isolates lacked known resistance determinants in routine database screening. Further investigation identified additional variants in DHFR, FolP, IleS, and FusA, highlighting the value of targeted analyses for improving resistance prediction.

All mecA-positive isolates also carried blaZ and were resistant to penicillin. The discordance observed for cefoxitin was not unexpected, as oxacillin is better than cefoxitin for the detection of mecA-mediated beta-lactam resistance in S. pseudintermedius (70). As previously reported (7, 8), the presence of blaZ did not fully account for the penicillin resistance phenotypes, since this gene was present in 93.8% (15/16) of the penicillin-resistant isolates but also in 43.2% (19/44) of the susceptible ones. Nevertheless, the presence of blaZ in phenotypically penicillin-susceptible isolates may partly reflect a methodological limitation of the MIC panel, as the ECOFF for penicillin (≤ 0.03 mg/L) was below the lowest concentration tested (0.06 mg/L), limiting precise categorization of isolates with MICs below the lower limit of the dilution range. Only one phenotypically penicillin-resistant isolate remained unexplained, as neither blaZ nor mecA was detected in its genome.

Isolates SP327 and SP352 exhibited phenotypic resistance to erythromycin but were susceptible to clindamycin. Since erm(B) can be constitutively or inducibly expressed in S. pseudintermedius (51, 71), inducible clindamycin resistance in these isolates remains a plausible explanation, although this was not assessed in the present study. In contrast, all the other isolates that harbored the erm(B) gene were resistant to both erythromycin and clindamycin. Given that clindamycin is one of the first-line antimicrobial agents prescribed for canine pyoderma, further experiments with double-disk diffusion testing for both antibiotics should be performed to confirm clindamycin resistance. However, genotype-phenotype discrepancies persisted in two erythromycin- and one clindamycin-resistant isolate, which lacked known resistance determinants, suggesting involvement of yet uncharacterized resistance mechanisms.

The only fluoroquinolone-related discordance observed in isolate SP330, which carried the GyrA S84L substitution but remained susceptible to ciprofloxacin, is consistent with a similar case reported by Wegener et al. (9). This finding may reflect the dual targeting of fluoroquinolones, which inhibit both DNA gyrase and topoisomerase IV. Theoretically, if both enzymes had similar susceptibility to fluoroquinolones, resistance would require concurrent alterations in both targets, rather than a single amino acid substitution (72, 73). It has been reported, however, that topoisomerase IV is more susceptible to fluoroquinolones than DNA gyrase in S. aureus and Gram-positive bacteria in general (72). Thus, this may explain why the presence of GyrA S84L substitution alone was insufficient to confer ciprofloxacin resistance in isolate SP330. In addition, ciprofloxacin-resistant isolate SP339 presented two additional GyrA substitutions, T678A and E714K, which have previously been associated with higher fluoroquinolone MICs (≥16 mg/L) in S. pseudintermedius (37). However, the potential contribution of these substitutions to the level of ciprofloxacin resistance could not be assessed in the present study, as all ciprofloxacin-resistant isolates exhibited MICs above the upper limit of the dilution range (>8 mg/L).

Resistance to tetracycline in this collection was mainly mediated by tet(M). The genotype-phenotype discrepancies observed, including resistant isolates lacking known resistance genes and one susceptible isolate harboring tet(M), mirrored findings previously reported by Soonthornsit et al. (10), suggesting that the genetic basis of tetracycline resistance in S. pseudintermedius may not yet be fully understood.

Of the trimethoprim-resistant isolates with MICs >16 mg/L, eight harbored dfrG, whereas one (SP373) carried the DHFR F100Y and L21I substitutions. Consistent with previous studies (51, 67), dfrG was the predominant trimethoprim resistance determinant in this collection. In contrast, the acquired dfrK gene, which has also been described in S. pseudintermedius (62, 64, 74), was not identified in any isolate. Mutations in dfrB have previously been implicated in trimethoprim resistance in S. aureus (38, 39); this study suggests a putative association between dfrB mutations and trimethoprim resistance in S. pseudintermedius. The identification of the DHFR F100Y substitution slightly improved the sensitivity of trimethoprim resistance prediction, from 50% (95% CI: 28.00–72.00%) to 56.25% (95% CI: 33.18–76.90%). No known trimethoprim resistance determinant was detected in seven isolates with MICs of 4 mg/L, suggesting either that the applied ECOFF (≤2 mg/L) may contribute to this genotype-phenotype discordance or that additional mechanisms conferring low-level trimethoprim resistance remain to be identified.

The inclusion of the EEVT insertion in FolP as a resistance-associated marker increased the sensitivity for sulfamethoxazole resistance prediction from 0% (95% CI: 0–24.25%) to 100% (95% CI: 75.75–100%). However, the insertion was also detected in six phenotypically sulfamethoxazole-susceptible isolates, indicating that its association with resistance is not absolute and potentially reducing the specificity of genotypic prediction, from 100% (95% CI: 92.59–100%) to 87.50% (95% CI: 75.30–94.14%). A similar observation was reported by Tyson et al. (7), who identified the same EEVT insertion in both resistant and susceptible isolates. Likewise, Viñes et al. (8) described a different four-amino-acid insertion in FolP that was also present in both resistant and susceptible isolates. Direct comparisons are limited because previous studies evaluated resistance to the trimethoprim/sulfamethoxazole combination, whereas the present study assessed sulfamethoxazole resistance separately, allowing a more specific evaluation of the relationship between mutations in folP and sulfamethoxazole resistance. Nevertheless, as with penicillin, the sulfamethoxazole ECOFF (≤32 mg/L) fell below the lowest concentration tested (64 mg/L); thus, some isolates with MICs below the lower limit of the dilution range may have been misclassified as susceptible. Therefore, the presence of the EEVT insertion in phenotypically susceptible isolates may reflect limitations associated with the MIC range used and/or suggest that additional factors may influence phenotypic expression of sulfamethoxazole resistance. Other amino acid changes in FolP, such as F17L, S18L, and T51M, which have previously been implicated in sulfonamide resistance in S. aureus (75), were not identified herein.

For aminoglycosides, the overall genotype-phenotype concordance was high, with only two discrepancies. These findings contrast with previous studies that reported substantially lower genotype-phenotype concordance for aminoglycosides, mainly due to the detection of aminoglycoside resistance genes, most commonly aac(6′)-Ie/aph(2″)-Ia, in phenotypically susceptible isolates (7–10). One plausible explanation for these differences is the use of different interpretative criteria. In the present study, susceptibility was interpreted according to EUCAST ECOFFs, whereas previous studies used CLSI clinical breakpoints (7–9) or CLSI disk diffusion breakpoints (10). Notably, the susceptibility thresholds used to classify isolates differed markedly among studies, with gentamicin resistance defined as >0.25 mg/L according to EUCAST compared with ≥8 (9) or ≥16 mg/L (7, 8) according to CLSI, and kanamycin resistance defined as >8 mg/L according to EUCAST compared with ≥32 mg/L according to CLSI (9). As previously suggested by Tyson et al. (7), the use of ECOFFs may improve the concordance between resistance genotypes and phenotypes, since CLSI clinical breakpoints are derived from pharmacokinetic and pharmacodynamic studies and may not correspond exactly with genotypic data. As noted above for penicillin and sulfamethoxazole, the gentamicin ECOFF (≤0.25 mg/L) used herein fell below the lowest concentration included in the MIC panel (0.5 mg/L); therefore, some isolates with MICs below the lower limit of the dilution range may have been misclassified as susceptible. However, this limitation is unlikely to account for the differences observed among studies, given that the CLSI breakpoints used previously are considerably higher and that the main discrepancies reported in those studies involved the detection of aac(6′)-Ie/aph(2″)-Ia in isolates classified as susceptible.

The observed discrepancies for chloramphenicol were similar to those reported previously, including chloramphenicol-resistant isolates lacking detectable resistance determinants (7) and susceptible isolates carrying cat genes (7, 9). Interestingly, the only chloramphenicol-resistant isolate lacking an identifiable phenicol resistance gene or point mutation (SP378) exhibited the highest chloramphenicol MIC in this collection (128 mg/L), whereas the catA-positive resistant isolates showed lower MICs (32 or 64 mg/L). Although based on a single isolate, this finding suggests that the genetic basis of high-level chloramphenicol resistance in S. pseudintermedius may not yet be fully understood.

All isolates were susceptible to rifampicin, vancomycin, and linezolid, and no corresponding resistance determinants were identified. Although sporadic phenotypic resistance to vancomycin has been reported in S. pseudintermedius, no acquired van genes have been identified to date in this species (8, 76, 77). In contrast, linezolid resistance has, to our knowledge, only been reported in a single feline MRSP isolate (77). The absence of resistance to rifampicin, both phenotypically and genotypically, in all isolates, including MRSPs, supports recent recommendations to reserve this antibiotic for MRSP or MRSP-MDR infections (6).

To date, studies reporting mupirocin resistance in S. pseudintermedius isolates have identified the presence of mupA as the underlying resistance mechanism (7, 56, 60, 78–84). In contrast, mupirocin resistance in S. aureus may arise through either point mutations in the native ileS gene, generally related to low-level resistance (8–256 mg/L), or acquisition of mupA, which usually confers high-level resistance (>512 mg/L) (46, 85). In S. aureus, the most common mutations that result in low-level mupirocin resistance are V588F and V631F (46, 85). In the current study, one mupirocin-resistant isolate carried mupA (SP348), with a MIC >256 mg/L, whereas the second harbored the IleS H67Q and P606S substitutions (SP327), with a MIC of 256 mg/L. Hurdle et al. (46) suggested that the H67Q amino acid change may directly affect the interaction between IleS and mupirocin, supporting its potential role in the resistant phenotype observed in isolate SP327. No association between the IleS P606S substitution and mupirocin resistance has previously been reported; thus, its contribution (if any) remains unknown. Incorporation of the IleS H67Q substitution as a resistance-associated determinant increased the sensitivity of genotypic prediction for mupirocin resistance from 50% (95% CI: 9.45–90.55%) to 100% (95% CI: 34.24–100%) in this collection. This finding points to a putative association between the ileS mutation (H67Q) and low-level mupirocin resistance in S. pseudintermedius. Although mutations in ileS and acquisition of mupA have been related to low- and high-level mupirocin resistance, respectively, in S. aureus, the highest mupirocin concentration included in the MIC panel was 256 mg/L, preventing determination of the exact MIC of SP348 and precluding a precise assessment of whether a similar distinction applies to the present isolates.

Fusidic acid resistance in S. pseudintermedius has been associated with point mutations in fusA (50, 86–88) and acquired resistance genes fusB (86) and fusC (86–89). The only fusidic acid-resistant isolate among this collection (SP327) carried neither fusB nor fusC, but harbored two amino acid substitutions in FusA, H457Y and T260A. Most fusA mutations previously implicated in fusidic acid resistance in S. pseudintermedius involve residues 376 and 461 (50, 86, 87), whereas substitutions at residue 90 have been suggested to exert a compensatory effect when present in combination with amino acid changes at these positions (86). None of these substitutions were identified herein. Lim et al. (87) also described a single resistant isolate carrying the combined I61Y and T62S substitutions, but the role of these amino acid changes in fusidic acid resistance has not been established. The H457Y substitution identified in SP327 has previously been demonstrated to confer fusidic acid resistance in S. aureus (47). Notably, a different substitution affecting the same residue (H457Q) has also been reported in S. pseudintermedius (88), further supporting the potential importance of residue 457 in the development of fusidic acid resistance in this species. On the other hand, whether the FusA T260A substitution contributes to fusidic acid resistance remains unknown. The identification of H457Y in FusA as a putative resistance determinant improved the sensitivity of genotypic prediction for fusidic acid resistance from 0% (95% CI: 0–79.35%) to 100% (95% CI: 20.65–100%).

After considering the additional resistance-associated determinants identified herein, only nine phenotypically resistant isolates without an identifiable genetic basis (very major errors) remained unexplained, excluding from the 16 very major errors the seven corresponding to trimethoprim (Figure 2B), which are attributable to MICs close to the ECOFF (S. aureus surrogate).

Beyond the incomplete characterization of resistance genes and mutations in current reference databases, unexplained phenotypic resistance may plausibly be explained by adaptive, transient responses mediated by global regulatory networks, epigenetic modifications, small RNAs, and genome structural variability (90), although these mechanisms were not assessed in the present study. These observations emphasize that genome-based resistance prediction should currently be interpreted alongside phenotypic data.

Because resistance phenotypes in this study were defined using EUCAST ECOFFs rather than CLSI clinical breakpoints, the results presented herein reflect the presence or absence of an acquired resistance mechanism rather than predicted clinical efficacy; caution is therefore warranted when translating these findings directly into treatment decisions.

In relation to clinical application of these results, genotypic antimicrobial resistance analysis could be used as an initial screening tool to guide antimicrobial selection, as demonstrated here for clindamycin. Cephalexin and amoxicillin-clavulanic acid, which, together with clindamycin, are used as first-line agents for canine pyoderma, were not included in the antimicrobial panel in this study. Thus, further evaluation is needed to extend this approach to these agents. However, the combined use of genotypic and phenotypic analyses is currently recommended for the most detailed and accurate prediction of the resistance profile of an S. pseudintermedius isolate.

Certain limitations of this study should be acknowledged. First, cefoxitin was used instead of oxacillin for the phenotypic detection of methicillin resistance. Although cefoxitin has been proposed as a surrogate marker for mecA-mediated resistance, its performance in S. pseudintermedius is not equivalent to that reported for S. aureus (70), and discordance between phenotypic and genotypic methicillin resistance can occur. Second, the limited MIC ranges included in the commercial testing panels may have influenced the interpretation of some results, as discussed above for penicillin, sulfamethoxazole, and gentamicin. Furthermore, the absence of species-specific ECOFFs established for S. pseudintermedius and the consequent reliance on S. aureus ECOFFs for certain antimicrobials introduced additional uncertainty into susceptibility categorization. Third, antimicrobial resistance prediction was performed using Solu and the AMRFinderPlus Reference Gene Catalog, an approach inherently limited to resistance genes and mutations that have already been described and incorporated into reference databases. Consequently, novel resistance determinants cannot be identified using this approach alone. Solu assigns point mutations to specific taxonomic groups, which are only screened when the corresponding “organism” parameter is specified (20). Although this database includes curated point mutations for S. pseudintermedius in gyrA, grlA, and rpoB genes, some of the resistance-associated point mutations identified in this study, including those in dfrB, ileS, and fusA genes, were only curated under the S. aureus organism model, making manual investigation necessary for resistances involving point mutations. Fourth, the potential association between the point mutations identified herein and antimicrobial resistance should be interpreted cautiously, as certain mutations were detected in a single isolate. Moreover, no functional studies were performed to establish the contribution of these mutations to the resistance phenotype. Finally, the identification of resistance-associated point mutations currently absent from resistance databases for S. pseudintermedius substantially reduced the number of unexplained genotype-phenotype discrepancies; nevertheless, several discrepancies remained unresolved, highlighting the need for further analyses to elucidate the underlying mechanisms, including the potential contribution of gene expression modulation as well as additional, yet uncharacterized, resistance mechanisms in S. pseudintermedius.

This study highlights the promise of genome-based antimicrobial resistance prediction for future clinical application while underscoring the need for continued improvements in resistance gene databases and knowledge of resistance mechanisms in S. pseudintermedius.

## References

1. 1.BannoehrJ GuardabassiL. Staphylococcus pseudintermedius in the dog: taxonomy, diagnostics, ecology, epidemiology and pathogenicity. Vet Dermatol. (2012) 23:253–e52. doi: 10.1111/j.1365-3164.2012.01046.x, 22515504
2. 2.EFSA Panel on Animal Health and Welfare (AHAW) NielsenSS BicoutDJ CalistriP CanaliE DreweJA . Assessment of listing and categorisation of animal diseases within the framework of the Animal Health Law (Regulation (EU) no 2016/429): antimicrobial-resistant Staphylococcus pseudintermedius in dogs and cats. EFSA J. (2022) 20:e07080. doi: 10.2903/j.efsa.2022.7080, 35126739PMC8805099
3. 3.MosesIB SantosFF GalesAC. Human colonization and infection by Staphylococcus pseudintermedius: an emerging and underestimated zoonotic pathogen. Microorganisms. (2023) 11:581. doi: 10.3390/microorganisms11030581, 36985155PMC10057476
4. 4.LoefflerA LloydDH. What has changed in canine pyoderma? A narrative review. Vet J. (2018) 235:73–82. doi: 10.1016/j.tvjl.2018.04.002, 29704943
5. 5.MorrisDO LoefflerA DavisMF GuardabassiL WeeseJS. Recommendations for approaches to meticillin-resistant staphylococcal infections of small animals: diagnosis, therapeutic considerations and preventative measures. Clinical Consensus Guidelines of the World Association for Veterinary Dermatology. Vet Dermatol. (2017) 28:304–e69. doi: 10.1111/vde.12444, 28516494
6. 6.LoefflerA CainCL FerrerL NishifujiK VarjonenK PapichMG . Antimicrobial use guidelines for canine pyoderma by the International Society for Companion Animal Infectious Diseases (ISCAID). Vet Dermatol. (2025) 36:234–82. doi: 10.1111/vde.13342, 40338805PMC12058580
7. 7.TysonGH CericO GuagJ NemserS BorensteinS SlavicD . Genomics accurately predicts antimicrobial resistance in Staphylococcus pseudintermedius collected as part of vet-LIRN resistance monitoring. Vet Microbiol. (2021) 254:109006. doi: 10.1016/j.vetmic.2021.109006, 33581494PMC11555765
8. 8.ViñesJ FàbregasN PérezD CuscóA FonticobaR FrancinoO . Concordance between antimicrobial resistance phenotype and genotype of Staphylococcus pseudintermedius from healthy dogs. Antibiotics. (2022) 11:1625. doi: 10.3390/antibiotics11111625, 36421269PMC9686559
9. 9.WegenerA BroensEM ZomerA SpaninksM WagenaarJA DuimB. Comparative genomics of phenotypic antimicrobial resistances in methicillin-resistant Staphylococcus pseudintermedius of canine origin. Vet Microbiol. (2018) 225:125–31. doi: 10.1016/j.vetmic.2018.09.013, 30322524
10. 10.SoonthornsitJ PrapasarakulN LugsomyaK TanpraditN ApiratwarrasakulS PhumthanakornN. Genotypic diversity and genotype-phenotype concordance of antimicrobial resistance in methicillin-resistant staphylococci from dogs and cats. Vet Anim Sci. (2026) 33:100722. doi: 10.1016/j.vas.2026.100722, 42291517PMC13255076
11. 11.De CosterW D’HertS SchultzDT CrutsM Van BroeckhovenC. NanoPack: visualizing and processing long-read sequencing data. Bioinformatics. (2018) 34:2666–9. doi: 10.1093/bioinformatics/bty149, 29547981PMC6061794
12. 12.KolmogorovM YuanJ LinY PevznerPA. Assembly of long, error-prone reads using repeat graphs. Nat Biotechnol. (2019) 37:540–6. doi: 10.1038/s41587-019-0072-8, 30936562
13. 13.WickRR HowdenBP StinearTP. Autocycler: long-read consensus assembly for bacterial genomes. Bioinformatics. (2025) 41:btaf474. doi: 10.1093/bioinformatics/btaf474, 40875535PMC12460055
14. 14.ParksDH ImelfortM SkennertonCT HugenholtzP TysonGW. CheckM: assessing the quality of microbial genomes recovered from isolates, single cells, and metagenomes. Genome Res. (2015) 25:1043–55. doi: 10.1101/gr.186072.114, 25977477PMC4484387
15. 15.SeppeyM ManniM ZdobnovEM. BUSCO: assessing genome assembly and annotation completeness. Methods Mol Biol. (2019) 1962:227–45. doi: 10.1007/978-1-4939-9173-0_1431020564
16. 16.HuntM SilvaND OttoTD ParkhillJ KeaneJA HarrisSR. Circlator: automated circularization of genome assemblies using long sequencing reads. Genome Biol. (2015) 16:294. doi: 10.1186/s13059-015-0849-0, 26714481PMC4699355
17. 17.SeemannT. Prokka: rapid prokaryotic genome annotation. Bioinformatics. (2014) 30:2068–9. doi: 10.1093/bioinformatics/btu153, 24642063
18. 18.JolleyKA BrayJE MaidenMCJ. Open-access bacterial population genomics: BIGSdb software, the PubMLST.org website and their applications. Wellcome Open Res. (2018) 3:124. doi: 10.12688/wellcomeopenres.14826.1, 30345391PMC6192448
19. 19.SarattoT VisuriK LehtinenJ Ortega-SanzI SteenwykJL SihvonenS. Solu: a cloud platform for real-time genomic pathogen surveillance. BMC Bioinformatics. (2025) 26:12. doi: 10.1186/s12859-024-06005-z, 39806295PMC11731562
20. 20.FeldgardenM BroverV Gonzalez-EscalonaN FryeJG HaendigesJ HaftDH . AMRFinderPlus and the reference gene catalog facilitate examination of the genomic links among antimicrobial resistance, stress response, and virulence. Sci Rep. (2021) 11:12728. doi: 10.1038/s41598-021-91456-0, 34135355PMC8208984
21. 21.MagiorakosAP SrinivasanA CareyRB CarmeliY FalagasME GiskeCG . Multidrug-resistant, extensively drug-resistant and pandrug-resistant bacteria: an international expert proposal for interim standard definitions for acquired resistance. Clin Microbiol Infect. (2012) 18:268–81. doi: 10.1111/j.1469-0691.2011.03570.x, 21793988
22. 22.SchwarzS SilleyP SimjeeS WoodfordN Van DuijkerenE JohnsonAP . Assessing the antimicrobial susceptibility of bacteria obtained from animals. Vet Microbiol. (2010) 141:1–4. doi: 10.1016/j.vetmic.2009.12.013, 20042302
23. 23.ThorvaldsdóttirH RobinsonJT MesirovJP. Integrative Genomics Viewer (IGV): high-performance genomics data visualization and exploration. Brief Bioinform. (2013) 14:178–92. doi: 10.1093/bib/bbs017, 22517427PMC3603213
24. 24.KumarS StecherG SuleskiM SanderfordM SharmaS TamuraK. MEGA12: Molecular Evolutionary Genetic Analysis version 12 for adaptive and green computing. Mol Biol Evol. (2024) 41:msae263. doi: 10.1093/molbev/msae263, 39708372PMC11683415
25. 25.JohanssonMHK BortolaiaV TansirichaiyaS AarestrupFM RobertsAP PetersenTN. Detection of mobile genetic elements associated with antibiotic resistance in Salmonella enterica using a newly developed web tool: MobileElementFinder. J Antimicrob Chemother. (2021) 76:101–9. doi: 10.1093/jac/dkaa390, 33009809PMC7729385
26. 26.CamachoC CoulourisG AvagyanV MaN PapadopoulosJ BealerK . BLAST+: architecture and applications. BMC Bioinformatics. (2009) 10:421. doi: 10.1186/1471-2105-10-421, 20003500PMC2803857
27. 27.Gómez-SanzE TorresC LozanoC SáenzY ZarazagaM. Detection and characterization of methicillin-resistant Staphylococcus pseudintermedius in healthy dogs in La Rioja, Spain. Comp Immunol Microbiol Infect Dis. (2011) 34:447–53. doi: 10.1016/j.cimid.2011.08.00221903268
28. 28.International Organization for Standardization. ISO 20776-1:2019 Susceptibility testing of infectious agents and evaluation of performance of antimicrobial susceptibility test devices – Part 1: Broth micro-dilution reference method for testing the in vitro activity of antimicrobial agents against rapidly growing aerobic bacteria involved in infectious diseases. (2019). Available online at: https://www.iso.org/standard/70464.html (Accessed November 4, 2026)
29. 29.KahlmeterG BrownDFJ GoldsteinFW MacGowanAP MoutonJW ÖsterlundA . European harmonization of MIC breakpoints for antimicrobial susceptibility testing of bacteria. J Antimicrob Chemother. (2003) 52:145–8. doi: 10.1093/jac/dkg31212837738
30. 30.SeaboldS PerktoldJ. (2010). “Statsmodels: econometric and statistical modeling with python,” in Proceedings of the 9th Python in Science Conference (SciPy 2010), eds. van der WaltS. MillmanJ., (Austin, TX: SciPy), 92–96. doi: 10.25080/Majora-92bf1922-011
31. 31.AupaixA MzouguiS SoleimaniR. Impact of susceptible, increased exposure, a new definition of the former intermediate susceptibility category, introduced by the European Committee for Antimicrobial Susceptibility Testing on antimicrobial susceptibility testing evaluation. Clin Microbiol Infect. (2024) 30:1494–6. doi: 10.1016/j.cmi.2024.07.010, 39002664
32. 32.U.S. Food and Drug Administration. Class II Special Controls Guidance Document: Antimicrobial Susceptibility Test (AST) Systems. (2009). Available online at: https://www.fda.gov/media/88069/download (Accessed November 7, 2026)
33. 33.SchwengersO JelonekL DieckmannMA BeyversS BlomJ GoesmannA. Bakta: rapid and standardized annotation of bacterial genomes via alignment-free sequence identification. Microb Genomics. (2021) 7:000685. doi: 10.1099/mgen.0.000685PMC874354434739369
34. 34.LiH. Minimap2: pairwise alignment for nucleotide sequences. Bioinformatics. (2018) 34:3094–100. doi: 10.1093/bioinformatics/bty191, 29750242PMC6137996
35. 35.DanecekP BonfieldJK LiddleJ MarshallJ OhanV PollardMO . Twelve years of SAMtools and BCFtools. GigaScience. (2021) 10:1–4. doi: 10.1093/gigascience/giab008, 33590861PMC7931819
36. 36.GiarratanaLR PiroloM RochF-F ConradyB GuardabassiL. Evolving landscape of methicillin-resistant Staphylococcus pseudintermedius: the emergence of new epidemic waves across Europe, Asia and North America. J Antimicrob Chemother. (2026) 81:dkaf340. doi: 10.1093/jac/dkaf340, 41013946PMC12802899
37. 37.DesclouxS RossanoA PerretenV. Characterization of new staphylococcal cassette chromosome mec (SCCmec) and topoisomerase genes in fluoroquinolone- and methicillin-resistant Staphylococcus pseudintermedius. J Clin Microbiol. (2008) 46:1818–23. doi: 10.1128/JCM.02255-07, 18305127PMC2395120
38. 38.DaleGE BrogerC D’ArcyA HartmanPG DeHoogtR JolidonS . A single amino acid substitution in Staphylococcus aureus dihydrofolate reductase determines trimethoprim resistance. J Mol Biol. (1997) 266:23–30. doi: 10.1006/jmbi.1996.07709054967
39. 39.FowlerPW ColeK GordonNC KearnsAM LlewelynMJ PetoTEA . Robust prediction of resistance to trimethoprim in Staphylococcus aureus. Cell Chem Biol. (2018) 25:339–349.e4. doi: 10.1016/j.chembiol.2017.12.009, 29307840
40. 40.NurjadiD OlalekanAO LayerF ShittuAO AlabiA GhebremedhinB . Emergence of trimethoprim resistance gene dfrG in Staphylococcus aureus causing human infection and colonization in sub-Saharan Africa and its import to Europe. J Antimicrob Chemother. (2014) 69:2361–8. doi: 10.1093/jac/dku174, 24855123
41. 41.KehrenbergC SchwarzS. Distribution of florfenicol resistance genes fexA and cfr among chloramphenicol-resistant Staphylococcus isolates. Antimicrob Agents Chemother. (2006) 50:1156–63. doi: 10.1128/AAC.50.4.1156-1163.2006, 16569824PMC1426988
42. 42.HicksK TanY CaoW HathcockT BootheD KennisR . Genomic and in vitro pharmacodynamic analysis of rifampicin resistance in multidrug-resistant canine Staphylococcus pseudintermedius isolates. Vet Dermatol. (2021) 32:219–e67. doi: 10.1111/vde.12959, 33881188
43. 43.KadlecK van DuijkerenE WagenaarJA SchwarzS. Molecular basis of rifampicin resistance in methicillin-resistant Staphylococcus pseudintermedius isolates from dogs. J Antimicrob Chemother. (2011) 66:1236–42. doi: 10.1093/jac/dkr118, 21436154
44. 44.WernerG StrommengerB WitteW. Acquired vancomycin resistance in clinically relevant pathogens. Future Microbiol. (2008) 3:547–62. doi: 10.2217/17460913.3.5.547, 18811239
45. 45.YangW ChenT ZhouQ XuJ. Resistance to linezolid in Staphylococcus aureus by mutation, modification, and acquisition of genes. J Antibiot (Tokyo). (2025) 78:4–13. doi: 10.1038/s41429-024-00778-4, 39420155PMC11700844
46. 46.HurdleJG O’NeillAJ InghamE FishwickC ChopraI. Analysis of mupirocin resistance and fitness in Staphylococcus aureus by molecular genetic and structural modeling techniques. Antimicrob Agents Chemother. (2004) 48:4366–76. doi: 10.1128/AAC.48.11.4366-4376.2004, 15504866PMC525403
47. 47.BesierS LudwigA BradeV WichelhausTA. Molecular analysis of fusidic acid resistance in Staphylococcus aureus. Mol Microbiol. (2003) 47:463–9. doi: 10.1046/j.1365-2958.2003.03307.x, 12519196
48. 48.LuoD MaJ XieW WangZ. Metabolic analysis of the mode of action and mode of resistance of fusidic acid against Staphylococcus aureus. FEMS Microbiol Lett. (2025) 372:fnaf011. doi: 10.1093/femsle/fnaf01139890598
49. 49.LynchSA HelbigKJ. The complex diseases of Staphylococcus pseudintermedius in canines: where to next? Vet Sci. (2021) 8:11. doi: 10.3390/vetsci8010011, 33477504PMC7831068
50. 50.McCarthyAJ HarrisonEM Stanczak-MrozekK LeggettB WallerA HolmesMA . Genomic insights into the rapid emergence and evolution of MDR in Staphylococcus pseudintermedius. J Antimicrob Chemother. (2015) 70:997–1007. doi: 10.1093/jac/dku496, 25527273
51. 51.PerretenV KadlecK SchwarzS Grönlund AnderssonU FinnM GrekoC . Clonal spread of methicillin-resistant Staphylococcus pseudintermedius in Europe and North America: an international multicentre study. J Antimicrob Chemother. (2010) 65:1145–54. doi: 10.1093/jac/dkq078, 20348087
52. 52.FeßlerAT ScholtzekAD SchugAR KohnB WeingartC SchinkA-K . Antimicrobial and biocide resistance among feline and canine Staphylococcus aureus and Staphylococcus pseudintermedius isolates from diagnostic submissions. Antibiotics. (2022) 11:127. doi: 10.3390/antibiotics11020127, 35203730PMC8868327
53. 53.FeuerL FrenzerSK MerleR BäumerW Lübke-BeckerA KleinB . Comparative analysis of methicillin-resistant Staphylococcus pseudintermedius prevalence and resistance patterns in canine and feline clinical samples: insights from a three-year study in Germany. Antibiotics. (2024) 13:660. doi: 10.3390/antibiotics13070660, 39061342PMC11273960
54. 54.LoefflerA BeeverL ChangY-M KleinB KostkaV MeyerC . Intervention with impact: reduced isolation of methicillin-resistant Staphylococcus pseudintermedius from dogs following the introduction of antimicrobial prescribing legislation in Germany. Vet Rec. (2024) 194:e3714. doi: 10.1002/vetr.3714, 38100180
55. 55.HaenniM de MoraesNA ChâtreP MédailleC MoodleyA MadecJ-Y. Characterisation of clinical canine meticillin-resistant and meticillin-susceptible Staphylococcus pseudintermedius in France. J Glob Antimicrob Resist. (2014) 2:119–23. doi: 10.1016/j.jgar.2014.02.002, 27873590
56. 56.MenandroML DottoG MondinA MartiniM CeglieL PasottoD. Prevalence and characterization of methicillin-resistant Staphylococcus pseudintermedius from symptomatic companion animals in Northern Italy: clonal diversity and novel sequence types. Comp Immunol Microbiol Infect Dis. (2019) 66:101331. doi: 10.1016/j.cimid.2019.101331, 31437680
57. 57.NoceraFP ParisiA CorrenteM De MartinoL. Evidence of new sequence types of methicillin-resistant Staphylococcus pseudintermedius in Italy. Pol J Vet Sci. (2020) 23:465–8. doi: 10.24425/pjvs.2020.134693, 33006862
58. 58.VentrellaG MoodleyA GrandolfoE ParisiA CorrenteM BuonavogliaD . Frequency, antimicrobial susceptibility and clonal distribution of methicillin-resistant Staphylococcus pseudintermedius in canine clinical samples submitted to a veterinary diagnostic laboratory in Italy: a 3-year retrospective investigation. Vet Microbiol. (2017) 211:103–6. doi: 10.1016/j.vetmic.2017.09.015, 29102103
59. 59.MagP FehérE KaszabE MátéD TarpatakiN JerzseleÁ. Comparative phenotypic and PCR-based methicillin resistance characterization of clinical canine Staphylococcus pseudintermedius. Antibiotics. (2026) 15:473. doi: 10.3390/antibiotics15050473, 42192695PMC13203898
60. 60.RobbAR UreR ChaputDL FosterG. Emergence of novel methicillin resistant Staphylococcus pseudintermedius lineages revealed by whole genome sequencing of isolates from companion animals and humans in Scotland. PLoS One. (2024) 19:e0305211. doi: 10.1371/journal.pone.0305211, 38968222PMC11226068
61. 61.ProšićI VejnovićB MišićD RadaljA NikšićA AksentijevićK . Antibiotic resistance patterns of bacteria isolated from canine skin and ear infections in Serbia. Antibiotics. (2025) 15:21. doi: 10.3390/antibiotics15010021, 41594059PMC12838020
62. 62.Ruiz-RipaL SimónC CeballosS OrtegaC ZarazagaM TorresC . S. pseudintermedius and S. aureus lineages with transmission ability circulate as causative agents of infections in pets for years. BMC Vet Res. (2021) 17:42. doi: 10.1186/s12917-020-02726-4, 33478473PMC7819200
63. 63.MaksimovićZ DizdarevićJ BabićS RifatbegovićM. Antimicrobial resistance in coagulase-positive staphylococci isolated from various animals in Bosnia and Herzegovina. Microb Drug Resist. (2022) 28:136–42. doi: 10.1089/mdr.2021.0160, 34860586
64. 64.RuzauskasM CoutoN PavilonisA KlimieneI SiugzdinieneR VirgailisM . Characterization of Staphylococcus pseudintermedius isolated from diseased dogs in Lithuania. Pol J Vet Sci. (2016) 19:7–14. doi: 10.1515/pjvs-2016-0002, 27096782
65. 65.FerrerL García-FonticobaR PérezD ViñesJ FàbregasN MadroñeroS . Whole genome sequencing and de novo assembly of Staphylococcus pseudintermedius: a pangenome approach to unravelling pathogenesis of canine pyoderma. Vet Dermatol. (2021) 32:654–63. doi: 10.1111/vde.13040, 34796561
66. 66.Pires dos SantosT DamborgP MoodleyA GuardabassiL. Systematic review on global epidemiology of methicillin-resistant Staphylococcus pseudintermedius: inference of population structure from multilocus sequence typing data. Front Microbiol. (2016) 7:1599. doi: 10.3389/fmicb.2016.01599, 27803691PMC5067483
67. 67.SilvaV OliveiraA ManageiroV CaniçaM ContenteD CapitaR . Clonal diversity and antimicrobial resistance of methicillin-resistant Staphylococcus pseudintermedius isolated from canine pyoderma. Microorganisms. (2021) 9:482. doi: 10.3390/microorganisms9030482, 33668916PMC7996521
68. 68.da SilvaMERJ BreyerGM da CostaMM BrenigB AzevedoVAdC CardosoMRdI . Genomic analyses of methicillin-susceptible and methicillin-resistant Staphylococcus pseudintermedius strains involved in canine infections: a comprehensive genotypic characterization. Pathogens. (2024) 13:760. doi: 10.3390/pathogens13090760, 39338951PMC11434867
69. 69.BoerlinP BurnensAP FreyJ KuhnertP NicoletJ. Molecular epidemiology and genetic linkage of macrolide and aminoglycoside resistance in Staphylococcus intermedius of canine origin. Vet Microbiol. (2001) 79:155–69. doi: 10.1016/S0378-1135(00)00347-311230937
70. 70.SkovR VargaA MatuschekE ÅhmanJ BemisD BengtssonB . EUCAST disc diffusion criteria for the detection of mecA-mediated β-lactam resistance in Staphylococcus pseudintermedius: oxacillin versus cefoxitin. Clin Microbiol Infect. (2020) 26:122.e1–6. doi: 10.1016/j.cmi.2019.05.002, 31108230
71. 71.GoldRM LawhonSD. Incidence of inducible clindamycin resistance in Staphylococcus pseudintermedius from dogs. J Clin Microbiol. (2013) 51:4196–9. doi: 10.1128/JCM.02251-13, 24025915PMC3838050
72. 72.HooperDC. Mechanisms of action and resistance of older and newer fluoroquinolones. Clin Infect Dis. (2000) 31:S24–8. doi: 10.1086/314056, 10984324
73. 73.Kizerwetter-ŚwidaM Chrobak-ChmielD RzewuskaM BinekM. Resistance of canine methicillin-resistant Staphylococcus pseudintermedius strains to pradofloxacin. J Vet Diagn Invest. (2016) 28:514–8. doi: 10.1177/1040638716660131, 27449131
74. 74.SaengsawangP TanonkaewR KimsengR NissapatornV WintachaiP Rodríguez-OrtegaMJ . Whole genome sequence analysis of multidrug-resistant Staphylococcus aureus and Staphylococcus pseudintermedius isolated from superficial pyoderma in dogs and cats. Antibiotics. (2025) 14:643. doi: 10.3390/antibiotics14070643, 40723946PMC12291629
75. 75.GriffithEC WallaceMJ WuY KumarG GajewskiS JacksonP . The structural and functional basis for recurring sulfa drug resistance mutations in Staphylococcus aureus dihydropteroate synthase. Front Microbiol. (2018) 9:1369. doi: 10.3389/fmicb.2018.01369, 30065703PMC6057106
76. 76.CalabroC SadhuR XuY ApreaM GuarinoC CazerCL. Longitudinal antimicrobial susceptibility trends of canine Staphylococcus pseudintermedius. Prev Vet Med. (2024) 226:106170. doi: 10.1016/j.prevetmed.2024.106170, 38493570
77. 77.DewulfS BoyenF PaepeD ClercxC TilmanN DewulfJ . Antimicrobial resistance characterization of methicillin-resistant Staphylococcus aureus and Staphylococcus pseudintermedius isolates from clinical cases in dogs and cats in Belgium. Antibiotics. (2025) 14:631. doi: 10.3390/antibiotics14070631, 40723934PMC12291941
78. 78.ChanchaithongP ChueahiranS PinpimaiK SroithongkhamP LeelapsawasC IndraR . Chromosomal and plasmid localization of ileS2 in high-level mupirocin-resistant Staphylococcus pseudintermedius and Staphylococcus aureus isolated from canine and feline origins. J Antimicrob Chemother. (2024) 79:1856–64. doi: 10.1093/jac/dkae172, 38863334
79. 79.GodbeerSM GoldRM LawhonSD. Prevalence of mupirocin resistance in Staphylococcus pseudintermedius. J Clin Microbiol. (2014) 52:1250–2. doi: 10.1128/JCM.03618-13, 24478408PMC3993510
80. 80.Kizerwetter-ŚwidaM Chrobak-ChmielD KwiecieńE RzewuskaM BinekM. Molecular characterization of high-level mupirocin resistance in methicillin-resistant staphylococci isolated from companion animals. Vet Microbiol. (2021) 259:109160. doi: 10.1016/j.vetmic.2021.109160, 34197979
81. 81.Kizerwetter-ŚwidaM Chrobak-ChmielD RzewuskaM. High-level mupirocin resistance in methicillin-resistant staphylococci isolated from dogs and cats. BMC Vet Res. (2019) 15:238. doi: 10.1186/s12917-019-1973-y, 31291949PMC6617863
82. 82.MatanovićK Pérez-RothE PintarićS Šeol MartinecB. Molecular characterization of high-level mupirocin resistance in Staphylococcus pseudintermedius. J Clin Microbiol. (2013) 51:1005–7. doi: 10.1128/jcm.02904-12PMC359207923269741
83. 83.MüştakHK SareyyüpogˇluB DikerKS. High-level mupirocin resistance in a Staphylococcus pseudintermedius strain from canine origin. Kafkas Univ Vet Fak Derg. (2014) 20:967–9. doi: 10.9775/kvfd.2014.11289
84. 84.ParkJ-H KangJ-H HyunJ-E HwangC-Y. Low prevalence of mupirocin resistance in Staphylococcus pseudintermedius isolates from canine pyoderma in Korea. Vet Dermatol. (2018) 29:95–e37. doi: 10.1111/vde.12518, 29363211
85. 85.AntonioM McFerranN PallenMJ. Mutations affecting the Rossman fold of isoleucyl-tRNA synthetase are correlated with low-level mupirocin resistance in Staphylococcus aureus. Antimicrob Agents Chemother. (2002) 46:438–42. doi: 10.1128/AAC.46.2.438-442.2002, 11796355PMC127053
86. 86.FrosiniS-M BondR RantalaM GrönthalT RankinSC O’SheaK . Genetic resistance determinants to fusidic acid and chlorhexidine in variably susceptible staphylococci from dogs. BMC Microbiol. (2019) 19:81. doi: 10.1186/s12866-019-1449-z, 31023224PMC6485160
87. 87.LimY-J HyunJ-E HwangC-Y. Identification of fusidic acid resistance in clinical isolates of Staphylococcus pseudintermedius from dogs in Korea. Vet Dermatol. (2020) 31:267–e62. doi: 10.1111/vde.12844, 32115810
88. 88.MoraisC CostaSS HankeD SantosA Krüger-HakerH PombaC . Genomic analysis of the Staphylococcus pseudintermedius mobilome associated with antimicrobial resistance. Front Microbiol. (2025) 16:1640322. doi: 10.3389/fmicb.2025.1640322, 41132368PMC12540322
89. 89.O’NeillAJ McLawsF KahlmeterG HenriksenAS ChopraI. Genetic basis of resistance to fusidic acid in staphylococci. Antimicrob Agents Chemother. (2007) 51:1737–40. doi: 10.1128/AAC.01542-06, 17325218PMC1855526
90. 90.KoolmanL EmenikeC MitraD ChattarajS. Beyond genes: non-canonical mechanisms driving antimicrobial resistance in bacteria. Bacteria. (2025) 4:50. doi: 10.3390/bacteria4040050
