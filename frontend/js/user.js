
/* ==================================
   SCPS USER PROFILE
   FLASK + TiDB VERSION
================================== */

document.addEventListener("DOMContentLoaded", function () {

    /* ==================================
       RETRIEVE USER INFORMATION
    ================================== */

    const savedUser = localStorage.getItem("scpsUser");

    if (!savedUser) {
        alert("No registered user information found. Please register first.");
        return;
    }

    let user;

    try {
        user = JSON.parse(savedUser);
    } catch (error) {
        alert("Unable to load user information.");
        return;
    }


    /* ==================================
       PERSONAL INFORMATION
    ================================== */

    document.getElementById("profileName").textContent =
        user.name || "-";

    document.getElementById("profileEmail").textContent =
        user.email || "-";

    document.getElementById("profileRole").textContent =
        user.role || "-";


    /* ==================================
       STUDENT AND STAFF INFORMATION
    ================================== */

    const studentSection =
        document.getElementById("studentProfileSection");

    const staffSection =
        document.getElementById("staffProfileSection");

    if (user.role === "Student") {

        studentSection.hidden = false;
        staffSection.hidden = true;

        document.getElementById("profileMatric").textContent =
            user.matricNumber || "-";

        document.getElementById("profileFaculty").textContent =
            user.faculty || "-";

    } else if (user.role === "Staff") {

        studentSection.hidden = true;
        staffSection.hidden = false;

        document.getElementById("profileStaffFaculty").textContent =
            user.faculty || "-";

    } else {

        studentSection.hidden = true;
        staffSection.hidden = true;

    }


    /* ==================================
       VEHICLE INFORMATION
       CONNECTED TO FLASK + TiDB
    ================================== */

    const vehicleList =
        document.getElementById("registeredVehicleList");

    vehicleList.innerHTML = "";

    async function loadVehicleInformation() {

        try {

            const response = await fetch("/api/my-vehicle", {
                method: "GET",
                credentials: "include"
            });

            const result = await response.json();

            // No registered vehicle
            if (response.status === 404) {

                const message = document.createElement("p");

                message.textContent =
                    "No registered vehicles found. Please register your vehicle.";

                vehicleList.appendChild(message);

                return;
            }

            // Other errors
            if (!response.ok) {

                const message = document.createElement("p");

                message.textContent =
                    result.message || "Unable to load vehicle information.";

                vehicleList.appendChild(message);

                return;
            }

            // Create vehicle card
            const vehicleCard = document.createElement("div");

            vehicleCard.className = "profile-card";

            const plate = document.createElement("h3");

            plate.textContent =
                "🚗 " + result.plate_number;

            const type = document.createElement("p");

            type.textContent =
                "Vehicle Type: " + (result.vehicle_type || "-");

            const brand = document.createElement("p");

            brand.textContent =
                "Brand: " + (result.vehicle_brand || "-");

            const model = document.createElement("p");

            model.textContent =
                "Model: " + (result.vehicle_model || "-");

            const color = document.createElement("p");

            color.textContent =
                "Colour: " + (result.vehicle_color || "-");

            // Add vehicle information
            vehicleCard.appendChild(plate);
            vehicleCard.appendChild(type);
            vehicleCard.appendChild(brand);
            vehicleCard.appendChild(model);
            vehicleCard.appendChild(color);

            vehicleList.appendChild(vehicleCard);

        } catch (error) {

            console.error("Vehicle loading error:", error);

            const message = document.createElement("p");

            message.textContent =
                "Unable to connect to the server. Please try again.";

            vehicleList.appendChild(message);

        }

    }

    // Load vehicle from database
    loadVehicleInformation();


    /* ==================================
       PAYMENT SUMMARY
       CONNECTED TO PAYMENT.JS RECORDS
    ================================== */

    const storageKey =
        "scpsDemoViolations_" +
        encodeURIComponent(user.email || "guest");

    let violations = [];

    try {

        violations = JSON.parse(
            localStorage.getItem(storageKey) || "[]"
        );

        if (!Array.isArray(violations)) {
            violations = [];
        }

    } catch (error) {

        violations = [];

    }


    // Calculate paid and outstanding amounts
    let totalPaid = 0;
    let outstandingFees = 0;

    violations.forEach(function (violation) {

        const fee = Number(violation.fee) || 0;

        if (violation.status === "paid") {

            totalPaid += fee;

        } else {

            outstandingFees += fee;

        }

    });


    // Update payment summary
    document.getElementById("totalPaid").textContent =
        "RM " + totalPaid.toFixed(2);

    document.getElementById("outstandingFees").textContent =
        "RM " + outstandingFees.toFixed(2);


    /* ==================================
       PAYMENT FEE HISTORY
    ================================== */

    const paymentHistory =
        document.getElementById("paymentHistory");

    paymentHistory.innerHTML = "";


    // Format date and time
    function formatPaymentDate(dateValue) {

        if (!dateValue) {
            return "Not available";
        }

        const date = new Date(dateValue);

        if (isNaN(date.getTime())) {
            return "Not available";
        }

        return date.toLocaleString("en-MY", {
            day: "numeric",
            month: "long",
            year: "numeric",
            hour: "numeric",
            minute: "2-digit",
            hour12: true
        });

    }


    if (violations.length > 0) {

        violations.forEach(function (violation) {

            const record = document.createElement("div");

            record.className = "payment-history-record";

            const reference = document.createElement("p");

            reference.textContent =
                "Reference: " + violation.id;

            const description = document.createElement("p");

            description.textContent =
                "Violation: " + violation.type;

            const plate = document.createElement("p");

            plate.textContent =
                "Vehicle Plate: " + violation.plate;

            const violationDate = document.createElement("p");

            violationDate.textContent =
                "Violation Date & Time: " +
                formatPaymentDate(
                    violation.violationAt || violation.createdAt
                );

            const amount = document.createElement("p");

            amount.textContent =
                "Fine Amount: RM " +
                (Number(violation.fee) || 0).toFixed(2);

            const status = document.createElement("p");

            status.textContent =
                "Payment Status: " +
                (violation.status === "paid" ? "Paid" : "Unpaid");

            status.className =
                violation.status === "paid"
                    ? "paid-text"
                    : "unpaid-text";

            record.appendChild(reference);
            record.appendChild(description);
            record.appendChild(plate);
            record.appendChild(violationDate);
            record.appendChild(amount);
            record.appendChild(status);


            // Show payment date only if paid
            if (violation.status === "paid" && violation.paidAt) {

                const paymentDate = document.createElement("p");

                paymentDate.textContent =
                    "Payment Date & Time: " +
                    formatPaymentDate(violation.paidAt);

                record.appendChild(paymentDate);

            } else {

                const paymentDate = document.createElement("p");

                paymentDate.textContent =
                    "Payment Date & Time: Not paid yet";

                record.appendChild(paymentDate);

            }

            paymentHistory.appendChild(record);

        });

    } else {

        const message = document.createElement("p");

        message.textContent =
            "No payment records available yet.";

        paymentHistory.appendChild(message);

    }

});

console.log("SCPS User Profile Loaded Successfully");
