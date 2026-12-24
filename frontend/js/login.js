
/* ==================================
   SCPS USER LOGIN
   TIDB DATABASE VERSION
================================== */

const loginForm = document.getElementById("loginForm");
const message = document.getElementById("message");

loginForm.addEventListener("submit", async function(event) {

    event.preventDefault();

    const email = document.getElementById("email")
        .value.trim().toLowerCase();

    const password =
        document.getElementById("password").value;

    /* ==================================
       TIDB DATABASE LOGIN
    ================================== */

    try {

        const response = await fetch("/api/login", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                email: email,
                password: password
            })

        });

        const result = await response.json();

        if (!response.ok || result.status !== "SUCCESS") {

            message.textContent =
                result.message || "Incorrect email or password.";

            message.style.color = "red";

            return;
        }

        /* ==================================
           SAVE LOGGED-IN USER
        ================================== */

        const user = result.user;

        localStorage.setItem(
            "scpsUser",
            JSON.stringify(user)
        );

        message.textContent =
            "Login successful! Welcome, " + user.name + "!";

        message.style.color = "green";

        /* ==================================
           REDIRECT BASED ON DATABASE ROLE
        ================================== */

        setTimeout(function() {

            if (
                user.role &&
                user.role.trim().toLowerCase() === "admin"
            ) {

                sessionStorage.setItem(
                    "scpsJKAuthenticated",
                    "true"
                );

                window.location.href = "/jkdashboard"; //use the ONE THAT JK DASHBOARD SHAFIQA MADE 

            } else {

                sessionStorage.removeItem("scpsJKAuthenticated");

                window.location.href = "dashboard.html";

            }

        }, 1000);

    } catch (error) {

        console.error("Login error:", error);

        message.textContent =
            "Unable to connect to the server. Please try again.";

        message.style.color = "red";

    }

});

console.log("SCPS TiDB Login Loaded Successfully");
