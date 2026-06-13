<div align="center">

# 🚀 PyDM — Python Download Manager

**A multi-threaded desktop download manager that demonstrates OS concepts**  
*Built with Python · tkinter · Flask · Chrome Extension*

![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-blue?style=flat-square)

</div>

---

## 📖 Overview

PyDM is a real, functional download manager built in Python that showcases core **Operating Systems** concepts through live demonstrations — from CPU scheduling algorithms to deadlock avoidance using the Banker's Algorithm.

It comes with:
- A **desktop GUI app** (`pydm_download_manager.py`) — tkinter-based, runs real downloads
- A **Chrome Extension** (`pydm_extension/`) — sends links directly to the running app
- A **React landing page** (`pydm-website.jsx`) — promotional/documentation site

---

## ✨ Features

| Feature | Description |
|---|---|
| 🧵 **Multi-threaded Downloads** | Each download runs in its own thread with pause/resume/cancel |
| 📅 **CPU Scheduling Modes** | FCFS, SJF, Priority, Round Robin, LJF — switchable at startup |
| 🔒 **Deadlock Avoidance** | Banker's Algorithm manages download slot allocation |
| 🔄 **Producer-Consumer** | Clipboard watcher feeds a bounded buffer of pending links |
| 📖 **Reader-Writer Lock** | Concurrent-safe task state dictionary |
| 💾 **Memory Allocation** | Best Fit / Worst Fit / Next Fit for slot assignment |
| 💿 **Disk Scheduling** | FCFS, SCAN, C-SCAN, LOOK chunk-fetch visualizer |
| 🎬 **YouTube Support** | Integrated `yt-dlp` for video/audio downloads |
| 🌐 **REST API** | Local Flask server on port `8765` for the Chrome extension |
| 💾 **Session Persistence** | Download queue saved on exit, restored on next launch |

---

## 🗂 OS Concepts Demonstrated

| Week | Topic | Where in Code |
|---|---|---|
| 4 | Process Life Cycle | Task states: `QUEUED → RUNNING → PAUSED → DONE` |
| 5 | CPU Scheduling | FCFS, SJF, Priority modes |
| 6 | Round Robin / LJF | Quantum-based time-slicing |
| 7 | Multithreading | One thread per download + thread panel UI |
| 9 | Deadlock Avoidance | Banker's Algorithm on slot allocation |
| 10 | Producer-Consumer | Clipboard watcher → bounded buffer |
| 10 | Reader-Writer | RW-lock on task state dict |
| 11 | Memory Allocation | Best/Worst/Next Fit for slot assignment |
| 12 | Disk Scheduling | FCFS / SCAN chunk fetch visualizer |
| 13 | C-SCAN / LOOK | Extended disk scheduling modes |

---

## 📁 Project Structure

```
pydm/
│
├── pydm_download_manager.py   # Main desktop app (Python / tkinter)
│
├── pydm_extension/            # Chrome Extension
│   ├── manifest.json
│   ├── popup.html
│   ├── popup.js
│   ├── background.js
│   └── icon*.png
│
├── pydm-website.jsx           # React landing page
│
├── requirements.txt           # Python dependencies
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.8+
- pip

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/MoazzamSharif/PyDM.git
cd PyDM

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
python pydm_download_manager.py
```

### Chrome Extension Setup

1. Open Chrome and navigate to `chrome://extensions/`
2. Enable **Developer mode** (top right toggle)
3. Click **Load unpacked** and select the `pydm_extension/` folder
4. Make sure `pydm_download_manager.py` is running in the background
5. Click the PyDM icon in your toolbar to send links directly to the app

---

## 🔧 Dependencies

| Package | Purpose |
|---|---|
| `requests` | HTTP downloads with progress tracking |
| `flask` | Local REST API server for the extension |
| `flask-cors` | CORS headers for browser extension requests |
| `yt-dlp` | YouTube / media site download support |
| `tkinter` | GUI (bundled with standard Python) |

Install all at once:

```bash
pip install requests flask flask-cors yt-dlp
```

---

## 🖥️ Screenshots

> *Desktop app with scheduling mode picker, active downloads, and OS concept panels.*

---

## 👤 Author

**Muhammad Ahmed Moazzam Sharif**  
GitHub: [@MoazzamSharif](https://github.com/MoazzamSharif)

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
