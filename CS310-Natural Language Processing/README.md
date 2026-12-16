# CS310-Natural Language Processing

[![SUSTech](https://img.shields.io/badge/SUSTech-CS310-blue)](https://www.sustech.edu.cn/)
[![Language](https://img.shields.io/badge/Language-Python%20%7C%20PyTorch-orange)](https://www.python.org/)
[![Models](https://img.shields.io/badge/Models-Qwen3%20%7C%20GPT--2%20%7C%20J1--nano-green)]()
[![Status](https://img.shields.io/badge/Status-Completed-brightgreen)]()

> **CS310 Natural Language Processing — Complete Course Repository**
>
> Lecture slides, 13 hands-on labs spanning text processing to LLM agents, five assignments including from-scratch GPT-2 pretraining and SFT/DPO, and the TurboRAG group project.

---

## Overview

This repository records the learning process for SUSTech CS310 Natural Language Processing. The course moves from classical NLP (text processing, word vectors, RNN language models) to modern LLMs (transformers, pretraining, inference, fine-tuning, RLHF/DPO, prompting, agents). Labs follow the lecture arc with real models — Qwen3-0.6B, GPT-2-mini, J1-nano-0.6B — downloaded on demand via `hfd` (large files are Git-LFS-tracked and gitignored; see each lab's `.hfd` metadata). The capstone is the **TurboRAG** group project exploring an optimized RAG pipeline.

---

## Contents

| Module | Description | Resources |
|--------|-------------|-----------|
| **Lectures** | 8 lecture slides from intro to LLM inference | [Lecture/](Lecture/) |
| **Labs** | 13 hands-on labs (Jupyter notebooks) | [Lab/](Lab/) |
| **Assignments** | 5 assignments + written exercises | [assignment/](assignment/) |
| **Course Project** | TurboRAG — RAG pipeline group project | [NLP-project/](NLP-project/) |

---

## Lectures

| # | Topic | # | Topic |
|---|-------|---|-------|
| L00 | Introduction | L04 | Language Models & RNNs |
| L01 | Basic Text Processing | L05 | Transformers |
| L02 | Neural Network Classification | L06 | Pretraining |
| L03 | Word Vectors | L07 | LLM Inference |

## Labs

| Lab | Topic | Lab | Topic |
|-----|-------|-----|-------|
| Lab 1 | Text processing | Lab 8 | GPT-2-mini experiments |
| Lab 2 | NN text classification | Lab 9 | RLHF — hh-rlhf preference data with Qwen3-0.6B / J1-nano-0.6B |
| Lab 3 | Word2Vec (Lunyu corpus) | Lab 10 | DPO (preference instruction data) |
| Lab 4 | Transformer | Lab 11 | Prompting & MMLU evaluation |
| Lab 5 | BPE tokenization & pretraining | Lab 12 | Reasoning (math datasets) |
| Lab 6 | KV-cache LLM inference | Lab 13 | LLM agent |
| Lab 7 | Qwen3-0.6B fine-tuning | | |

> **Note:** Model weights and datasets are downloaded on demand via `hfd` (Hugging Face download cache). `.gitattributes` rules track `safetensors`/`tokenizer.json`/`*.gz` etc. with Git LFS, and the `.gitignore` keeps large binaries out of the repo.

## Assignments

| Assignment | Topic | Resources |
|------------|-------|-----------|
| A1 | Neural network classification | [A1_nn.pdf](assignment/A1/A1_nn.pdf) · notebook & report |
| A2 | Word2Vec | [A2_w2v.pdf](assignment/A2/A2_w2v.pdf) |
| A3 | GPT-2 pretraining from scratch (custom wikizh tokenizer) | [A3_pretrain.pdf](assignment/A3/A3_pretrain.pdf) · train/eval scripts |
| A4 | SFT for LLM | code, data & report under [assignment/A4/](assignment/A4/) |
| A5 | DPO | [A5_dpo_code.pdf](assignment/A5/A5_dpo_code.pdf) |

## Course Project — TurboRAG

Group project (魏宇晴, 胡耘宁) exploring an optimized **RAG pipeline** against the standard RAG baseline, with pipeline diagrams, a translated reference paper, project report, and defense slides.

- [NLP_project_report.pdf](NLP-project/NLP_project_report.pdf) — project report
- [NLP 答辩 PPT.pptx](NLP-project/NLP%20答辩%20PPT.pptx) — defense slides
- [TurboRAG.pdf](NLP-project/TurboRAG.pdf) / [TurboRAG_翻译.pdf](NLP-project/TurboRAG_翻译.pdf) — reference paper and translation
- Pipeline diagrams: [Standard Rag pipeline.png](NLP-project/Standard%20Rag%20pipeline.png) · [TurboRAG pipeline.png](NLP-project/TurboRAG%20pipeline.png) · [Pipeline turborag.png](NLP-project/Pipeline%20turborag.png)

---

## Highlights

- **Full LLM stack**: from BPE tokenization and transformer internals to KV-cache inference, LoRA/RLHF/DPO fine-tuning, and agent building
- **From-scratch pretraining**: GPT-2 pretrained from scratch with a custom wikizh tokenizer in A3
- **Real-model labs**: Qwen3-0.6B and GPT-2-mini fine-tuning, hh-rlhf preference learning, MMLU/math evaluation
- **RAG research project**: TurboRAG pipeline vs. standard RAG with full report and defense materials
