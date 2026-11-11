const API = "https://esports-tournament-management.onrender.com";

let playersList = [];
let teamsList = [];
let tournamentsList = [];
let currentUser = null;


// =====================================
// API HELPER
// =====================================

async function apiRequest(url, options = {}) {

    const response = await fetch(`${API}${url}`, {
        credentials: "include",
        ...options,
        headers: {
            ...(options.headers || {})
        }
    });

    const result = await response.json().catch(() => ({}));

    if (!response.ok) {
        throw new Error(
            result.error || result.message || "Something went wrong."
        );
    }

    return result;
}


// =====================================
// 1. LOAD LOGGED-IN USER
// =====================================

async function loadCurrentUser() {

    const roleMessage = document.getElementById("roleMessage");

    try {

        currentUser = await apiRequest("/current-user");

        const role = String(currentUser.player_role || "").toUpperCase();

        if (role === "CAPTAIN") {

            roleMessage.textContent =
                "👑 Logged in as CAPTAIN — You can create and manage your team.";

            document.getElementById("createTeamSection").hidden = false;

        } else if (role === "MEMBER") {

            roleMessage.textContent =
                "🎮 Logged in as MEMBER — You can join an existing team.";

            document.getElementById("createTeamSection").hidden = true;

        } else {

            throw new Error("Your account role could not be identified.");

        }

    } catch (error) {

        roleMessage.textContent =
            "Please log in to access team management.";

        document.getElementById("createTeamSection").hidden = true;

        currentUser = null;

        console.error("User loading error:", error);
    }
}


// =====================================
// 2. LOAD REGISTERED PLAYERS
// =====================================

async function loadPlayers() {

    const memberList = document.getElementById("memberList");

    try {

        playersList = await apiRequest("/players");

        memberList.innerHTML = "";

        const members = playersList.filter(player => {

            const isMember =
                String(player.player_role || "").toUpperCase() === "MEMBER";

            const isCurrentUser =
                currentUser &&
                Number(player.player_id) === Number(currentUser.player_id);

            return isMember && !isCurrentUser;

        });

        if (!members.length) {

            memberList.textContent =
                "No eligible members are available yet.";

            return;
        }

        members.forEach(player => {

            const label = document.createElement("label");
            label.className = "team-member-option";

            const checkbox = document.createElement("input");
            checkbox.type = "checkbox";
            checkbox.value = player.player_id;
            checkbox.className = "team-member";

            const name = document.createElement("span");
            name.textContent = player.player_name;

            label.append(checkbox, name);
            memberList.appendChild(label);

        });

    } catch (error) {

        console.error("Player loading error:", error);

        memberList.textContent = "Unable to load registered players.";
    }
}


// =====================================
// 3. LOAD TOURNAMENTS
// =====================================

async function loadTournaments() {

    try {

        tournamentsList = await apiRequest("/tournaments");

    } catch (error) {

        console.error("Tournament loading error:", error);

        tournamentsList = [];
    }
}


// =====================================
// 4. LOAD REGISTERED TEAMS
// =====================================

async function loadTeams() {

    const container = document.getElementById("teamsContainer");

    container.innerHTML = `
        <div class="teams-empty">Loading registered teams...</div>
    `;

    try {

        teamsList = await apiRequest("/teams");

        container.innerHTML = "";

        if (!teamsList.length) {

            container.innerHTML = `
                <div class="teams-empty">
                    <div>🛡️</div>
                    <h3>No Teams Created Yet</h3>
                    <p>Teams will appear here after they are created.</p>
                </div>
            `;

            return;
        }

        teamsList.forEach(team => {

            const card = document.createElement("div");
            card.className = "registered-team-card";

            const icon = document.createElement("div");
            icon.className = "registered-team-card-icon";
            icon.textContent = "🛡️";

            const status = document.createElement("span");
            status.className = "registered-team-status";
            status.textContent = "REGISTERED";

            const title = document.createElement("h3");
            title.textContent = team.team_name;

            const game = document.createElement("p");
            game.className = "registered-team-game";
            game.textContent = `🎮 Game: ${team.game_name}`;

            const captainPlayer = playersList.find(
                player =>
                    Number(player.player_id) === Number(team.captain_id)
            );

            const captain = document.createElement("p");
            captain.textContent =
                "👑 Captain: " +
                (captainPlayer
                    ? captainPlayer.player_name
                    : team.captain_id);

            const memberIds = Array.isArray(team.member_ids)
                ? team.member_ids
                : [];

            const members = document.createElement("p");
            members.textContent =
                `👥 Total Members: ${memberIds.length}`;

            card.append(icon, status, title, game, captain, members);

            // Add role-specific controls
            if (currentUser) {

                const isMyTeam =
                    Number(team.captain_id) ===
                    Number(currentUser.player_id);

                if (
                    currentUser.player_role === "MEMBER"
                ) {

                    addJoinButton(card, team);

                }

                if (
                    currentUser.player_role === "CAPTAIN" &&
                    isMyTeam
                ) {

                    addMemberControls(card, team);
                    addTournamentControls(card, team);

                }
            }

            container.appendChild(card);

        });

    } catch (error) {

        console.error("Team loading error:", error);

        container.innerHTML = `
            <div class="teams-empty">
                Unable to load teams. Please check the Flask backend.
            </div>
        `;
    }
}


// =====================================
// 5. MEMBER: JOIN TEAM
// =====================================

