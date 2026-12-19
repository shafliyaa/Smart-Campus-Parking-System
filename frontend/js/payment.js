
/* ==================================
   SCPS MULTIPLE VIOLATION PAYMENTS
   DEMO MODE - LOCAL STORAGE
================================== */

document.addEventListener("DOMContentLoaded", function () {

    // GET REGISTERED USER
    let savedUser = JSON.parse(localStorage.getItem("scpsUser")) || {};

    const userName = savedUser.name || "User";
    const userPlate = savedUser.plate || "Not available";

    document.getElementById("paymentUserName").textContent = userName;
    document.getElementById("paymentUserRole").textContent =
        savedUser.role || "User";

    document.getElementById("paymentAvatar").textContent =
        userName.charAt(0).toUpperCase();

    // STORE RECORDS SEPARATELY FOR EACH USER
    const storageKey =
        "scpsDemoViolations_" + encodeURIComponent(savedUser.email || "guest");

    let violations = JSON.parse(localStorage.getItem(storageKey)) || [];

    // SUPPORT EXISTING RECORDS
    violations.forEach(function (violation) {
        if (!violation.violationAt) {
            violation.violationAt = violation.createdAt;
        }
    });

    // CREATE FIRST SAMPLE VIOLATION IF NO RECORD EXISTS
    if (violations.length === 0) {
        violations.push({
            id: "SCPS-001",
            type: "Unauthorized Parking",
            plate: userPlate,
            fee: 10,
            status: "unpaid",
            violationAt: new Date().toISOString(),
            paidAt: null
        });

        saveViolations();
    }

    const violationsList = document.getElementById("violationsList");
    const addButton = document.getElementById("addDemoViolationButton");

    function saveViolations() {
        localStorage.setItem(storageKey, JSON.stringify(violations));
    }

    // FORMAT DATE AND TIME
    function formatDateTime(dateValue) {
        if (!dateValue) return "Not available";

        const date = new Date(dateValue);

        if (isNaN(date.getTime())) return "Not available";

        return date.toLocaleString("en-MY", {
            day: "2-digit",
            month: "long",
            year: "numeric",
            hour: "2-digit",
            minute: "2-digit",
            hour12: true
        });
    }

    // DISPLAY ALL VIOLATIONS
    function displayViolations() {

        violationsList.innerHTML = "";

        violations.forEach(function (violation) {

            const card = document.createElement("div");
            card.className = "violation-card";

            const header = document.createElement("div");
            header.className = "violation-card-header";

            const title = document.createElement("h3");
            title.textContent = violation.id;

            const status = document.createElement("span");
            status.className = violation.status === "paid"
                ? "violation-paid"
                : "violation-unpaid";

            status.textContent = violation.status === "paid"
                ? "PAID"
                : "UNPAID";

            header.appendChild(title);
            header.appendChild(status);

            const type = document.createElement("p");
            type.textContent = "Violation: " + violation.type;

            const plate = document.createElement("p");
            plate.textContent = "Vehicle Plate: " + violation.plate;

            // VIOLATION DATE AND TIME
            const violationDate = document.createElement("p");
            violationDate.textContent =
                "Violation Date & Time: " +
                formatDateTime(
                    violation.violationAt || violation.createdAt
                );

            // PAYMENT DATE AND TIME
            const paymentDate = document.createElement("p");

            if (violation.status === "paid" && violation.paidAt) {

                paymentDate.textContent =
                    "Payment Date & Time: " +
                    formatDateTime(violation.paidAt);

            } else {

                paymentDate.textContent =
                    "Payment Date & Time: Not paid yet";

            }

            const footer = document.createElement("div");
            footer.className = "violation-card-footer";

            const fee = document.createElement("span");
            fee.className = "violation-fee";
            fee.textContent = "RM " + violation.fee.toFixed(2);

            footer.appendChild(fee);

            if (violation.status === "unpaid") {
                
                const payButton = document.createElement("button");
                payButton.className = "violation-pay-button";
                payButton.textContent = "💳 Confirm Payment";

                payButton.addEventListener("click", function () {
                    window.location.href = "../templates/make_payment.html";
                    /*const confirmed = confirm(
                        "Confirm your demonstration payment of RM " +
                        violation.fee.toFixed(2) + "?"
                    );

                    if (!confirmed) return;

                    // UPDATE PAYMENT DETAILS ONLY
                    violation.status = "paid";
                    violation.paidAt = new Date().toISOString();

                    // KEEP ORIGINAL VIOLATION DATE UNCHANGED
                    saveViolations();
                    displayViolations();

                    alert(
                        "Payment Successful!\n\n" +
                        "Violation: " + violation.id +
                        "\nAmount: RM " + violation.fee.toFixed(2)
                    );*/
                });

                footer.appendChild(payButton);

            } else {

                const paidMessage = document.createElement("span");
                paidMessage.className = "violation-paid";
                paidMessage.textContent = "✓ Payment Completed";

                footer.appendChild(paidMessage);
            }

            card.appendChild(header);
            card.appendChild(type);
            card.appendChild(plate);
            card.appendChild(violationDate);
            card.appendChild(paymentDate);
            card.appendChild(footer);

            violationsList.appendChild(card);
        });
    }

    // ADD ANOTHER DEMO VIOLATION
    addButton.addEventListener("click", function () {

        const nextNumber = violations.length + 1;

        const newViolation = {
            id: "SCPS-" + String(nextNumber).padStart(3, "0"),
            type: "Unauthorized Parking",
            plate: userPlate,
            fee: 10,
            status: "unpaid",
            violationAt: new Date().toISOString(),
            paidAt: null
        };

        violations.push(newViolation);

        saveViolations();
        displayViolations();

        alert("A new demo violation has been added.");
    });

    // INITIAL DISPLAY
    saveViolations();
    displayViolations();

});

console.log("SCPS Multiple Violation Payment System Loaded");
