# ⚽ AI Football Analyst Platform

This platform is designed specifically for football analysts and coaches who want to use state-of-the-art AI to track players, identify teams, and generate tactical data without needing technical expertise in Docker or coding.

---

## ⚡ Easy Start (Windows)

We have simplified the setup so you can start analyzing your matches in just two steps.

### 1. Initial Setup
Double-click on **`setup.bat`**. 
*This will automatically install everything needed for the AI and the dashboard.*

### 2. Run the Platform
Double-click on **`run.bat`**. 
*This will open three windows: the API server, the AI worker, and the visual dashboard. Keep them open while you use the app.*

**Go to your browser and open:**
👉 **http://localhost:3000**

---

## 📂 Preparation (Important)

Before running the platform, ensure you have your AI models ready. Place these three files inside the `models/` folder:

1.  `football-player-detection.pt` (Tracks all players)
2.  `football-pitch-detection.pt` (Identifies the field lines)
3.  `football-ball-detection.pt` (Tracks the ball)

---

## 🚀 Key Features for Coaches

- **Automatic Team Detection:** The AI automatically groups players into two teams based on their jersey colors.
- **Tactical Radar:** See the real-time position of players on a 2D mini-map (radar).
- **Data Export:** Download your match data in **Excel (CSV)** or **JSON** formats for deeper tactical study.
- **Video & Image Support:** Upload recorded matches or single photos for instant analysis.

---

## 🛠️ Prerequisites

If you don't have these installed, please download them first:
- [Download Python 3.10+](https://www.python.org/downloads/)
- [Download Node.js 18+](https://nodejs.org/en/download/)

---
*Developed by [Akram](https://github.com/datawithakram) for the football community.*
