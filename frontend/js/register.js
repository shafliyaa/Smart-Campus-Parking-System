
/* ==================================
   SCPS USER REGISTRATION
   FLASK + TiDB DATABASE VERSION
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

registerForm.addEventListener("submit", async function(event) {

    event.preventDefault();

    const fullname = document.getElementById("fullname").value.trim();
    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;
    const confirmPassword = document.getElementById("confirmPassword").value;
    const role = roleInput.value;
    const plate = document.getElementById("plate").value.trim().toUpperCase();
    const matricNumber = matricInput.value.trim();
    const faculty = facultyInput.value.trim();

    /* CHECK PASSWORD */

    if (password !== confirmPassword) {
        message.textContent = "Passwords do not match!";
        message.style.color = "red";
        return;
    }

    if (password.length < 8) {
        message.textContent = "Password must contain at least 8 characters.";
        message.style.color = "red";
        return;
    }

    if (role === "Student" && !matricNumber) {
        message.textContent = "Please enter your matriculation number.";
        message.style.color = "red";
        return;
    }

    if (!faculty) {
        message.textContent = "Please enter your school/faculty.";
        message.style.color = "red";
        return;
    }

    /* SEND REGISTRATION DATA TO FLASK */

    message.textContent = "Registering your account...";
    message.style.color = "blue";

    try {

        const response = await fetch("/api/register", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                fullname: fullname,
                email: email,
                password: password,
                role: role,
                plate: plate,
                matricNumber: matricNumber,
                faculty: faculty
            })
        });

        const result = await response.json();

        if (!response.ok) {
            message.textContent = result.message || "Registration failed.";
            message.style.color = "red";
            return;
        }

        message.textContent = result.message;
        message.style.color = "green";

        registerForm.reset();

        studentFields.hidden = true;
        matricInput.required = false;
        facultyInput.required = false;

        setTimeout(function() {
            window.location.href = "login.html";
        }, 1500);

    } catch (error) {

        console.error("Registration error:", error);

        message.textContent =
            "Unable to connect to the server. Please try again.";

        message.style.color = "red";
    }

});

console.log("SCPS TiDB Registration Loaded Successfully");
