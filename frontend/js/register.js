
/* ==================================
   SCPS USER REGISTRATION
   MULTIPLE ACCOUNT SUPPORT
   FRONTEND DEMONSTRATION VERSION
================================== */

const registerForm = document.getElementById("registerForm");
const message = document.getElementById("message");

const roleInput = document.getElementById("role");
const studentFields = document.getElementById("studentFields");

const matricInput = document.getElementById("matricNumber");
const facultyInput = document.getElementById("faculty");


/* SHOW FIELDS BASED ON USER ROLE */

roleInput.addEventListener("change", function() {

    if (roleInput.value === "Student") {

        studentFields.hidden = false;
        matricInput.required = true;

    } else {

        studentFields.hidden = true;
        matricInput.required = false;
        matricInput.value = "";

    }

    facultyInput.required =
        roleInput.value === "Student" ||
        roleInput.value === "Staff";

});


/* REGISTER USER */

registerForm.addEventListener("submit", function(event) {

    event.preventDefault();


    // GET FORM VALUES

    const fullname =
        document.getElementById("fullname").value.trim();

    const email =
        document.getElementById("email").value.trim();

    const password =
        document.getElementById("password").value;

    const confirmPassword =
        document.getElementById("confirmPassword").value;

    const role = roleInput.value;

    const plate =
        document.getElementById("plate").value.trim().toUpperCase();

    const matricNumber = matricInput.value.trim();

    const faculty = facultyInput.value.trim();


    // CHECK PASSWORD

    if (password !== confirmPassword) {

        message.textContent = "Passwords do not match!";
        message.style.color = "red";

        return;
    }


    if (password.length < 8) {

        message.textContent =
            "Password must contain at least 8 characters.";

        message.style.color = "red";

        return;
    }


    // CHECK STUDENT INFORMATION

    if (role === "Student" && !matricNumber) {

        message.textContent =
            "Please enter your matriculation number.";

        message.style.color = "red";

        return;
    }


    // CHECK FACULTY

    if (!faculty) {

        message.textContent =
            "Please enter your school/faculty.";

        message.style.color = "red";

        return;
    }


    /* ==================================
       RETRIEVE EXISTING USER ACCOUNTS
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


    // MIGRATE PREVIOUS SINGLE ACCOUNT IF NECESSARY

    const oldUser = localStorage.getItem("scpsUser");

    if (oldUser) {

        try {

            const previousUser = JSON.parse(oldUser);

            if (
                previousUser &&
                previousUser.email &&
                !users.some(function(item) {
                    return item.email.toLowerCase() ===
                        previousUser.email.toLowerCase();
                })
            ) {

                users.push(previousUser);

            }

        } catch (error) {

            console.log("Previous account could not be migrated.");

        }

    }


    /* ==================================
       CHECK DUPLICATE EMAIL
    ================================== */

    const emailExists = users.some(function(user) {

        return user.email &&
            user.email.toLowerCase() === email.toLowerCase();

    });

    if (emailExists) {

        message.textContent =
            "This email is already registered. Please log in instead.";

        message.style.color = "red";

        return;
    }


    /* ==================================
       CREATE NEW USER
    ================================== */

    const user = {

        name: fullname,
        email: email,
        password: password,
        role: role,
        plate: plate,

        matricNumber: role === "Student"
            ? matricNumber
            : "Not applicable",

        faculty: faculty

    };


    /* ==================================
       SAVE MULTIPLE USER ACCOUNTS
    ================================== */

    users.push(user);

    localStorage.setItem(
        "scpsUsers",
        JSON.stringify(users)
    );


    // SET CURRENT LOGGED-IN USER

    localStorage.setItem(
        "scpsUser",
        JSON.stringify(user)
    );


    // SUCCESS MESSAGE

    message.textContent =
        "Registration successful! Welcome, " + fullname + "!";

    message.style.color = "green";


    // REDIRECT TO DASHBOARD

    setTimeout(function() {

        window.location.href = "dashboard.html";

    }, 1000);


    console.log("Registered User:", user);
    console.log("Total Registered Accounts:", users.length);

});

console.log("SCPS Multiple Account Registration Loaded Successfully");
