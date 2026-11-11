
const API = "https://esports-tournament-management.onrender.com";

// Safely display database values
function escapeHTML(value) {
    return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

// LOAD DASHBOARD
async function loadDashboard() {

    const message = document.getElementById("dashboardMessage");

    try {

        const response = await fetch(`${API}/dashboard`, {
            method: "GET",
            credentials: "include"
        });

        const data = await response.json();

        if (response.status === 401) {
            window.location.replace("login.html");
            return;
        }

        if (!response.ok) {
            throw new Error(data.error || "Unable to load dashboard.");
        }

        // PLAYER PROFILE
        document.getElementById("playerName").textContent =
            data.player.player_name;

        document.getElementById("playerId").textContent =
            data.player.player_id;

        document.getElementById("playerEmail").textContent =
            data.player.email;

        document.getElementById("welcomeUser").textContent =
            "Welcome back, " + data.player.player_name + "!";

        // STATISTICS
        document.getElementById("matchesPlayed").textContent =
            data.statistics.matches_played ?? 0;

        document.getElementById("totalPoints").textContent =
            data.statistics.total_points ?? 0;

        document.getElementById("teamsCount").textContent =
            data.statistics.teams_joined ?? 0;

        document.getElementById("tournamentsCount").textContent =
            data.statistics.tournaments_registered ?? 0;

        document.getElementById("leaderboardRank").textContent =
            data.statistics.leaderboard_rank ?? "--";

        // OTHER SECTIONS
        displayTeams(data.teams);
        displayTournaments(data.tournaments);
        displayRecentMatches(data.recent_matches);

        message.textContent = "";

    } catch (error) {

        console.error("Dashboard loading error:", error);

        message.textContent =
            error.message || "Unable to connect to the backend.";
    }
}

// DISPLAY TEAMS
function displayTeams(teams) {

    const container = document.getElementById("teamsContainer");

    if (!teams || teams.length === 0) {
        container.innerHTML =
            '<p class="empty-message">No teams joined yet. Explore teams to get started!</p>';
        return;
    }

    container.innerHTML = teams.map(team => `
        <div class="item-card">
            <div class="item-icon">🛡️</div>
            <div>
                <h3>${escapeHTML(team.team_name)}</h3>
                <p>Team ID: ${escapeHTML(team.team_id)}</p>
                <p>Game: ${escapeHTML(team.game_name)}</p>
            </div>
        </div>
    `).join("");
}

// DISPLAY TOURNAMENTS
function displayTournaments(tournaments) {

    const container = document.getElementById("tournamentsContainer");

    if (!tournaments || tournaments.length === 0) {
        container.innerHTML =
            '<p class="empty-message">You have not registered for any tournaments yet.</p>';
        return;
    }

    container.innerHTML = tournaments.map(tournament => `
        <div class="item-card">
            <div class="item-icon">🏆</div>
            <div>
                <h3>${escapeHTML(tournament.tournament_name)}</h3>
                <p>Tournament ID: ${escapeHTML(tournament.tournament_id)}</p>
                <p>Game: ${escapeHTML(tournament.game_name)}</p>
                <p>Date: ${escapeHTML(tournament.tournament_date)}</p>
            </div>
        </div>
    `).join("");
}

// DISPLAY RECENT MATCH RESULTS
function displayRecentMatches(matches) {

    const tableBody = document.getElementById("recentMatchesBody");

    if (!matches || matches.length === 0) {
        tableBody.innerHTML = `
            <tr>
                <td colspan="4">No match results available.</td>
            </tr>
        `;
        return;
    }

    tableBody.innerHTML = matches.map(match => `
        <tr>
            <td>#${escapeHTML(match.match_id)}</td>
            <td>${escapeHTML(match.tournament_name)}</td>
            <td>${escapeHTML(match.match_date)}</td>
            <td><span class="points-badge">${escapeHTML(match.points)}</span></td>
        </tr>
    `).join("");
}

// START DASHBOARD
document.addEventListener("DOMContentLoaded", loadDashboard);
