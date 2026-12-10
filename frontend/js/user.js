
/* ==================================
   SCPS USER PROFILE
   FRONTEND DEMONSTRATION VERSION
================================== */

document.addEventListener("DOMContentLoaded", function () {

    /* RETRIEVE USER INFORMATION */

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


    /* PERSONAL INFORMATION */

    document.getElementById("profileName").textContent =
        user.name || "-";

    document.getElementById("profileEmail").textContent =
        user.email || "-";

    document.getElementById("profileRole").textContent =
        user.role || "-";


    /* STUDENT AND STAFF INFORMATION */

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
    ================================== */

    const vehicleList =
        document.getElementById("registeredVehicleList");

    const savedVehicles =
        localStorage.getItem("scpsVehicles");

    let vehicles = [];

    try {
        vehicles = JSON.parse(savedVehicles || "[]");

        if (!Array.isArray(vehicles)) {
            vehicles = [];
        }

    } catch (error) {
        vehicles = [];
    }

    // Display vehicles belonging to the logged-in user
    const userVehicles = vehicles.filter(function (vehicle) {
        return vehicle.ownerEmail &&
            user.email &&
            vehicle.ownerEmail.toLowerCase() ===
            user.email.toLowerCase();
    });

    vehicleList.innerHTML = "";

    if (userVehicles.length > 0) {

        userVehicles.forEach(function (vehicle) {

            const vehicleCard = document.createElement("div");
            vehicleCard.className = "profile-card";

            const plate = document.createElement("h3");
            plate.textContent = "🚗 " + vehicle.plateNumber;

            const type = document.createElement("p");
            type.textContent = "Vehicle Type: " + vehicle.vehicleType;

            const brand = document.createElement("p");
            brand.textContent = "Brand: " + vehicle.vehicleBrand;

            const model = document.createElement("p");
            model.textContent = "Model: " + vehicle.vehicleModel;

            const color = document.createElement("p");
            color.textContent = "Colour: " + vehicle.vehicleColor;


            // EDIT BUTTON
            const editButton = document.createElement("button");
            editButton.textContent = "✏️ Edit Vehicle";

            editButton.addEventListener("click", function () {

                const newPlate = prompt(
                    "Enter vehicle plate number:",
                    vehicle.plateNumber
                );

                if (newPlate === null) return;

                const newType = prompt(
                    "Enter vehicle type (Car or Motorcycle):",
                    vehicle.vehicleType
                );

                if (newType === null) return;

                const newBrand = prompt(
                    "Enter vehicle brand:",
                    vehicle.vehicleBrand
                );

                if (newBrand === null) return;

                const newModel = prompt(
                    "Enter vehicle model:",
                    vehicle.vehicleModel
                );

                if (newModel === null) return;

                const newColor = prompt(
                    "Enter vehicle colour:",
                    vehicle.vehicleColor
                );

                if (newColor === null) return;

                // Validate empty fields
                if (
                    !newPlate.trim() ||
                    !newType.trim() ||
                    !newBrand.trim() ||
                    !newModel.trim() ||
                    !newColor.trim()
                ) {
                    alert("Please fill in all vehicle details.");
                    return;
                }

                const updatedPlate = newPlate.trim().toUpperCase();

                // Check duplicate plate number
                const duplicate = vehicles.some(function (item) {
                    return item.plateNumber === updatedPlate &&
                        item !== vehicle;
                });

                if (duplicate) {
                    alert("This plate number is already registered.");
                    return;
                }

                // Update vehicle details
                vehicle.plateNumber = updatedPlate;
                vehicle.vehicleType = newType.trim();
                vehicle.vehicleBrand = newBrand.trim();
                vehicle.vehicleModel = newModel.trim();
                vehicle.vehicleColor = newColor.trim();

                localStorage.setItem(
                    "scpsVehicles",
                    JSON.stringify(vehicles)
                );

                alert("Vehicle details updated successfully!");

                location.reload();

            });


            // DELETE BUTTON
            const deleteButton = document.createElement("button");

            deleteButton.textContent = "🗑️ Delete Vehicle";

            deleteButton.style.backgroundColor = "#dc2626";
            deleteButton.style.color = "white";
            deleteButton.style.marginLeft = "10px";

            deleteButton.addEventListener("click", function () {

                const confirmDelete = confirm(
                    "Are you sure you want to delete vehicle " +
                    vehicle.plateNumber + "?"
                );

                if (!confirmDelete) {
                    return;
                }

                const vehicleIndex = vehicles.indexOf(vehicle);

                if (vehicleIndex !== -1) {
                    vehicles.splice(vehicleIndex, 1);
                }

                localStorage.setItem(
                    "scpsVehicles",
                    JSON.stringify(vehicles)
                );

                alert("Vehicle deleted successfully!");

                location.reload();

            });


            vehicleCard.appendChild(plate);
            vehicleCard.appendChild(type);
            vehicleCard.appendChild(brand);
            vehicleCard.appendChild(model);
            vehicleCard.appendChild(color);
            vehicleCard.appendChild(editButton);
            vehicleCard.appendChild(deleteButton);

            vehicleList.appendChild(vehicleCard);

        });

    } else {

        const message = document.createElement("p");

        message.textContent =
            "No registered vehicles found. Please register your vehicle.";

        vehicleList.appendChild(message);

    }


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


    // CALCULATE PAID AND OUTSTANDING AMOUNTS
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


    // UPDATE PAYMENT SUMMARY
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


    // FORMAT DATE AND TIME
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


            // SHOW PAYMENT DATE ONLY IF PAID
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
