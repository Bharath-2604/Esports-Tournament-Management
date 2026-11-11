const form = document.getElementById("registerForm");

const accountType = document.getElementById("account_type");
const playerRoleGroup = document.getElementById("playerRoleGroup");
const playerRole = document.getElementById("player_role");


// =====================================
// SHOW PLAYER ROLE ONLY FOR PARTICIPANTS
// =====================================

accountType.addEventListener("change", function() {

    if (accountType.value === "PARTICIPANT") {

        playerRoleGroup.hidden = false;
        playerRole.required = true;

    } else {

        playerRoleGroup.hidden = true;
        playerRole.required = false;
        playerRole.value = "";

    }
});


// =====================================
// USER REGISTRATION
// =====================================

if (form) {

    form.addEventListener("submit", async function(event) {

        event.preventDefault();

        const message = document.getElementById("message");

        const selectedAccountType = accountType.value;

        if (!selectedAccountType) {

            message.textContent = "Please select your account type.";
            message.style.color = "orange";
            return;
        }

        if (
            selectedAccountType === "PARTICIPANT" &&
            !playerRole.value
        ) {

            message.textContent = "Please select your player role.";
            message.style.color = "orange";
            return;
        }

        const user = {

            player_name:
                document.getElementById("player_name").value.trim(),

            email:
                document.getElementById("email").value.trim(),

            password:
                document.getElementById("password").value,

            account_type: selectedAccountType,

            // Organizers do not need a player role.
            // The backend can store its default MEMBER value.
            player_role:
                selectedAccountType === "PARTICIPANT"
                    ? playerRole.value
                    : "MEMBER"
        };

        try {

            const response = await fetch(
                "https://esports-tournament-management.onrender.com/register",
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify(user)
                }
            );

            const result = await response.json();

            if (response.ok) {

                message.textContent =
                    result.message || "Account created successfully!";

                message.style.color = "lightgreen";

                form.reset();

                playerRoleGroup.hidden = true;
                playerRole.required = false;

            } else {

                message.textContent =
                    result.error ||
                    result.message ||
                    "Registration failed.";

                message.style.color = "orange";
            }

        } catch (error) {

            console.error("Registration error:", error);

            message.textContent =
                "Unable to connect to the server. Check whether Flask is running.";

            message.style.color = "orange";
        }

    });
}