
const API = "https://esports-tournament-management.onrender.com";

function showMessage(elementId, message, success) {
    const element = document.getElementById(elementId);
    element.textContent = message;
    element.style.color = success ? "#4ade80" : "#ff9b72";
}

// LOAD PROFILE
async function loadProfile() {
    try {
        const response = await fetch(`${API}/profile`, {
            method: "GET",
            credentials: "include"
        });

        const data = await response.json();

        if (response.status === 401) {
            window.location.replace("login.html");
            return;
        }

        if (!response.ok) {
            throw new Error(data.error || "Unable to load profile.");
        }

        document.getElementById("viewPlayerId").textContent = data.player_id;
        document.getElementById("viewPlayerName").textContent = data.player_name;
        document.getElementById("viewEmail").textContent = data.email;

        document.getElementById("playerName").value = data.player_name;
        document.getElementById("email").value = data.email;

        showMessage("profileLoadMessage", "Profile loaded successfully.", true);

    } catch (error) {
        console.error("Profile loading error:", error);
        showMessage("profileLoadMessage", error.message, false);
    }
}

// UPDATE PROFILE
document.getElementById("profileForm").addEventListener("submit", async function(event) {
    event.preventDefault();

    const player_name = document.getElementById("playerName").value.trim();
    const email = document.getElementById("email").value.trim();

    try {
        const response = await fetch(`${API}/update-profile`, {
            method: "PUT",
            credentials: "include",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({player_name, email})
        });

        const data = await response.json();

        if (response.status === 401) {
            window.location.replace("login.html");
            return;
        }

        if (!response.ok) {
            throw new Error(data.error || "Profile update failed.");
        }

        document.getElementById("viewPlayerName").textContent = data.player.player_name;
        document.getElementById("viewEmail").textContent = data.player.email;

        showMessage("profileMessage", data.message, true);

    } catch (error) {
        showMessage("profileMessage", error.message, false);
    }
});

// CHANGE PASSWORD
document.getElementById("passwordForm").addEventListener("submit", async function(event) {
    event.preventDefault();

    const current_password = document.getElementById("currentPassword").value;
    const new_password = document.getElementById("newPassword").value;
    const confirm_password = document.getElementById("confirmPassword").value;

    if (new_password !== confirm_password) {
        showMessage("passwordMessage", "Passwords do not match.", false);
        return;
    }

    if (current_password === new_password) {
        showMessage("passwordMessage", "Choose a different new password.", false);
        return;
    }

    try {
        const response = await fetch(`${API}/change-password`, {
            method: "POST",
            credentials: "include",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({current_password, new_password})
        });

        const data = await response.json();

        if (response.status === 401) {
            window.location.replace("login.html");
            return;
        }

        if (!response.ok) {
            throw new Error(data.error || "Password change failed.");
        }

        showMessage("passwordMessage", data.message, true);
        document.getElementById("passwordForm").reset();

    } catch (error) {
        showMessage("passwordMessage", error.message, false);
    }
});

// LOAD PROFILE WHEN PAGE OPENS
document.addEventListener("DOMContentLoaded", loadProfile);
