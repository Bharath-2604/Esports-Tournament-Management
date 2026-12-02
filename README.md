
# 🎮 Esports Arena – Tournament Management System

<p align="center">
  <b>One Platform. Endless Possibilities.</b>
</p>

<p align="center">
  A Full-Stack Web Application for Managing Esports Tournaments
</p>

<p align="center">
  <a href="https://esports-tournament-management.netlify.app/">
    🌐 Live Demo
  </a>
  &nbsp; | &nbsp;
  <a href="https://github.com/Bharath-2604/Esports-Tournament-Management">
    💻 GitHub Repository
  </a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/HTML5-orange?style=for-the-badge&logo=html5&logoColor=white" />
  <img src="https://img.shields.io/badge/CSS3-blue?style=for-the-badge&logo=css3&logoColor=white" />
  <img src="https://img.shields.io/badge/JavaScript-yellow?style=for-the-badge&logo=javascript&logoColor=black" />
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Flask-black?style=for-the-badge&logo=flask&logoColor=white" />
  <img src="https://img.shields.io/badge/Oracle-F80000?style=for-the-badge&logo=oracle&logoColor=white" />
</p>

---

## 📌 About the Project

**Esports Arena – Tournament Management System** is a full-stack web application developed to simplify and organize esports tournament activities.

The platform provides a centralized environment where players can register, create teams, participate in tournaments, manage matches and track rankings through a leaderboard.

The main objective of this project is to make esports tournament management more organized, accessible and efficient through a user-friendly web application.

## ✨ Key Features

- 👤 **Player Registration:** Allows players to register and manage their accounts.
- 👥 **Team Management:** Create and manage esports teams.
- 🏆 **Tournament Management:** Organize and manage esports tournaments.
- 🎯 **Match Management:** Manage match schedules and results.
- 📊 **Leaderboard:** Display player rankings and performance.
- 🔐 **User Authentication:** Login and registration functionality.
- 📋 **Player Dashboard:** Provides access to player-related activities.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| HTML5 | Frontend Structure |
| CSS3 | Styling and Responsive Design |
| JavaScript | Frontend Functionality |
| Python | Backend Development |
| Flask | Backend Framework and API |
| Oracle FreeSQL | Database Management |
| Git | Version Control |
| GitHub | Source Code Management |
| Netlify | Frontend Deployment |

## 🏗️ System Architecture

The application follows a three-tier architecture consisting of the frontend, backend and database.

```text
              USER
                |
                v
       +------------------+
       |     FRONTEND     |
       |   HTML / CSS /   |
       |    JavaScript    |
       +------------------+
                |
             HTTP API
                |
                v
       +------------------+
       |      BACKEND     |
       |   Python Flask   |
       +------------------+
                |
           Database
          Connection
                |
                v
       +------------------+
       |     DATABASE     |
       |  Oracle FreeSQL  |
       +------------------+
```

### Architecture Components

- **Frontend:** Provides the user interface and interacts with the backend through API requests.
- **Backend:** Handles application logic and processes frontend requests using Flask.
- **Database:** Stores and manages player, game, tournament, registration and match information using Oracle FreeSQL.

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

The project uses **Oracle FreeSQL** for database management.

The main database tables include:

| Table Name | Description |
|---|---|
| PLAYERS | Stores player information |
| GAMES | Stores game details |
| TOURNAMENTS | Stores tournament information |
| REGISTRATIONS | Maintains tournament registrations |
| MATCHES | Stores match details |
| MATCH_RESULTS | Maintains match results |

These tables help maintain structured information and relationships between players, games, tournaments and matches.

## ⚙️ Installation and Setup

Follow these steps to run the project locally.

### 1. Clone the Repository

```bash
git clone https://github.com/Bharath-2604/Esports-Tournament-Management.git
```

### 2. Navigate to the Project Directory

```bash
cd Esports-Tournament-Management
```

### 3. Create a Virtual Environment

```bash
python3 -m venv .venv
```

### 4. Activate the Virtual Environment

For macOS / Linux:

```bash
source .venv/bin/activate
```

For Windows:

```bash
.venv\Scripts\activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure Environment Variables

Create a `.env` file in the project directory and configure your Oracle database connection credentials.

**Important:** Never upload your database passwords, credentials or secret environment variables to GitHub.

### 7. Start the Flask Backend

```bash
python3 backend/server.py
```

### 8. Run the Frontend

Open the `frontend/index.html` file using your browser or VS Code Live Server.

Make sure the frontend API configuration points to your running backend.

## 🚀 Deployment

The application is deployed online with separate frontend and backend hosting.

| Component | Technology | Deployment |
|---|---|---|
| Frontend | HTML, CSS, JavaScript | Netlify |
| Backend | Python Flask | Online Backend Hosting |
| Database | Oracle FreeSQL | Oracle Cloud Database |

### 🌐 Live Application

**Frontend:**

https://esports-tournament-management.netlify.app/

**Backend:**

[Add your backend deployment URL here]

**GitHub Repository:**

https://github.com/Bharath-2604/Esports-Tournament-Management

## 🔮 Future Enhancements

- Automated tournament bracket generation.
- Real-time match score updates.
- Advanced player performance analytics.
- Enhanced administrator dashboard.
- Improved tournament scheduling.
- Additional security and authentication features.

## 🎯 Project Objectives

- Simplify esports tournament organization.
- Maintain player and team information.
- Manage tournament schedules and match results.
- Provide leaderboard and ranking information.
- Improve the efficiency of esports tournament management.

## 👨‍💻 Developer

**Bharath Konapala**

Computer Science and Engineering

Gayatri Vidya Parishad College for PG and Degree Courses (A)

## 📜 License

This project is developed for educational purposes.

---

<p align="center">
  ⭐ If you find this project interesting, consider giving this repository a star!
</p>

<p align="center">
  <b>Built with ❤️ and passion for technology.</b>
</p>
