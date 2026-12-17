
/* ==================================
   SCPS DASHBOARD SAMPLE DATA
================================== */

// Example parking data.
// These values will eventually come from Person 3's backend.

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


/* DISPLAY PARKING SPACES */

function displayParkingSlots(slots, containerId) {

    const container = document.getElementById(containerId);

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



/* CALCULATE PARKING AVAILABILITY */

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
    document.getElementById("totalSpaces").textContent =
        totalSpaces;

    document.getElementById("availableSpaces").textContent =
        availableSpaces;

    document.getElementById("occupiedSpaces").textContent =
        occupiedSpaces;


    // UPDATE STUDENT PARKING
    document.getElementById("studentTotal").textContent =
        studentTotal;

    document.getElementById("studentAvailable").textContent =
        studentAvailable;

    document.getElementById("studentOccupied").textContent =
        studentOccupied;

    document.getElementById("studentProgress").style.width =
        (studentAvailable / studentTotal * 100) + "%";


    // UPDATE STAFF PARKING
    document.getElementById("staffTotal").textContent =
        staffTotal;

    document.getElementById("staffAvailable").textContent =
        staffAvailable;

    document.getElementById("staffOccupied").textContent =
        staffOccupied;

    document.getElementById("staffProgress").style.width =
        (staffAvailable / staffTotal * 100) + "%";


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

    document.getElementById("availabilityInsight").textContent =
        availabilityMessage;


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

    document.getElementById("capacityInsight").textContent =
        capacityMessage;

}


/* DISPLAY REGISTERED USER INFORMATION */

const savedUser = JSON.parse(localStorage.getItem("scpsUser"));

if (savedUser) {

    document.getElementById("userName").textContent =
        savedUser.name;

    document.getElementById("welcomeName").textContent =
        savedUser.name.split(" ")[0];

    document.getElementById("userRole").textContent =
        savedUser.role;

    document.getElementById("facultyName").textContent =
        savedUser.faculty;

} else {

    document.getElementById("userName").textContent = "Guest User";
    document.getElementById("welcomeName").textContent = "Guest";
    document.getElementById("userRole").textContent = "Not logged in";
    document.getElementById("facultyName").textContent = "No faculty information";

}

document.getElementById("lastUpdated").textContent =
    "Sample data · Not connected to live camera detection";


/* ==================================
   PARKING STATUS BANNER
================================== */

function setParkingStatus(status) {

    const banner = document.getElementById("parkingStatusBanner");
    const icon = document.getElementById("statusBannerIcon");
    const title = document.getElementById("statusBannerTitle");
    const message = document.getElementById("statusBannerMessage");
    const timer = document.getElementById("violationTimer");
    const payButton = document.getElementById("payNowButton");

    // Reset previous banner styles
    banner.classList.remove(
        "status-safe",
        "status-violation",
        "status-fee-due"
    );

    // NORMAL PARKING
    if (status === "safe") {

        banner.classList.add("status-safe");

        icon.textContent = "✅";
        title.textContent = "You're parking safely!";
        message.textContent =
            "No parking violations detected. Have a great day!";

        timer.style.display = "none";
        payButton.style.display = "none";

    }

    // VIOLATION DETECTED
    else if (status === "violation") {

        banner.classList.add("status-violation");

        icon.textContent = "⚠️";
        title.textContent = "Parking Violation Detected!";
        message.textContent =
            "Your vehicle has been detected in Staff Parking. Please move your vehicle immediately.";

        timer.textContent = "⏱️ Grace period: 10 minutes remaining.";
        timer.style.display = "block";

        payButton.style.display = "none";

    }

    // 2 MINUTES REMAINING
    else if (status === "reminder") {

        banner.classList.add("status-violation");

        icon.textContent = "⏰";
        title.textContent = "Urgent Parking Reminder!";
        message.textContent =
            "Your vehicle is still in Staff Parking. Please move it now to avoid a parking fee.";

        timer.textContent = "⚠️ Only 2 minutes remaining!";
        timer.style.display = "block";

        payButton.style.display = "none";

    }

    // FEE DUE
    else if (status === "fee") {

        banner.classList.add("status-fee-due");

        icon.textContent = "💳";
        title.textContent = "Parking Fee Due!";
        message.textContent =
            "Your 10-minute grace period has expired. Please proceed with payment.";

        timer.textContent = "Parking violation fee is outstanding.";
        timer.style.display = "block";

        payButton.style.display = "inline-block";

    }

}



/* PAYMENT PAGE NAVIGATION */

document.getElementById("payNowButton").addEventListener("click", function() {

    window.location.href = "payment.html";

});



/* START DASHBOARD */

updateDashboard();

console.log("SCPS Dashboard Loaded Successfully");
