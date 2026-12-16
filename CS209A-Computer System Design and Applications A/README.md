# CS209A — Computer System Design and Applications A

[![SUSTech](https://img.shields.io/badge/SUSTech-CS209A-blue)](https://www.sustech.edu.cn/)
[![Language](https://img.shields.io/badge/Language-Java-orange)](https://www.java.com/)
[![Platform](https://img.shields.io/badge/Platform-JavaFX%20%7C%20Web-green)](https://openjfx.io/)
[![Status](https://img.shields.io/badge/Status-Completed-brightgreen)]()

> **CS209A course repository**
>
> A consolidated collection of lecture materials, laboratory work, assignments, review resources, and course projects for Computer System Design and Applications A. It covers core Java development topics from the JVM and generics to JavaFX, networking, concurrency, and Java EE.

**Live demo:** [csgrace.github.io/CS209A](https://csgrace.github.io/CS209A/)

---

## Overview

This repository records the learning process for CS209A. In addition to course documents and implementation exercises, it includes two practical showcases:

- **Assignment 2 — QQ Farm:** a JavaFX game prototype focused on GUI design, event handling, and game-state updates.
- **Final Project — Stack Overflow Analysis Dashboard:** a static interactive dashboard for exploring Java-related Stack Overflow topics, tag relationships, concurrency pitfalls, and question solvability.

---

## Contents

| Module | Description | Resources |
|--------|-------------|-----------|
| **Lectures** | Slides and notes covering the complete course syllabus | [lecture/](lecture/) |
| **Labs** | Practice materials and source code for hands-on exercises | [lab/](lab/) |
| **Assignments** | Assignment specifications, submissions, and demos | [assignment/](assignment/) |
| **Course Project** | Final-project materials, datasets, and dashboard demo | [project/CS209A_project/](project/CS209A_project/) |
| **Assessment & Review** | Quiz paper and Chinese review notes | [Quiz](CS209A%2024Fall%20Java2%20Quiz.pdf) · [Review Notes](复习笔记.pdf) |

---

## Learning Topics

- **Java Fundamentals:** generics, collections, lambda expressions, streams, I/O, and reflection
- **Runtime & Performance:** JVM internals, garbage collection, and benchmarking
- **Concurrent Programming:** multithreading, synchronization, networking, and sockets
- **GUI Development:** JavaFX layouts, FXML, event handling, and MVC-oriented design
- **Application Development:** Java EE, Spring, testing, and practical project development

---

## Repository Structure

```text
CS209A/
├── assignment/
│   ├── assignment1/                         # Assignment 1 materials
│   └── assignment2/
│       └── CS209A_2025Fall_Assignment2-main/ # JavaFX QQ Farm demo
├── docs/                                    # GitHub Pages dashboard
├── lab/                                     # Laboratory materials and exercises
├── lecture/                                 # Lecture slides and notes
├── project/
│   └── CS209A_project/                      # Final project assets and datasets
├── CS209A 24Fall Java2 Quiz.pdf             # Course quiz
├── 复习笔记.pdf                              # Chinese review notes
└── README.md
```

---

## Assignment Showcase — QQ Farm

The Assignment 2 demo is a small JavaFX game prototype that demonstrates:

- FXML-based board layout and image resources
- Java game logic and JavaFX UI event handling
- A simple game lifecycle: initialization, operation validation, board update, and completion

| Component | Responsibility |
|-----------|----------------|
| `Application.java` | Application entry point |
| `Game.java` | Game logic and state management |
| `Controller.java` | JavaFX UI interactions and events |
| `board.fxml` | Game-board layout |
| `resources/` | Board image assets |

![QQ Farm assignment demo](assignment2.jpg)

For implementation details, see [the Assignment 2 README](assignment/assignment2/CS209A_2025Fall_Assignment2-main/README.md).

---

## Project Showcase — Stack Overflow Analysis Dashboard

The final project presents a dashboard concept for analyzing Java-related Stack Overflow data. The GitHub Pages demo includes:

- Topic trends over time
- Tag co-occurrence analysis
- Multithreading pitfall exploration
- Question-solvability analysis

![Stack Overflow Analysis Dashboard](project_screenshot.jpg)

- **Online demo:** [csgrace.github.io/CS209A](https://csgrace.github.io/CS209A/)
- **Project materials:** [project/CS209A_project/](project/CS209A_project/)
- **Dashboard source:** [docs/](docs/)

---

## Tech Stack

| Area | Technology |
|------|------------|
| **Course Language** | Java |
| **GUI Assignment** | JavaFX, FXML |
| **Build Tool** | Maven |
| **Dashboard** | HTML, CSS, Vanilla JavaScript |
| **Data Visualization** | Static JSON data and browser-side rendering |

### Assignment 2 Environment

| Dependency | Version |
|------------|---------|
| OpenJDK | 22 / 22.0.2 |
| JavaFX FXML | 22.0.1 |
| JavaFX Controls | 22.0.1 |
| Maven | 3.8.5 |

---

## Getting Started

### View the Course Materials

Browse the directories listed in [Contents](#contents) directly on GitHub. PDFs can be viewed online or downloaded locally.

### Run the Assignment 2 Demo

1. Install OpenJDK 22 and Maven 3.8.5 or later.
2. Open the assignment directory:

```bash
cd assignment/assignment2/CS209A_2025Fall_Assignment2-main
```

3. Build and run the JavaFX application with Maven:

```bash
mvn clean javafx:run
```

> If JavaFX is not resolved automatically in your environment, confirm that Maven can download the dependencies declared in `pom.xml`.

### View the Dashboard

Open [docs/index.html](docs/index.html) in a modern browser, or visit the [online demo](https://csgrace.github.io/CS209A/).

