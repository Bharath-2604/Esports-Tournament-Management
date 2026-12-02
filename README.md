
# 🎮 Esports Arena – Tournament Management System

<p align="center">
  <b>One Platform. Endless Possibilities.</b>
</p>

<p align="center">
  <a href="https://esports-tournament-management.netlify.app/">
    🌐 Live Demo
  </a>
  |
  <a href="https://github.com/Bharath-2604/Esports-Tournament-Management">
    💻 GitHub Repository
  </a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/HTML5-orange?style=for-the-badge&logo=html5&logoColor=white">
  <img src="https://img.shields.io/badge/CSS3-blue?style=for-the-badge&logo=css3&logoColor=white">
  <img src="https://img.shields.io/badge/JavaScript-yellow?style=for-the-badge&logo=javascript&logoColor=black">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white">
  <img src="https://img.shields.io/badge/Flask-black?style=for-the-badge&logo=flask">
  <img src="https://img.shields.io/badge/Oracle-F80000?style=for-the-badge&logo=oracle&logoColor=white">
</p>

## 📌 About the Project

**Esports Arena** is a web-based Esports Tournament Management System developed to simplify and organize esports tournament activities.

The platform provides a centralized environment where players can register, create teams, explore tournaments, manage matches and track rankings through a leaderboard.

The main objective is to make esports tournament management more organized, accessible and efficient.

## ✨ Features

- 👤 **Player Registration:** Register and manage player accounts.
- 🛡️ **Team Management:** Create teams and bring players together.
- 🏆 **Tournament Management:** Explore and participate in tournaments.
- 🎯 **Match Management:** View match schedules and results.
- 📊 **Leaderboard:** Track player rankings and points.
- 🔐 **Authentication:** Login and registration functionality.
- 📋 **Player Dashboard:** Access personal esports activities.

## 🛠️ Tech Stack

| Technology | Usage |
|---|---|
| HTML5 | Frontend Structure |
| CSS3 | Styling and Layout |
| JavaScript | Frontend Functionality |
| Python | Backend Development |
| Flask | Backend Framework |
| Oracle FreeSQL | Database |
| Git & GitHub | Version Control |
| Netlify | Frontend Deployment |

## 🏗️ Project Architecture

The application follows a frontend-backend-database architecture.

```text
           USER
             |
             v
       FRONTEND
     HTML / CSS / JS
             |
             v
       FLASK BACKEND
          Python
             |
             v
       ORACLE DATABASE
          FreeSQL
```

## 📂 Project Structure

```text
Esports-Tournament-Management/
│
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
│
├── backend/
│   └── server.py
│
├── requirements.txt
├── .gitignore
└── README.md
```

## 🗄️ Database Design

The project uses Oracle FreeSQL for database management.

Main database tables:

- PLAYERS
- GAMES
- TOURNAMENTS
- REGISTRATIONS
- MATCHES
- MATCH_RESULTS

These tables help organize player information, game details, tournament registrations and match results.

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Bharath-2604/Esports-Tournament-Management.git
```

### 2. Navigate to the project folder

```bash
cd Esports-Tournament-Management
```

### 3. Create a virtual environment

```bash
python3 -m venv .venv
```

### 4. Activate the environment

Mac/Linux:

```bash
source .venv/bin/activate
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure environment variables

Create a `.env` file and configure your Oracle database connection credentials.

Never upload database passwords or secret credentials to GitHub.

### 7. Run the backend

```bash
python3 backend/server.py
```

Open the frontend using VS Code Live Server or your configured hosting environment.

## 🚀 Deployment

The frontend is deployed using Netlify.

🌐 **Live Application:**
https://esports-tournament-management.netlify.app/

💻 **Source Code:**
https://github.com/Bharath-2604/Esports-Tournament-Management

## 🔮 Future Enhancements

- Automated tournament bracket generation.
- Real-time match updates.
- Advanced player performance analytics.
- Improved admin dashboard.
- Enhanced tournament management features.

## 👨‍💻 Developer

**Bharath Konapala**

Computer Science and Engineering

Gayatri Vidya Parishad College for PG and Degree Courses (A)

## 🎯 Project Goal

To provide an organized digital platform for managing esports players, teams, tournaments and match results in one place.

---

<p align="center">
  ⭐ If you find this project interesting, consider giving the repository a star!
</p>

<p align="center">
  <b>Built with ❤️ and passion for technology.</b>
</p>
