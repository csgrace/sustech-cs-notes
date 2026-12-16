# CS315-Computer Security

[![SUSTech](https://img.shields.io/badge/SUSTech-CS315-blue)](https://www.sustech.edu.cn/)
[![Topics](https://img.shields.io/badge/Topics-Memory%20%7C%20Web%20%7C%20Kernel%20%7C%20TEE-orange)]()
[![Status](https://img.shields.io/badge/Status-Completed-brightgreen)]()

> **CS315 Computer Security — Complete Course Repository**
>
> Twelve hands-on security labs spanning network sniffing, memory-corruption exploits, web attacks, kernel exploits, and TEE secure boot, plus an OAuth 2.0 security-analysis term project.

---

## Overview

This repository records the learning process for SUSTech CS315 Computer Security. The labs follow a classic attack/defense progression: network reconnaissance, buffer overflow, format string, scanning, Android app repackaging, web XSS, Nailgun attack and defense, Dirty COW, kernel security, ARM CCA secure boot, and return-to-libc. Each lab contains the instruction PDF, exploits/reports (as Markdown and PDF), and screenshots. The term project analyzes overly broad OAuth 2.0 permissions and proposes improvements.

---

## Contents

| Module | Description | Resources |
|--------|-------------|-----------|
| **Lectures** | Lab slides & lecture decks (TEE, return-to-libc, Nailgun defense, …) | [Lecture/](Lecture/) |
| **Labs** | 12 hands-on security labs with reports and exploits | [LAB/](LAB/) |
| **Course Project** | OAuth 2.0 permission analysis & improvement | [project/](project/) |

---

## Labs

| Lab | Topic | Lab | Topic |
|-----|-------|-----|-------|
| Lab 1 | Packet Sniffing and Wireshark (FTP capture) | Lab 7 | Nailgun Attack |
| Lab 2 | Buffer Overflow (shellcode, badfile) | Lab 8 | Nailgun Defense |
| Lab 3 | Format String | Lab 9 | Dirty COW |
| Lab 4 | Scanning and Reconnaissance | Lab 10 | Kernel Security |
| Lab 5 | DexLego — Android app analysis & repackaging | Lab 11 | ARM CCA Secure Boot |
| Lab 6 | Web XSS (Elgg) | Lab 12 | Return-to-libc |

Each lab folder ships the instruction PDF, the report (`.md` + `.pdf`), exploit code, and screenshots — e.g., [Lab2 BOF.c](LAB/lab2/BOF.c), [Lab9 cow_attack_code.c](LAB/lab9/cow_attack_code.c), [Lab11 report](LAB/lab11/Lab11%20report.md).

## Course Project — OAuth 2.0 权限过宽的分析与改进

Term project analyzing overly broad OAuth 2.0 permissions (经典漏洞模式 + 潜在危险行为) with proposal, mid-term and final defense slides, and a conference-style LaTeX template:

- [computer_security_proposal.pdf](project/computer_security_proposal.pdf) — project proposal
- [termproject-fall2026.pptx](project/termproject-fall2026.pptx) — project slides
- [计算机安全项目中期答辩.pptx](project/计算机安全项目中期答辩.pptx) — mid-term defense
- [最终答辩/](project/最终答辩/) — final defense materials
- [分析当前Oauth的潜在危险行为.md](project/分析当前Oauth的潜在危险行为.md) · [oauth-classic-vulnerabilities.md](project/oauth-classic-vulnerabilities.md) — analysis notes
- [conference-latex-template/](project/conference-latex-template/) — report template

---

## Highlights

- **Attack/defense pairs**: Nailgun attack (Lab 7) and its defense (Lab 8) back-to-back
- **Memory-corruption fundamentals**: buffer overflow, format string, return-to-libc with ASLR handling
- **Kernel-level labs**: Dirty COW, kernel security, and ARM CCA secure boot (TEE)
- **Mobile & web coverage**: Android repackaging (DexLego) and Elgg XSS
- **Complete documentation**: every lab ships instruction PDF + bilingual report + screenshots
