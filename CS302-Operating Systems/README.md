# CS302-Operating Systems

[![SUSTech](https://img.shields.io/badge/SUSTech-CS302-blue)](https://www.sustech.edu.cn/)
[![Kernel](https://img.shields.io/badge/Kernel-xv6--riscv%20%7C%20SUSTechOS-orange)]()
[![Language](https://img.shields.io/badge/Language-C%20%7C%20RISC--V%20Assembly-green)]()
[![Status](https://img.shields.io/badge/Status-Completed-brightgreen)]()

> **CS302 Operating Systems — Complete Course Repository**
>
> Lecture slides, a 13-part xv6/RISC-V lab series, four kernel assignments, and the capstone Ext2 file-system project on SUSTechOS, plus review notes, mind maps, and defense Q&A collections.

---

## Overview

This repository records the learning process for SUSTech CS302 Operating Systems. The course follows the xv6-riscv teaching line: lectures build the theory (processes, virtual memory, scheduling, synchronization, file systems), while the lab series walks through the internals of an xv6-style kernel on RISC-V, from bare-metal boot to user processes, demand paging, and concurrency. Four assignments extend the SUSTechOS kernel with system calls, user-space access validation, copy-on-write, and CPU scheduling. The capstone project implements an **Ext2 file system** on top of the VFS and virtio-blk stack.

---

## Contents

| Module | Description | Resources |
|--------|-------------|-----------|
| **Lectures** | 13 lecture slides covering the complete course syllabus | [Lecture/](Lecture/) |
| **Labs** | 13-part xv6/RISC-V lab series + RISC-V reference manuals | [LAB/](LAB/) |
| **Assignments** | 4 kernel assignments on SUSTechOS (xv6-riscv) | [Assignment/](Assignment/) |
| **Course Project** | Ext2 file-system project with defense Q&A collections | [project-team_unknown/](project-team_unknown/) |
| **Review & Exams** | Mind maps, final review notes, exam study guide, quiz, past midterms | [思维导图/](思维导图/) · [final_review_notes.md](final_review_notes.md) · [os_exam_study_guide.md](os_exam_study_guide.md) |

---

## Lectures

| # | Topic | # | Topic |
|---|-------|---|-------|
| L01 | Course Introduction | L08 | CPU Scheduling |
| L02 | OS Basics | L09 | Synchronization |
| L03 | Processes | L10 | Deadlock |
| L04 | Address Translation | L11 | I/O and Storage |
| L05 | Paging | L12 | File System |
| L06 | Demand Paging | L13 | Operating System Security |
| L07 | Linux Memory Management | | |

## Lab Series (xv6 on RISC-V)

Lab 1 sets up the environment (Windows included) and covers Linux command-line basics; Lab 2 is the lab-series overview document. Labs 3–13 follow the xv6 kernel line bottom-up:

| Lab | Topic | Lab | Topic |
|-----|-------|-----|-------|
| Lab 1 | Linux basics & environment setup | Lab 8 | User process (`xv6lab-userprocess`) |
| Lab 2 | Lab-series overview (操作系统实验文档) | Lab 9 | Page fault & demand paging (`xv6lab-pagefault`) |
| Lab 3 | Bare-metal boot (`xv6lab-baremetal`) | Lab 10 | Synchronization & spinlock (`xv6lab-sync`) |
| Lab 4 | Trap, exception and interrupt | Lab 11 | CPU scheduling / round-robin (`xv6lab-scheduling`) |
| Lab 5 | Context switch & process (`xv6lab-contextswitch`) | Lab 12 | Data race (`xv6lab-sync2`) |
| Lab 6 | Paging (`xv6lab-paging`) | Lab 13 | Deadlock — AA / ABBA (`xv6lab-sync3`) |
| Lab 7 | User space (`xv6lab-userspace`) | | |

RISC-V privilege/ABI/SBI specifications and a Chinese RISC-V manual are collected under [LAB/os-riscv-refs/](LAB/os-riscv-refs/).

## Assignments

Four kernel assignments on **SUSTechOS** (a modified xv6-riscv, see [Assignment/A4/README.md](Assignment/A4/README.md)):

| Assignment | Topic | Key Evidence |
|------------|-------|--------------|
| A1 | no-MMU kernel init & system calls | `nommu_init.c`, `syscall_ids.h`, console/printf/trap/PLIC/timer |
| A2 | System calls & user-memory access validation | `test_uaccess.c` |
| A3 | Copy-on-Write | `cowtest.c` |
| A4 | CPU scheduling | `schedtest.c` |

Each assignment ships the kernel tree (`os/`), user programs (`user/`), `Makefile`, scripts, handin archive, and a report.

## Course Project — Ext2 File System

Based on SUSTechOS (a teaching OS derived from [xv6-riscv](https://github.com/mit-pdos/xv6-riscv)): implement an **Ext2 file system**, integrate it with the existing VFS and virtio-blk stack, and make it usable from user-space programs, validated by user-space score tests and benchmarks.

Defense preparation materials:

- [答辩100问.md](project-team_unknown/答辩100问.md) — 100 defense Q&As
- [答辩新增30问.md](project-team_unknown/答辩新增30问.md) — +30 bug-mining & defect-analysis Q&As
- [答辩补充50问.md](project-team_unknown/答辩补充50问.md) — +50 bug-mining & requirements-analysis Q&As
- [OS ext2 答辩新增 30 问（Bug 挖掘 + 缺陷分析）.pdf](OS%20ext2%20答辩新增%2030%20问（Bug%20挖掘%20+%20缺陷分析）.pdf), [OS ext2 答辩补充 50 问（Bug 挖掘 + 需求分析）.pdf](OS%20ext2%20答辩补充%2050%20问（Bug%20挖掘%20+%20需求分析）.pdf), [OS 答辩问题.pdf](OS%20答辩问题.pdf), [project答辩文档.docx](project答辩文档.docx)

---

## Review Resources

- **Mind maps** per lecture ([思维导图/](思维导图/)) — Lecture 1 through 13
- **Final review notes** — [final_review_notes.md](final_review_notes.md)
- **Exam study guide** — [os_exam_study_guide.md](os_exam_study_guide.md)
- **Past midterm papers** — [往届os midterm题目.pdf](往届os%20midterm题目.pdf), [Quiz.pdf](Quiz.pdf), [OS.pdf](OS.pdf)

---

## Highlights

- **Full-stack kernel learning path**: from bare-metal RISC-V boot to user processes, paging, demand paging, synchronization, and deadlock debugging
- **Four kernel assignments** extending xv6 with real-world features (COW, scheduling, uaccess)
- **Capstone Ext2 implementation** integrated with VFS + virtio-blk, with 180+ defense Q&As collected
- **Exam-ready materials**: per-lecture mind maps, final review notes, and past papers
