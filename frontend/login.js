
const API = "https://esports-tournament-management.onrender.com";

const loginForm = document.getElementById("loginForm");

if (loginForm) {

    loginForm.addEventListener("submit", async function(event) {

        event.preventDefault();

        const email = document.getElementById("email").value.trim();
        const password = document.getElementById("password").value;

        const message = document.getElementById("loginMessage");
        const button = document.getElementById("loginButton");

        button.disabled = true;
        button.textContent = "LOGGING IN...";

        message.textContent = "";

        try {

            const response = await fetch(`${API}/login`, {

                method: "POST",

                credentials: "include",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    email: email,
                    password: password
                })

            });

            const result = await response.json();

            if (response.ok) {

                message.textContent = result.message || "Login successful!";
                message.style.color = "#4ade80";

                sessionStorage.setItem(
                    "player_name",
                    result.player_name
                );

                window.location.href = "dashboard.html";

            } else {

                message.textContent =
                    result.error || "Invalid email or password.";

                message.style.color = "#fb923c";

                button.disabled = false;
                button.textContent = "LOGIN TO YOUR ACCOUNT →";

            }

        } catch (error) {

            console.error("Login error:", error);

            message.textContent =
                "Unable to connect to the server. Check Flask.";

            message.style.color = "#fb923c";

            button.disabled = false;
            button.textContent = "LOGIN TO YOUR ACCOUNT →";

        }

    });

}
