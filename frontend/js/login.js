
/* ==================================
   SCPS USER LOGIN
   MULTIPLE ACCOUNT SUPPORT
   FRONTEND DEMONSTRATION VERSION
================================== */

const loginForm = document.getElementById("loginForm");
const message = document.getElementById("message");


loginForm.addEventListener("submit", function(event) {

    event.preventDefault();


    // GET LOGIN DETAILS

    const email = document.getElementById("email")
        .value.trim().toLowerCase();

    const password =
        document.getElementById("password").value;


    /* ==================================
       JK OFFICER LOGIN
    ================================== */

    if (
        email === "jk@scps.com" &&
        password === "JK123456"
    ) {

        message.textContent =
            "JK Officer login successful! Redirecting...";

        message.style.color = "green";

        sessionStorage.setItem(
            "scpsJKAuthenticated",
            "true"
        );

        setTimeout(function() {

            window.location.href = "jk-dashboard.html";

        }, 1000);

        return;
    }


    /* ==================================
       RETRIEVE ALL REGISTERED ACCOUNTS
    ================================== */

    let users = [];

    try {

        users = JSON.parse(
            localStorage.getItem("scpsUsers") || "[]"
        );

        if (!Array.isArray(users)) {
            users = [];
        }

    } catch (error) {

        users = [];

    }


    /* ==================================
       SUPPORT OLD SINGLE ACCOUNT
    ================================== */

    const oldUser = localStorage.getItem("scpsUser");

    if (oldUser) {

        try {

            const previousUser = JSON.parse(oldUser);

            if (
                previousUser &&
                previousUser.email &&
                !users.some(function(user) {

                    return user.email &&
                        user.email.toLowerCase() ===
                        previousUser.email.toLowerCase();

                })
            ) {

                users.push(previousUser);

                localStorage.setItem(
                    "scpsUsers",
                    JSON.stringify(users)
                );

            }

        } catch (error) {

            console.log("Unable to retrieve previous account.");

        }

    }


    /* ==================================
       FIND MATCHING USER ACCOUNT
    ================================== */

    const matchedUser = users.find(function(user) {

        return user.email &&
            user.email.trim().toLowerCase() === email &&
            user.password === password;

    });


    // LOGIN FAILED

    if (!matchedUser) {

        message.textContent =
            "Incorrect email or password. Please try again.";

        message.style.color = "red";

        return;
    }


    /* ==================================
       LOGIN SUCCESSFUL
    ================================== */

    localStorage.setItem(
        "scpsUser",
        JSON.stringify(matchedUser)
    );

    message.textContent =
        "Login successful! Welcome, " +
        matchedUser.name + "!";

    message.style.color = "green";


    // REDIRECT TO USER DASHBOARD

    setTimeout(function() {

        window.location.href = "dashboard.html";

    }, 1000);

});


console.log("SCPS Multiple Account Login Loaded Successfully");
