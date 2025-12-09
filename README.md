# Awesome LLM Uncertainty & Abstention

> A curated list of **uncertainty estimation, calibration, abstention, and OOD detection methods for LLMs and multimodal LLMs (MLLMs)** — plus tools, benchmarks, and resources.

<!-- Optional badges -->
<!--
[![Awesome](https://awesome.re/badge.svg)](https://awesome.re)
-->

> Inspired by [Awesome-LLM-Uncertainty-Reliability-Robustness (UR2)](https://github.com/jxzhangjhu/Awesome-LLM-Uncertainty-Reliability-Robustness). This repo focuses **specifically** on *uncertainty & abstention* in LLMs/MLLMs.

---

## Contents

- [Motivation & Scope](#motivation--scope)
- [How to Use This Repo](#how-to-use-this-repo)
- [Data Format & Tags](#data-format--tags)
- [Resources](#resources)
  - [Introductory Posts](#introductory-posts)
  - [Tutorials & Lecture Notes](#tutorials--lecture-notes)
  - [Surveys & Overviews](#surveys--overviews)
- [Papers](#papers)
  - [Evaluation & Survey](#evaluation--survey)
  - [Uncertainty](#uncertainty)
    - [Uncertainty Estimation](#uncertainty-estimation)
    - [Calibration](#calibration)
    - [Ambiguity & Confidence](#ambiguity--confidence)
    - [Active Learning](#active-learning)
  - [Reliability & Trustworthiness](#reliability--trustworthiness)
    - [Hallucination & Truthfulness](#hallucination--truthfulness)
    - [Reasoning & Test-Time Scaling](#reasoning--test-time-scaling)
    - [Prompting, RLHF & Fine-Tuning](#prompting-rlhf--fine-tuning)
  - [Robustness & OOD](#robustness--ood)
    - [Distribution Shift & OOD](#distribution-shift--ood)
    - [Invariance & Generalization](#invariance--generalization)
    - [Adversarial & Attacks](#adversarial--attacks)
  - [Multimodal LLMs](#multimodal-llms)
    - [Vision–Language](#visionlanguage)
    - [Audio–Language](#audiolanguage)
    - [Other Modalities](#other-modalities)
- [Tools, Libraries & Frameworks](#tools-libraries--frameworks)
  - [Method Toolkits](#method-toolkits)
  - [Benchmarks & Evaluation Frameworks](#benchmarks--evaluation-frameworks)
  - [Visualization & Dashboards](#visualization--dashboards)
- [Benchmarks & Datasets](#benchmarks--datasets)
- [Contributing](#contributing)
- [Roadmap](#roadmap)
- [Citation](#citation)
- [License](#license)

---

## Motivation & Scope

- LLMs and MLLMs need **well-calibrated uncertainty** to decide when to answer, abstain, call tools, or escalate to humans.
- There are many scattered papers on uncertainty, calibration, robustness, hallucination, etc.; this repo focuses on:
  - **Uncertainty estimation & calibration for LLMs**
  - **Abstention / selective prediction**
  - **OOD & robustness as they relate to uncertainty**
  - **Tools and benchmarks that are actually usable in practice**

This repo is intentionally narrower than general reliability lists (e.g., UR2): we only include works where **uncertainty plays a central, explicit role** in the method or evaluation.

---

## How to Use This Repo

- **Practitioners**
  - Browse by **pillar** (Uncertainty / Reliability / Robustness) or by **usage** (abstention, calibration, OOD, safety).
  - Look at the **Tools** section for ready-to-use frameworks and benchmarks.
- **Researchers**
  - Use the **Papers** section to find baselines and related work.
  - Check the **Benchmarks & Datasets** section for uncertainty-focused evaluations.
- **Everyone**
  - All entries are stored as JSON files in `papers/` and `tools/`.  
    Scripts (planned) will auto-generate the tables below from those JSON files.

---

## Data Format & Tags

All items live in JSON files in this repo:

- Papers in `papers/*.json`
- Tools & libraries in `tools/*.json`

A **minimal paper JSON** looks like:

```json
{
  "id": "authorYYYY_short_name",
  "title": "Full paper title here",
  "authors": ["First Author", "Second Author"],
  "year": 2024,
  "venue": "Conference / Journal / arXiv",
  "link": "https://paper-url",
  "code": "",

  "pillars": ["uncertainty"],
  "subtopics": ["uncertainty-estimation"],

  "modalities": ["text"],
  "task_types": ["qa"],
  "usage": ["abstention"],

  "notes": ""
}