function addJoinButton(card, team) {

    const button = document.createElement("button");

    button.type = "button";
    button.className = "team-submit-btn";
    button.textContent = "Join Team";

    button.addEventListener("click", async () => {

        try {

            button.disabled = true;
            button.textContent = "Joining...";

            const result = await apiRequest("/join-team", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    team_id: team.team_id
                })
            });

            alert(result.message || "You joined the team successfully!");

            await loadTeams();

        } catch (error) {

            alert(error.message);

            button.disabled = false;
            button.textContent = "Join Team";
        }
    });

    card.appendChild(button);
}


// =====================================
// 6. CAPTAIN: ADD TEAM MEMBER
// =====================================

function addMemberControls(card, team) {

    const section = document.createElement("div");
    section.className = "team-input-group";

    const label = document.createElement("label");
    label.textContent = "Add a Member";

    const select = document.createElement("select");

    const defaultOption = document.createElement("option");
    defaultOption.value = "";
    defaultOption.textContent = "Select a player";

    select.appendChild(defaultOption);

    const existingMembers = Array.isArray(team.member_ids)
        ? team.member_ids.map(Number)
        : [];

    playersList.forEach(player => {

        const isMember =
            String(player.player_role || "").toUpperCase() === "MEMBER";

        const alreadyJoined =
            existingMembers.includes(Number(player.player_id));

        if (isMember && !alreadyJoined) {

            const option = document.createElement("option");

            option.value = player.player_id;
            option.textContent = player.player_name;

            select.appendChild(option);
        }
    });

    const button = document.createElement("button");

    button.type = "button";
    button.className = "team-submit-btn";
    button.textContent = "Add Member";

    button.addEventListener("click", async () => {

        if (!select.value) {
            alert("Please select a player.");
            return;
        }

        try {

            button.disabled = true;
            button.textContent = "Adding...";

            const result = await apiRequest("/add-team-member", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    team_id: team.team_id,
                    player_id: Number(select.value)
                })
            });

            alert(result.message || "Member added successfully!");

            await loadTeams();

        } catch (error) {

            alert(error.message);

            button.disabled = false;
            button.textContent = "Add Member";
        }
    });

    section.append(label, select, button);
    card.appendChild(section);
}


// =====================================
// 7. CAPTAIN: REGISTER TEAM FOR TOURNAMENT
// =====================================

function addTournamentControls(card, team) {

    const section = document.createElement("div");
    section.className = "team-input-group";

    const label = document.createElement("label");
    label.textContent = "Register for Tournament";

    const select = document.createElement("select");

    const defaultOption = document.createElement("option");
    defaultOption.value = "";
    defaultOption.textContent = "Select a tournament";

    select.appendChild(defaultOption);

    tournamentsList.forEach(tournament => {

        const option = document.createElement("option");

        option.value = tournament.tournament_id;
        option.textContent = tournament.tournament_name;

        select.appendChild(option);
    });

    const button = document.createElement("button");

    button.type = "button";
    button.className = "team-submit-btn";
    button.textContent = "Register Team";

    button.addEventListener("click", async () => {

        if (!select.value) {
            alert("Please select a tournament.");
            return;
        }

        try {

            button.disabled = true;
            button.textContent = "Registering...";

            const result = await apiRequest("/register-team", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    tournament_id: Number(select.value),
                    team_id: team.team_id
                })
            });

            alert(result.message || "Team registered successfully!");

            select.value = "";

        } catch (error) {

            alert(error.message);

        } finally {

            button.disabled = false;
            button.textContent = "Register Team";
        }
    });

    section.append(label, select, button);
    card.appendChild(section);
}


// =====================================
// 8. CAPTAIN: CREATE TEAM
// =====================================

const teamForm = document.getElementById("teamForm");

teamForm.addEventListener("submit", async function(event) {

    event.preventDefault();

    const message = document.getElementById("teamMessage");
    const submitButton = document.querySelector(".team-submit-btn");

    if (!currentUser || currentUser.player_role !== "CAPTAIN") {

        message.textContent = "Only captains can create teams.";
        return;
    }

    const teamName =
        document.getElementById("team_name").value.trim();

    const gameName =
        document.getElementById("game_name").value.trim();

    const memberIds = Array.from(
        document.querySelectorAll(".team-member:checked")
    ).map(checkbox => Number(checkbox.value));

    if (!teamName || !gameName) {

        message.textContent =
            "Please enter the team name and game name.";

        return;
    }

    const team = {
        team_name: teamName,
        game_name: gameName,
        member_ids: memberIds
    };

    try {

        submitButton.disabled = true;
        submitButton.textContent = "Creating Team...";

        message.textContent = "";

        const result = await apiRequest("/create-team", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(team)
        });

        message.textContent =
            result.message || "Team created successfully!";

        message.style.color = "#40e7a0";

        teamForm.reset();

        await loadTeams();

    } catch (error) {

        console.error("Team creation error:", error);

        message.textContent = error.message;
        message.style.color = "#ff7b91";

    } finally {

        submitButton.disabled = false;
        submitButton.innerHTML = 'Create Team <span>→</span>';
    }
});


// =====================================
// 9. INITIALIZE PAGE
// =====================================

async function initializePage() {

    await loadCurrentUser();

    await loadPlayers();

    await loadTournaments();

    await loadTeams();
}

initializePage();