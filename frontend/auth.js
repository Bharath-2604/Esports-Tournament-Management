
window.ESPORTS_API = "https://esports-tournament-management.onrender.com";

// Identify current page
const currentPage = window.location.pathname.split("/").pop();

console.log("Auth.js loaded successfully!");
console.log("Current page:", currentPage);


// Check login session on protected pages
async function checkLogin() {

    console.log("Checking login session...");

    try {
        const response = await fetch(
            `${window.ESPORTS_API}/current-user`,
            {
                method: "GET",
                credentials: "include"
            }
        );

        const user = await response.json();

        console.log("Login response:", user);

        if (!response.ok || !user.logged_in) {

            console.log("Player not logged in. Redirecting...");

            window.location.replace("login.html");
            return;
        }

        console.log("Player logged in:", user.player_name);

        const userDisplay = document.getElementById("welcomeUser");

        if (userDisplay) {
            userDisplay.textContent =
                "Welcome, " + user.player_name + "!";
        }

        const loginLink = document.getElementById("loginLink");
        const registerLink = document.getElementById("registerLink");
        const logoutButton = document.getElementById("logoutBtn");

        if (loginLink) loginLink.style.display = "none";
        if (registerLink) registerLink.style.display = "none";
        if (logoutButton) logoutButton.style.display = "inline-block";

    } catch (error) {

        console.error("Login verification failed:", error);

        alert("Unable to verify login. Please check the Flask backend.");

    }
}


// Display user information on homepage
async function loadCurrentUser() {

    const userDisplay = document.getElementById("welcomeUser");
    const loginLink = document.getElementById("loginLink");
    const registerLink = document.getElementById("registerLink");
    const logoutButton = document.getElementById("logoutBtn");

    if (!userDisplay) return;

    try {

        const response = await fetch(
            `${window.ESPORTS_API}/current-user`,
            {
                method: "GET",
                credentials: "include"
            }
        );

        const user = await response.json();

        if (response.ok && user.logged_in) {

            userDisplay.textContent =
                "Welcome, " + user.player_name + "!";

            if (loginLink) loginLink.style.display = "none";
            if (registerLink) registerLink.style.display = "none";
            if (logoutButton) logoutButton.style.display = "inline-block";

        } else {

            userDisplay.textContent = "Welcome, Guest!";

            if (loginLink) loginLink.style.display = "inline-block";
            if (registerLink) registerLink.style.display = "inline-block";
            if (logoutButton) logoutButton.style.display = "none";

        }

    } catch (error) {

        console.error("User loading error:", error);

    }
}


// Logout function
const logoutButton = document.getElementById("logoutBtn");

if (logoutButton) {

    logoutButton.addEventListener("click", async function() {

        try {

            const response = await fetch(
                `${window.ESPORTS_API}/logout`,
                {
                    method: "POST",
                    credentials: "include"
                }
            );

            if (response.ok) {

                sessionStorage.removeItem("player_name");

                alert("Logged out successfully!");

                window.location.replace("login.html");

            } else {

                alert("Logout failed.");

            }

        } catch (error) {

            console.error("Logout error:", error);

            alert("Unable to logout. Please try again.");

        }

    });

}


// Run correct function based on page
if (currentPage === "" || currentPage === "index.html") {

    console.log("Homepage detected.");

    loadCurrentUser();

} else if (currentPage !== "login.html" &&
           currentPage !== "register.html") {

    console.log("Protected page detected.");

    checkLogin();

} else {

    console.log("Public page detected.");

}
