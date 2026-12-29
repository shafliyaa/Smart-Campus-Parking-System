
/* ==================================
   SCPS DASHBOARD PARKING DATA
   Parking data will be connected to
   the backend in a later update.
================================== */

const parkingData = {

    student: [
        { id: "S01", status: "available" },
        { id: "S02", status: "occupied" },
        { id: "S03", status: "available" },
        { id: "S04", status: "occupied" },
        { id: "S05", status: "available" },
        { id: "S06", status: "available" }
    ],

    staff: [
        { id: "T01", status: "occupied" },
        { id: "T02", status: "available" },
        { id: "T03", status: "available" },
        { id: "T04", status: "occupied" }
    ]

};


/* ==================================
   DISPLAY PARKING SPACES
================================== */

function displayParkingSlots(slots, containerId) {

    const container = document.getElementById(containerId);

    if (!container) return;

    container.innerHTML = "";

    slots.forEach(slot => {

        const slotElement = document.createElement("div");

        slotElement.classList.add("parking-slot");

        let icon = "🟢";
        let statusClass = "slot-available";

        if (slot.status === "occupied") {
            icon = "🔴";
            statusClass = "slot-occupied";
        }

        if (slot.status === "unknown") {
            icon = "⚪";
            statusClass = "slot-unknown";
        }

        slotElement.classList.add(statusClass);

        slotElement.innerHTML = `
            <span>${icon}</span>
            ${slot.id}
        `;

        container.appendChild(slotElement);

    });

}


/* ==================================
   CALCULATE PARKING AVAILABILITY
================================== */

function updateDashboard() {

    // STUDENT PARKING
    const studentTotal = parkingData.student.length;

    const studentAvailable = parkingData.student.filter(
        slot => slot.status === "available"
    ).length;

    const studentOccupied = parkingData.student.filter(
        slot => slot.status === "occupied"
    ).length;


    // STAFF PARKING
    const staffTotal = parkingData.staff.length;

    const staffAvailable = parkingData.staff.filter(
        slot => slot.status === "available"
    ).length;

    const staffOccupied = parkingData.staff.filter(
        slot => slot.status === "occupied"
    ).length;


    // OVERALL PARKING
    const totalSpaces = studentTotal + staffTotal;

    const availableSpaces =
        studentAvailable + staffAvailable;

    const occupiedSpaces =
        studentOccupied + staffOccupied;


    // UPDATE OVERALL STATISTICS
    const totalSpacesElement = document.getElementById("totalSpaces");
    const availableSpacesElement = document.getElementById("availableSpaces");
    const occupiedSpacesElement = document.getElementById("occupiedSpaces");

    if (totalSpacesElement) {
        totalSpacesElement.textContent = totalSpaces;
    }

    if (availableSpacesElement) {
        availableSpacesElement.textContent = availableSpaces;
    }

    if (occupiedSpacesElement) {
        occupiedSpacesElement.textContent = occupiedSpaces;
    }


    // UPDATE STUDENT PARKING
    const studentTotalElement = document.getElementById("studentTotal");
    const studentAvailableElement = document.getElementById("studentAvailable");
    const studentOccupiedElement = document.getElementById("studentOccupied");
    const studentProgressElement = document.getElementById("studentProgress");

    if (studentTotalElement) {
        studentTotalElement.textContent = studentTotal;
    }

    if (studentAvailableElement) {
        studentAvailableElement.textContent = studentAvailable;
    }

    if (studentOccupiedElement) {
        studentOccupiedElement.textContent = studentOccupied;
    }

    if (studentProgressElement) {
        studentProgressElement.style.width =
            (studentAvailable / studentTotal * 100) + "%";
    }


    // UPDATE STAFF PARKING
    const staffTotalElement = document.getElementById("staffTotal");
    const staffAvailableElement = document.getElementById("staffAvailable");
    const staffOccupiedElement = document.getElementById("staffOccupied");
    const staffProgressElement = document.getElementById("staffProgress");

    if (staffTotalElement) {
        staffTotalElement.textContent = staffTotal;
    }

    if (staffAvailableElement) {
        staffAvailableElement.textContent = staffAvailable;
    }

    if (staffOccupiedElement) {
        staffOccupiedElement.textContent = staffOccupied;
    }

    if (staffProgressElement) {
        staffProgressElement.style.width =
            (staffAvailable / staffTotal * 100) + "%";
    }


    // PARKING AVAILABILITY INSIGHT
    let availabilityMessage;

    if (studentAvailable > staffAvailable) {
        availabilityMessage =
            "Student Parking has more available spaces.";
    } else if (staffAvailable > studentAvailable) {
        availabilityMessage =
            "Staff Parking has more available spaces.";
    } else {
        availabilityMessage =
            "Both parking zones have the same available spaces.";
    }

    const availabilityInsight =
        document.getElementById("availabilityInsight");

    if (availabilityInsight) {
        availabilityInsight.textContent = availabilityMessage;
    }


    // PARKING CAPACITY INSIGHT
    let capacityMessage;

    if (studentTotal > staffTotal) {
        capacityMessage =
            "Student Parking has more total spaces.";
    } else if (staffTotal > studentTotal) {
        capacityMessage =
            "Staff Parking has more total spaces.";
    } else {
        capacityMessage =
            "Both parking zones have the same total capacity.";
    }

    const capacityInsight =
        document.getElementById("capacityInsight");

    if (capacityInsight) {
        capacityInsight.textContent = capacityMessage;
    }

}


