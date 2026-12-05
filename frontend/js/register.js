
const registerForm = document.getElementById("registerForm");
const message = document.getElementById("message");

const roleInput = document.getElementById("role");
const studentFields = document.getElementById("studentFields");

const matricInput = document.getElementById("matricNumber");
const facultyInput = document.getElementById("faculty");


/* SHOW STUDENT FIELDS BASED ON USER ROLE */

roleInput.addEventListener("change", function() {

    if (roleInput.value === "Student") {

        studentFields.hidden = false;

        matricInput.required = true;
        facultyInput.required = true;

    } else {

        studentFields.hidden = true;

        matricInput.required = false;
        facultyInput.required = false;

        matricInput.value = "";
        facultyInput.value = "";

    }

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

    if (role === "Student" && (!matricNumber || !faculty)) {

        message.textContent =
            "Please enter your matric number and school/faculty.";

        message.style.color = "red";

        return;
    }


    // SAVE USER PROFILE INFORMATION

    const user = {

        name: fullname,
        email: email,
        role: role,
        plate: plate,

        matricNumber: role === "Student"
            ? matricNumber
            : "Not applicable",

        faculty: role === "Student"
            ? faculty
            : "Not applicable"

    };


    // SAVE PROFILE TO LOCAL STORAGE

    localStorage.setItem("scpsUser", JSON.stringify(user));


    // DISPLAY SUCCESS MESSAGE

    message.textContent =
        "Registration successful! Welcome, " + fullname + "!";

    message.style.color = "green";


    console.log("Registration Details:", user);

});
