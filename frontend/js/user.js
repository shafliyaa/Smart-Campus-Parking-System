
document.addEventListener("DOMContentLoaded", function() {

    // Retrieve registered user information
    const savedUser = localStorage.getItem("scpsUser");

    // Check whether user information exists
    if (!savedUser) {
        alert("No registered user information found. Please register first.");
        return;
    }

    const user = JSON.parse(savedUser);

    // PERSONAL INFORMATION
    document.getElementById("profileName").textContent = user.name || "-";
    document.getElementById("profileEmail").textContent = user.email || "-";
    document.getElementById("profileRole").textContent = user.role || "-";

    // STUDENT INFORMATION
    const studentSection = document.getElementById("studentProfileSection");

    if (user.role === "Student") {
        studentSection.style.display = "block";

        document.getElementById("profileMatric").textContent =
            user.matricNumber || "-";

        document.getElementById("profileFaculty").textContent =
            user.faculty || "-";

    } else {
        studentSection.style.display = "none";
    }

    // VEHICLE INFORMATION
    document.getElementById("profilePlate").textContent =
        user.plate || "-";

});
