const API = "https://esports-tournament-management.onrender.com";

const matchForm = document.getElementById("matchForm");
const matchMessage = document.getElementById("matchMessage");
const resultsTable = document.getElementById("resultsTable");
const submitButton = document.getElementById("matchSubmitBtn");
const refreshButton = document.getElementById("refreshMatchesBtn");

const playerSelect = document.getElementById("player_id");
const tournamentSelect = document.getElementById("tournament_id");


// Show messages
function showMatchMessage(message, type = "") {
    matchMessage.textContent = message;
    matchMessage.className = "match-message";

    if (type) {
        matchMessage.classList.add(type);
    }
}


// Load players and tournaments
async function loadOptions() {
    try {
        const [playerResponse, tournamentResponse] =
            await Promise.all([
                fetch(`${API}/players`, {
                    credentials: "include"
                }),
                fetch(`${API}/tournaments`, {
                    credentials: "include"
                })
            ]);

        if (!playerResponse.ok || !tournamentResponse.ok) {
            throw new Error("Unable to load dropdown options.");
        }

        const players = await playerResponse.json();
        const tournaments = await tournamentResponse.json();

        playerSelect.innerHTML =
            '<option value="">Select Player</option>';

        tournamentSelect.innerHTML =
            '<option value="">Select Tournament</option>';

        players.forEach(player => {
            const option = document.createElement("option");

            option.value = player.player_id;
            option.textContent = player.player_name;

            playerSelect.appendChild(option);
        });

        tournaments.forEach(tournament => {
            const option = document.createElement("option");

            option.value = tournament.tournament_id;
            option.textContent = tournament.tournament_name;

            tournamentSelect.appendChild(option);
        });

    } catch (error) {
        console.error("Options loading error:", error);

        showMatchMessage(
            "Unable to load players or tournaments.",
            "error"
        );
    }
}


// Save match result
matchForm.addEventListener("submit", async function(event) {
    event.preventDefault();

    const tournamentId = tournamentSelect.value;
    const playerId = playerSelect.value;
    const matchDate = document.getElementById("match_date").value;
    const pointsValue = document.getElementById("points").value;

    if (!tournamentId || !playerId || !matchDate || pointsValue === "") {
        showMatchMessage("Please fill in all fields.", "error");
        return;
    }

    const result = {
        tournament_id: Number(tournamentId),
        match_date: matchDate,
        player_id: Number(playerId),
        points: Number(pointsValue)
    };

    try {
        submitButton.disabled = true;
        submitButton.textContent = "Saving...";

        showMatchMessage("Saving match result...");

        const response = await fetch(`${API}/add-result`, {
            method: "POST",
            credentials: "include",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(result)
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || data.message ||
                "Unable to save match result.");
        }

        showMatchMessage(
            data.message || "Match result saved successfully!",
            "success"
        );

        matchForm.reset();

        await loadResults();

    } catch (error) {
        console.error("Save result error:", error);

        showMatchMessage(error.message, "error");

    } finally {
        submitButton.disabled = false;
        submitButton.innerHTML =
            'Save Match Result <span>→</span>';
    }
});


// Display match results
async function loadResults() {
    try {
        resultsTable.innerHTML = `
            <tr>
                <td colspan="5" class="matches-table-message">
                    Loading results...
                </td>
            </tr>
        `;

        const response = await fetch(`${API}/results`, {
            credentials: "include"
        });

        if (!response.ok) {
            throw new Error("Unable to fetch match results.");
        }

        const results = await response.json();

        resultsTable.innerHTML = "";

        if (!Array.isArray(results) || results.length === 0) {
            resultsTable.innerHTML = `
                <tr>
                    <td colspan="5" class="matches-table-message">
                        No match results recorded yet.
                    </td>
                </tr>
            `;
            return;
        }

        results.forEach(result => {
            const row = document.createElement("tr");

            const values = [
                result.match_id,
                result.tournament_name,
                result.player_name,
                result.match_date,
                result.points
            ];

            values.forEach((value, index) => {
                const cell = document.createElement("td");

                cell.textContent =
                    value === null || value === undefined
                        ? "-"
                        : value;

                if (index === 4) {
                    cell.classList.add("match-points");
                }

                row.appendChild(cell);
            });

            resultsTable.appendChild(row);
        });

    } catch (error) {
        console.error("Results loading error:", error);

        resultsTable.innerHTML = `
            <tr>
                <td colspan="5" class="matches-table-message error">
                    Unable to load match results.
                </td>
            </tr>
        `;
    }
}


// Refresh button
refreshButton.addEventListener("click", loadResults);


// Initialize page
async function initializePage() {
    await loadOptions();
    await loadResults();
}

initializePage();