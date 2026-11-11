const API = "https://esports-tournament-management.onrender.com";

const leaderboardTable =
    document.getElementById("leaderboardTable");

const topPlayer =
    document.getElementById("topPlayer");

const leaderboardMessage =
    document.getElementById("leaderboardMessage");

const refreshButton =
    document.getElementById("refreshLeaderboard");


// Load and calculate leaderboard
async function loadLeaderboard() {

    try {
        leaderboardTable.innerHTML = `
            <tr>
                <td colspan="4" class="leaderboard-table-message">
                    Loading leaderboard...
                </td>
            </tr>
        `;

        topPlayer.textContent = "Calculating player rankings...";
        leaderboardMessage.textContent = "";

        const response = await fetch(`${API}/results`, {
            credentials: "include"
        });

        if (!response.ok) {
            throw new Error("Unable to fetch match results.");
        }

        const results = await response.json();

        leaderboardTable.innerHTML = "";
        topPlayer.innerHTML = "";

        if (!Array.isArray(results) || results.length === 0) {

            leaderboardTable.innerHTML = `
                <tr>
                    <td colspan="4" class="leaderboard-table-message">
                        No match results available yet.
                    </td>
                </tr>
            `;

            topPlayer.textContent =
                "No player rankings available yet.";

            return;
        }


        // Calculate player points and matches
        const playerStats = {};

        results.forEach(result => {

            const id = result.player_id;

            if (id === undefined || id === null) {
                return;
            }

            if (!playerStats[id]) {

                playerStats[id] = {
                    player_id: id,
                    player_name: result.player_name,
                    total_points: 0,
                    matches: new Set()
                };
            }

            playerStats[id].total_points +=
                Number(result.points) || 0;

            playerStats[id].matches.add(result.match_id);
        });


        // Convert object into an array
        const rankings = Object.values(playerStats).map(player => ({

            player_id: player.player_id,
            player_name: player.player_name,
            total_points: player.total_points,
            matches_played: player.matches.size

        }));


        // Sort by highest points
        rankings.sort((a, b) =>

            b.total_points - a.total_points ||

            a.player_name.localeCompare(b.player_name)

        );


        // Display rankings
        rankings.forEach((player, index) => {

            const row = document.createElement("tr");

            if (index === 0) {
                row.classList.add("rank-first");
            } else if (index === 1) {
                row.classList.add("rank-second");
            } else if (index === 2) {
                row.classList.add("rank-third");
            }

            // Rank cell
            const rankCell = document.createElement("td");

            const rankBadge = document.createElement("span");
            rankBadge.className = "rank-badge";

            if (index === 0) {
                rankBadge.textContent = "🥇 1";
            } else if (index === 1) {
                rankBadge.textContent = "🥈 2";
            } else if (index === 2) {
                rankBadge.textContent = "🥉 3";
            } else {
                rankBadge.textContent = index + 1;
            }

            rankCell.appendChild(rankBadge);


            // Player name
            const nameCell = document.createElement("td");
            nameCell.textContent = player.player_name;


            // Matches played
            const matchesCell = document.createElement("td");
            matchesCell.textContent = player.matches_played;


            // Total points
            const pointsCell = document.createElement("td");
            pointsCell.className = "leaderboard-points";
            pointsCell.textContent = player.total_points;


            row.append(
                rankCell,
                nameCell,
                matchesCell,
                pointsCell
            );

            leaderboardTable.appendChild(row);

        });


        // Display top player
        const winner = rankings[0];

        const winnerIcon = document.createElement("div");
        winnerIcon.className = "top-player-trophy";
        winnerIcon.textContent = "🏆";

        const winnerDetails = document.createElement("div");
        winnerDetails.className = "top-player-details";

        const winnerLabel = document.createElement("span");
        winnerLabel.className = "top-player-label";
        winnerLabel.textContent = "CURRENT TOP PLAYER";

        const winnerName = document.createElement("h2");
        winnerName.textContent = winner.player_name;

        const winnerDescription = document.createElement("p");
        winnerDescription.textContent =
            "Leading the leaderboard with an outstanding performance.";

        winnerDetails.append(
            winnerLabel,
            winnerName,
            winnerDescription
        );


        const winnerStats = document.createElement("div");
        winnerStats.className = "top-player-stats";

        const pointsBox = document.createElement("div");
        pointsBox.className = "top-player-stat";

        const pointsValue = document.createElement("strong");
        pointsValue.textContent = winner.total_points;

        const pointsLabel = document.createElement("span");
        pointsLabel.textContent = "TOTAL POINTS";

        pointsBox.append(pointsValue, pointsLabel);


        const matchesBox = document.createElement("div");
        matchesBox.className = "top-player-stat";

        const matchesValue = document.createElement("strong");
        matchesValue.textContent = winner.matches_played;

        const matchesLabel = document.createElement("span");
        matchesLabel.textContent = "MATCHES PLAYED";

        matchesBox.append(matchesValue, matchesLabel);


        winnerStats.append(pointsBox, matchesBox);

        topPlayer.append(
            winnerIcon,
            winnerDetails,
            winnerStats
        );


    } catch (error) {

        console.error("Leaderboard error:", error);

        leaderboardTable.innerHTML = `
            <tr>
                <td colspan="4" class="leaderboard-table-message error">
                    Unable to load leaderboard.
                </td>
            </tr>
        `;

        topPlayer.textContent =
            "Unable to connect to Flask server.";

        leaderboardMessage.textContent =
            error.message;

    }
}


// Refresh leaderboard
refreshButton.addEventListener("click", loadLeaderboard);


// Initialize
loadLeaderboard();