/* ==================================
   DISPLAY REGISTERED USER INFORMATION
================================== */

const savedUser = JSON.parse(localStorage.getItem("scpsUser"));

if (savedUser) {

    document.getElementById("userName").textContent =
        savedUser.name || "User";

    document.getElementById("welcomeName").textContent =
        savedUser.name
            ? savedUser.name.split(" ")[0]
            : "User";

    document.getElementById("userRole").textContent =
        savedUser.role || "User";

    document.getElementById("facultyName").textContent =
        savedUser.faculty || "No faculty information";

} else {

    document.getElementById("userName").textContent =
        "Guest User";

    document.getElementById("welcomeName").textContent =
        "Guest";

    document.getElementById("userRole").textContent =
        "Not logged in";

    document.getElementById("facultyName").textContent =
        "No faculty information";

}


/* ==================================
   CHECK VEHICLE REGISTRATION
   Connect to Flask API
================================== */

async function checkVehicleRegistration() {

    const vehicleAlert = document.getElementById(
        "vehicleRegistrationAlert"
    );

    if (!vehicleAlert) return;

    // Hide alert while checking
    vehicleAlert.style.display = "none";

    // Only check for logged-in users
    if (!savedUser) return;

    try {

        const response = await fetch("/api/my-vehicle", {
            method: "GET",
            credentials: "include"
        });

        if (response.status === 200) {

            // User already has a registered vehicle
            vehicleAlert.style.display = "none";

        } else if (response.status === 404) {

            // User has not registered a vehicle
            vehicleAlert.style.display = "block";

        } else if (response.status === 401) {

            // Login session is missing or expired
            vehicleAlert.style.display = "none";

            console.warn("Vehicle check: User is not logged in.");

        } else {

            // Unexpected response
            vehicleAlert.style.display = "none";

            console.error(
                "Vehicle check failed. Status:",
                response.status
            );

        }

    } catch (error) {

        vehicleAlert.style.display = "none";

        console.error(
            "Error checking vehicle registration:",
            error
        );

    }

}




/* ==================================
   CHECK UNPAID VIOLATION
================================== */

async function checkUnpaidViolation() {

    const payButton = document.getElementById("payNowButton");

    if (!payButton) return;

    // Keep hidden until the backend confirms an unpaid fine
    payButton.style.display = "none";

    if (!savedUser) return;

    try {

        const response = await fetch("/api/unpaid-violation", {
            method: "GET",
            credentials: "include"
        });

        if (!response.ok) {
            console.warn("Unable to check unpaid violation.");
            return;
        }

        const result = await response.json();

        if (
            result.status === "SUCCESS" &&
            result.has_unpaid_violation === true
        ) {
            payButton.style.display = "inline-block";
        }

    } catch (error) {

        console.error("Error checking unpaid violation:", error);

    }

}


/* ==================================
   PAYMENT PAGE NAVIGATION
================================== */

const payButton = document.getElementById("payNowButton");

if (payButton) {

    payButton.addEventListener("click", function() {
        window.location.href = "/payment";
    });

}

/* ==================================
   START DASHBOARD
================================== */

updateDashboard();

checkVehicleRegistration();

checkUnpaidViolation();

console.log("SCPS Dashboard Loaded Successfully");
