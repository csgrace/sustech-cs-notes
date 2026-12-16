# EE205 Project - Motion Detection via Communication Signals

[![SUSTech](https://img.shields.io/badge/SUSTech-EE205-orange?style=flat-square&logo=data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCI+PHBhdGggZD0iTTEyIDJMMTMuMDkgOC4yNkwyMCA5TDEzLjA5IDE1Ljc0TDEyIDIyTDEwLjkxIDE1Ljc0TDQgOUwxMC45MSA4LjI2TDEyIDJaIiBmaWxsPSIjRkZGRkZGIi8+PC9zdmc+)](https://www.sustech.edu.cn/)
[![Language](https://img.shields.io/badge/MATLAB-R2023a-blue?style=flat-square&logo=mathworks)](https://www.mathworks.com/)
[![Course](https://img.shields.io/badge/Course--Code-EE205-green?style=flat-square)](#)
[![Status](https://img.shields.io/badge/Status-Completed-success?style=flat-square)](#)

> EE205 Signals and Systems — Passive Motion Detection using mmWave Communication Signals

This project implements a complete signal processing pipeline that leverages ambient mmWave communication signals to detect moving objects without dedicated radar hardware. The system extracts Doppler shifts and signal cross-correlation features to estimate target velocity and position in a passive radar configuration.

---

## Performance

| Method | Description | Application |
|--------|-------------|-------------|
| **Time-domain Processing** | Digital down-conversion, FIR filtering, signal correlation | Baseband conversion & noise reduction |
| **Frequency-domain Processing** | FFT spectrum analysis, Doppler estimation, spectrograms | Motion signature extraction |
| **Advanced Improvements** | Complex mixing, bidirectional filtering, interpolation | Image rejection & resolution boost |

---

## Architecture

```
+-------------------------------------------------------------------+
|                   Signal Processing Pipeline                       |
+-------------------------------------------------------------------+
                                                                    |
    +----------------+     +----------------+     +----------------+
    |  mmWave         | --> |  Digital Down   | --> |  FIR Low-pass  |
    |  Signal Input   |     |  Conversion     |     |  Filter        |
    +----------------+     +----------------+     +----------------+
                                                           |
                                                           v
    +----------------+     +----------------+     +----------------+
    |  Doppler        | <-- |  Cross-        | <-- |  Baseband      |
    |  Estimation     |     |  correlation   |     |  Signal        |
    +----------------+     +----------------+     +----------------+
           |
           v
    +----------------+     +----------------+
    |  Time-Doppler   | --> |  Motion        |
    |  Spectrogram    |     |  Detection     |
    +----------------+     +----------------+
```

---

## Repository Structure

```
Motion-detection-via-communication-signals/
|-- 基于通信信号的运动检测/
|   |-- project2.mlx       # MATLAB Live Script — full implementation with inline results
|   |-- project2.pdf       # Project report with figures, analysis, and results
|
|-- Passive_Motion_Detection_via_mmWave_Communication_System.pdf  # Research paper
|-- Tutorial_Passive_radar_tutorial.pdf                             # Tutorial reference
|-- Project2-passive rador.pdf                                      # Project description
|
|-- .gitattributes
|-- README.md
```

---

## Techniques Covered

### 1. Time-domain Processing
- Digital down-conversion (DDC)
- FIR low-pass filtering
- Signal cross-correlation for delay estimation

### 2. Frequency-domain Processing
- FFT spectrum analysis
- Doppler spectrum estimation
- Time-Doppler maps with spectrograms (STFT)

### 3. Advanced Improvements
- **Complex mixing** — removes image frequency components
- **Bidirectional filtering (`filtfilt`)** — zero-phase distortion
- **High-resolution STFT with overlap tuning** — finer time-frequency analysis
- **Interpolation** — enhanced precision in time-Doppler analysis

---

## Quick Start

```bash
git clone https://github.com/csgrace/Motion-detection-via-communication-signals.git
cd Motion-detection-via-communication-signals/基于通信信号的运动检测
```

1. Open `project2.mlx` in MATLAB (R2023a or later)
2. Ensure all reference PDFs are in the parent directory
3. Run sections sequentially to visualize:
   - Time-domain & frequency-domain signal plots
   - Filtered vs. unfiltered signal comparison
   - Doppler spectrum across sliding time windows
   - High-resolution time-Doppler spectrograms

---

## Example Outputs

- Time-domain & frequency-domain waveform plots
- Filtered vs. unfiltered signal comparison
- Doppler spectrums across different time windows
- High-resolution time-Doppler spectrograms
- Motion detection result visualization

---

## Applications

| Domain | Use Case |
|--------|----------|
| Radar Systems | Passive target detection & tracking |
| Wireless Communication | Channel estimation & optimization |
| Intelligent Transportation | Traffic monitoring & vehicle tracking |
| Health Monitoring | Gesture & movement sensing with wearables |

---

## Technologies

| Tool | Usage |
|------|-------|
| **MATLAB R2023a** | Signal processing, visualization, live scripting |
| **Signal Processing Toolbox** | FIR filter design, FFT, spectrogram analysis |
| **DSP System Toolbox** | Cross-correlation, down-conversion algorithms |

---

## Highlights

| Feature | Description |
|---------|-------------|
| **Digital Down Conversion** | Shifts high-frequency mmWave signals to baseband for efficient processing |
| **FIR Low-pass Filter** | Suppresses out-of-band interference while preserving signal integrity |
| **Cross-correlation** | Measures signal similarity and time delay via Ambiguity Function |
| **Doppler Spectrum Analysis** | Visualizes frequency shifts caused by moving targets |
| **High-resolution STFT** | Time-Doppler spectrograms with overlap tuning for precise motion tracking |
