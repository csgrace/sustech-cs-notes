# SUSTech CS Notes

[![SUSTech](https://img.shields.io/badge/SUSTech-CS-blue)](https://www.sustech.edu.cn/)
[![Courses](https://img.shields.io/badge/Courses-12-orange)]()
[![Pages](https://img.shields.io/badge/GitHub%20Pages-live-brightgreen)](https://csgrace.github.io/sustech-cs-notes/)

> **SUSTech CS Notes — 课程笔记与项目合集**
>
> 魏宇晴的南方科技大学计算机系课程笔记与项目合集（合并自各课程仓库）：lectures, labs, assignments, projects, review materials, and defense Q&As across 12 courses.

**Live hub:** [csgrace.github.io/sustech-cs-notes](https://csgrace.github.io/sustech-cs-notes/)

---

## Overview

This monorepo consolidates 12 SUSTech courses into one browsable hub. Each course folder is self-contained with its own README describing the lectures, labs, assignments, and projects in detail. Three courses ship interactive GitHub Pages demos linked below.

## Online Projects

| Demo | Course |
|------|--------|
| [2048 Game](https://csgrace.github.io/sustech-cs-notes/CS109-Introduction%20to%20Computer%20Programming/) | CS109 — AI-powered 2048 with Expectimax |
| [CS209A Interactive Demos](https://csgrace.github.io/sustech-cs-notes/CS209A-Computer%20System%20Design%20and%20Applications%20A/docs/) | QQ Farm / Stack Overflow analysis |
| [CS307 Database Principles](https://csgrace.github.io/sustech-cs-notes/CS307-Database%20Principles/docs/) | Course project showcase |

## Course Directory

| Course | 中文名 | Highlights |
|--------|--------|------------|
| [CS109-Introduction to Computer Programming](CS109-Introduction%20to%20Computer%20Programming/) | 计算机程序设计基础 | Java Swing 2048 game + web AI (Expectimax) |
| [CS202-Computer Organization](CS202-Computer%20Organization/) | 计算机组成原理 | 5-stage pipelined RISC CPU on FPGA |
| [CS207-Digital Logic](CS207-Digital%20Logic/) | 数字逻辑 | FPGA range-hood controller (FSM + 10+ modules) |
| [CS209A-Computer System Design and Applications A](CS209A-Computer%20System%20Design%20and%20Applications%20A/) | 计算机系统设计及应用 A | JavaFX QQ Farm + Stack Overflow dashboard |
| [CS302-Operating Systems](CS302-Operating%20Systems/) | 操作系统 | xv6/RISC-V labs, COW & scheduling assignments, Ext2 project |
| [CS303-Artificial Intelligence](CS303-Artificial%20Intelligence/) | 人工智能 | Othello adversarial-search agent + ML pipeline |
| [CS305-Computer Networks](CS305-Computer%20Networks/) | 计算机网络 | DNS server, lab series, network project |
| [CS307-Database Principles](CS307-Database%20Principles/) | 数据库原理 | Full-stack database projects with docs site |
| [CS310-Natural Language Processing](CS310-Natural%20Language%20Processing/) | 自然语言处理 | 13 LLM labs, GPT-2 from scratch, TurboRAG project |
| [CS315-Computer Security](CS315-Computer%20Security/) | 计算机安全 | 12 attack/defense labs + OAuth 2.0 analysis |
| [CS340-Computer Ethics](CS340-Computer%20Ethics/) | 计算机伦理学 | AI fairness final project (bias benchmark & mitigation) |
| [EE205-Signals and Systems](EE205-Signals%20and%20Systems/) | 信号与系统 | mmWave passive motion detection project |

## Repository Structure

```
sustech-cs-notes/
|-- CS109-Introduction to Computer Programming/   # Java + web project
|-- CS202-Computer Organization/                  # Verilog CPU on FPGA
|-- CS207-Digital Logic/                          # FPGA range hood
|-- CS209A-Computer System Design and Applications A/
|-- CS302-Operating Systems/                      # xv6 labs + Ext2 project
|-- CS303-Artificial Intelligence/                # search agents + ML
|-- CS305-Computer Networks/                      # DNS + labs
|-- CS307-Database Principles/                    # full-stack DB projects
|-- CS310-Natural Language Processing/            # LLM labs + TurboRAG
|-- CS315-Computer Security/                      # security labs + OAuth project
|-- CS340-Computer Ethics/                        # ethics notes
|-- EE205-Signals and Systems/
|-- index.html                                    # hub page (GitHub Pages)
└── README.md
```

---

## Notes

- **Large files**: model weights and datasets are tracked with Git LFS or downloaded on demand (`hfd`), and each course folder's `.gitignore` keeps binaries out of the repo.
- **Language**: READMEs are written in English; course materials (slides, reports, defense notes) are mostly in Chinese as delivered.
- Each course folder contains its own detailed README — start there for lab instructions, project descriptions, and review resources.
