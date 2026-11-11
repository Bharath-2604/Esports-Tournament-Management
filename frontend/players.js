const API = "https://esports-tournament-management.onrender.com";

async function loadPlayers() {

    const tableBody = document.querySelector("#playersTable tbody");
    const message = document.getElementById("playersMessage");

    tableBody.innerHTML = `
        <tr>
            <td colspan="3" class="players-loading">
                Loading registered players...
            </td>
        </tr>
    `;

    try {

        const response = await fetch(`${API}/players`, {
            method: "GET",
            credentials: "include"
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Unable to load players.");
        }

        tableBody.innerHTML = "";

        if (!Array.isArray(result) || result.length === 0) {

            tableBody.innerHTML = `
                <tr>
                    <td colspan="3" class="players-loading">
                        No registered players found.
                    </td>
                </tr>
            `;

            return;
        }

        result.forEach(player => {

            const row = document.createElement("tr");

            const idCell = document.createElement("td");
            idCell.textContent = player.player_id;

            const nameCell = document.createElement("td");
            nameCell.textContent = player.player_name;

            const emailCell = document.createElement("td");
            emailCell.textContent = player.email;

            row.appendChild(idCell);
            row.appendChild(nameCell);
            row.appendChild(emailCell);

            tableBody.appendChild(row);

        });

    } catch (error) {

        console.error("Players loading error:", error);

        tableBody.innerHTML = `
            <tr>
                <td colspan="3" class="players-loading">
                    Unable to load player records.
                </td>
            </tr>
        `;

        if (message) {
            message.textContent =
                "Please check whether the Flask backend is running.";
        }

    }
}

loadPlayers();