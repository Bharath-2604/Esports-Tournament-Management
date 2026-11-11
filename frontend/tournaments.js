const API = "https://esports-tournament-management.onrender.com";


// =====================================
// 1. SET MINIMUM TOURNAMENT DATE
// =====================================

const dateInput = document.getElementById("tournament_date");

const today = new Date();

const localToday =
    today.getFullYear() + "-" +
    String(today.getMonth() + 1).padStart(2, "0") + "-" +
    String(today.getDate()).padStart(2, "0");

dateInput.min = localToday;


// =====================================
// 2. LOAD TOURNAMENTS
// =====================================

async function loadTournaments() {

    const container =
        document.getElementById("tournamentsContainer");

    container.innerHTML = `
        <div class="tournaments-empty">
            Loading tournaments...
        </div>
    `;

    try {

        const response = await fetch(`${API}/tournaments`, {
            method: "GET",
            credentials: "include"
        });

        if (!response.ok) {
            throw new Error("Unable to retrieve tournaments.");
        }

        const tournaments = await response.json();

        container.innerHTML = "";

        if (!Array.isArray(tournaments) || tournaments.length === 0) {

            container.innerHTML = `
                <div class="tournaments-empty">
                    <div>🏆</div>
                    <h3>No Tournaments Scheduled</h3>
                    <p>Create your first tournament using the form above.</p>
                </div>
            `;

            return;
        }


        tournaments.forEach(tournament => {

            const card = document.createElement("div");

            card.className = "tournament-card";


            // Tournament icon
            const icon = document.createElement("div");

            icon.className = "tournament-card-icon";
            icon.textContent = "🏆";


            // Tournament status
            const status = document.createElement("span");

            status.className = "tournament-card-status";
            status.textContent = "SCHEDULED";


            // Tournament name
            const title = document.createElement("h3");

            title.textContent = tournament.tournament_name;


            // Game name
            const game = document.createElement("p");

            game.className = "tournament-game";

            game.textContent =
                "🎮 Game: " + tournament.game_name;


            // Tournament date
            const date = document.createElement("p");

            date.textContent =
                "📅 Date: " + tournament.tournament_date;


            // Tournament ID
            const id = document.createElement("p");

            id.className = "tournament-id";

            id.textContent =
                "Tournament ID: #" + tournament.tournament_id;


            card.append(
                icon,
                status,
                title,
                game,
                date,
                id
            );

            container.appendChild(card);

        });

    } catch (error) {

        console.error("Tournament loading error:", error);

        container.innerHTML = `
            <div class="tournaments-empty">
                Unable to load tournaments.
                Please check the Flask backend.
            </div>
        `;

    }
}


// =====================================
// 3. CREATE TOURNAMENT
// =====================================

const tournamentForm =
    document.getElementById("tournamentForm");

tournamentForm.addEventListener("submit", async function(event) {

    event.preventDefault();

    const message =
        document.getElementById("tournamentMessage");

    const submitButton =
        document.getElementById("tournamentSubmitBtn");


    const tournamentName =
        document.getElementById("tournament_name").value.trim();

    const gameName =
        document.getElementById("game_name").value;

    const tournamentDate =
        document.getElementById("tournament_date").value;


    // Validate input
    if (!tournamentName || !gameName || !tournamentDate) {

        message.textContent =
            "Please complete all tournament details.";

        message.style.color = "#ff7b91";

        return;
    }


    // Validate date
    if (tournamentDate < localToday) {

        message.textContent =
            "Please select today or a future date.";

        message.style.color = "#ff7b91";

        return;
    }


    const tournament = {

        tournament_name: tournamentName,

        game_name: gameName,

        tournament_date: tournamentDate

    };


    try {

        submitButton.disabled = true;

        submitButton.textContent = "Scheduling...";

        message.textContent = "";


        const response = await fetch(
            `${API}/create-tournament`,
            {
                method: "POST",

                credentials: "include",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify(tournament)
            }
        );


        const result = await response.json();


        if (!response.ok) {

            throw new Error(
                result.error ||
                result.message ||
                "Tournament creation failed."
            );

        }


        message.textContent =
            result.message || "Tournament scheduled successfully!";

        message.style.color = "#40e7a0";


        // Reset form
        tournamentForm.reset();


        // Refresh tournament list
        await loadTournaments();

    } catch (error) {

        console.error("Tournament creation error:", error);

        message.textContent = error.message;

        message.style.color = "#ff7b91";

    } finally {

        submitButton.disabled = false;

        submitButton.innerHTML =
            'Schedule Tournament <span>→</span>';

    }

});


// =====================================
// 4. INITIALIZE PAGE
// =====================================

loadTournaments();