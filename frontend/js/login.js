
/* ==================================
   SCPS USER LOGIN
   FRONTEND DEMONSTRATION VERSION
================================== */

const loginForm = document.getElementById("loginForm");
const message = document.getElementById("message");

loginForm.addEventListener("submit", function(event) {

    event.preventDefault();

    // GET LOGIN DETAILS
    const email = document.getElementById("email")
        .value.trim().toLowerCase();

    const password = document.getElementById("password").value;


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

        sessionStorage.setItem("scpsJKAuthenticated", "true");

        setTimeout(function() {
            window.location.href = "jk-dashboard.html";
        }, 1000);

        return;
    }


    /* ==================================
       STUDENT / STAFF LOGIN
    ================================== */

    const savedUser = localStorage.getItem("scpsUser");

    if (!savedUser) {

        message.textContent =
            "No account found. Please register first.";

        message.style.color = "red";

        return;
    }

    let user;

    try {

        user = JSON.parse(savedUser);

    } catch (error) {

        message.textContent =
            "Unable to retrieve account information.";

        message.style.color = "red";

        return;
    }


    // VERIFY EMAIL AND PASSWORD
    if (
        !user ||
        !user.email ||
        !user.password ||
        user.email.trim().toLowerCase() !== email ||
        user.password !== password
    ) {

        message.textContent =
            "Incorrect email or password. Please try again.";

        message.style.color = "red";

        return;
    }


    // LOGIN SUCCESSFUL
    message.textContent =
        "Login successful! Redirecting...";

    message.style.color = "green";

    localStorage.setItem("scpsUser", JSON.stringify(user));


    // REDIRECT TO STUDENT / STAFF DASHBOARD
    setTimeout(function() {

        window.location.href = "dashboard.html";

    }, 1000);

});

