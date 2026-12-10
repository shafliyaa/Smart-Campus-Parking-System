
/* =====================================
   SCPS JK DASHBOARD
   FRONTEND DEMONSTRATION VERSION
===================================== */


/* =====================================
   JK DASHBOARD ACCESS PROTECTION
===================================== */

if (sessionStorage.getItem("scpsJKAuthenticated") !== "true") {
    alert("Access denied! JK Officer login required.");
    window.location.href = "login.html";
}


/* =====================================
   SAMPLE CURRENT VIOLATIONS
===================================== */

const currentViolations = [
    {
        date: "10 Dec 2026",
        time: "10:30 AM",
        plate: "PXX 1234",
        user: "Ahmad Ali",
        faculty: "School of Computer Sciences",
        location: "Staff Parking Zone",
        type: "Unauthorized parking in Staff Zone",
        warning: "Warning issued",
        gracePeriod: "Expired - vehicle remained in restricted zone",
        fine: "RM10.00",
        payment: "Unpaid"
    },
    {
        date: "10 Dec 2026",
        time: "11:15 AM",
        plate: "PYY 5678",
        user: "Siti Aminah",
        faculty: "School of Engineering",
        location: "Staff Parking Zone",
        type: "Unauthorized parking in Staff Zone",
        warning: "Warning issued",
        gracePeriod: "Expired - vehicle remained in restricted zone",
        fine: "RM10.00",
        payment: "Unpaid"
    },
    {
        date: "10 Dec 2026",
        time: "12:00 PM",
        plate: "PZZ 9012",
        user: "Daniel Tan",
        faculty: "School of Management",
        location: "Student Parking Zone",
        type: "Parking violation",
        warning: "Warning issued",
        gracePeriod: "Completed",
        fine: "RM10.00",
        payment: "Paid"
    }
];


/* =====================================
   SAMPLE VIOLATION HISTORY
===================================== */

const violationHistory = [
    {
        date: "08 Dec 2026",
        time: "09:20 AM",
        plate: "PAA 1122",
        user: "Nur Aisyah",
        faculty: "School of Medical Sciences",
        location: "Staff Parking Zone",
        type: "Unauthorized parking in Staff Zone",
        warning: "Warning issued",
        gracePeriod: "Expired - vehicle remained in restricted zone",
        fine: "RM10.00",
        payment: "Paid"
    },
    {
        date: "07 Dec 2026",
        time: "02:45 PM",
        plate: "PBB 3344",
        user: "Muhammad Amir",
        faculty: "School of Computer Sciences",
        location: "Student Parking Zone",
        type: "Parking violation",
        warning: "Warning issued",
        gracePeriod: "Completed",
        fine: "RM10.00",
        payment: "Paid"
    },
    {
        date: "05 Dec 2026",
        time: "04:10 PM",
        plate: "PCC 5566",
        user: "Sarah Lee",
        faculty: "School of Engineering",
        location: "Staff Parking Zone",
        type: "Unauthorized parking in Staff Zone",
        warning: "Warning issued",
        gracePeriod: "Expired - vehicle remained in restricted zone",
        fine: "RM10.00",
        payment: "Unpaid"
    }
];


/* =====================================
   FILTERED RECORDS FOR EXPORT
===================================== */

let currentFilteredViolations = [...currentViolations];

let filteredViolationHistory = [...violationHistory];


/* =====================================
   DISPLAY VIOLATION RECORDS
===================================== */

function displayViolations(records, tableId) {

    const tableBody = document.getElementById(tableId);

    tableBody.innerHTML = "";

    if (records.length === 0) {

        tableBody.innerHTML = `
            <tr>
                <td colspan="7">No violation records found.</td>
            </tr>
        `;

        return;
    }

    records.forEach(record => {

        const row = document.createElement("tr");

        const paymentClass = record.payment === "Paid"
            ? "payment-paid"
            : "payment-unpaid";

        row.innerHTML = `
            <td>${record.date}<br>${record.time}</td>
            <td>${record.plate}</td>
            <td>${record.user}</td>
            <td>${record.faculty}</td>
            <td>${record.location}</td>

            <td>
                <span class="payment-status ${paymentClass}">
                    ${record.payment}
                </span>
            </td>

            <td>
                <button type="button" class="view-details-btn">
                    View Details
                </button>
            </td>
        `;

        row.querySelector(".view-details-btn")
            .addEventListener("click", function() {
                showViolationDetails(record);
            });

        tableBody.appendChild(row);
    });
}


/* =====================================
   SHOW VIOLATION DETAILS MODAL
===================================== */

function showViolationDetails(record) {

    const modal = document.getElementById("violationModal");
    const detailsContent = document.getElementById("violationDetailsContent");

    const paymentClass = record.payment === "Paid"
        ? "payment-paid"
        : "payment-unpaid";

    detailsContent.innerHTML = `

        <div class="violation-detail-grid">

            <div class="violation-detail-item">
                <strong>Violation Date</strong>
                <span>${record.date}</span>
            </div>

            <div class="violation-detail-item">
                <strong>Violation Time</strong>
                <span>${record.time}</span>
            </div>

            <div class="violation-detail-item">
                <strong>Vehicle Plate Number</strong>
                <span>${record.plate}</span>
            </div>

            <div class="violation-detail-item">
                <strong>Vehicle Owner</strong>
                <span>${record.user}</span>
            </div>

            <div class="violation-detail-item">
                <strong>School / Faculty</strong>
                <span>${record.faculty}</span>
            </div>

            <div class="violation-detail-item">
                <strong>Violation Location</strong>
                <span>${record.location}</span>
            </div>

            <div class="violation-detail-item">
                <strong>Violation Type</strong>
                <span>${record.type}</span>
            </div>

            <div class="violation-detail-item">
                <strong>Warning Status</strong>
                <span>${record.warning}</span>
            </div>

            <div class="violation-detail-item">
                <strong>10-Minute Grace Period</strong>
                <span>${record.gracePeriod}</span>
            </div>

            <div class="violation-detail-item">
                <strong>Fine Amount</strong>
                <span>${record.fine}</span>
            </div>

            <div class="violation-detail-item">
                <strong>Payment Status</strong>
                <span class="payment-status ${paymentClass}">
                    ${record.payment}
                </span>
            </div>

        </div>
    `;

    modal.classList.add("show");
}


/* =====================================
   CLOSE VIOLATION DETAILS MODAL
===================================== */

const violationModal = document.getElementById("violationModal");

document.getElementById("closeViolationModal")
    .addEventListener("click", function() {

        violationModal.classList.remove("show");

    });

violationModal.addEventListener("click", function(event) {

    if (event.target === violationModal) {
        violationModal.classList.remove("show");
    }

});


/* =====================================
   UPDATE DASHBOARD SUMMARY
===================================== */

function updateJKSummary() {

    const allViolations = [
        ...currentViolations,
        ...violationHistory
    ];

    const total = allViolations.length;

    const paid = allViolations.filter(
        record => record.payment === "Paid"
    ).length;

    const unpaid = allViolations.filter(
        record => record.payment === "Unpaid"
    ).length;

    document.getElementById("totalViolations").textContent = total;
    document.getElementById("unpaidFines").textContent = unpaid;
    document.getElementById("paidFines").textContent = paid;

    document.getElementById("historyCount").textContent =
        violationHistory.length;
}


/* =====================================
   SEARCH, PAYMENT FILTER & DATE FILTER
===================================== */

function setupViolationSearch(
    inputId,
    filterId,
    dateId,
    records,
    tableId
) {

    const searchInput = document.getElementById(inputId);
    const paymentFilter = document.getElementById(filterId);
    const dateFilter = document.getElementById(dateId);

    function applyFilters() {

        const searchValue = searchInput.value.trim().toLowerCase();
        const paymentValue = paymentFilter.value;
        const dateValue = dateFilter.value;

        const filteredRecords = records.filter(record => {

            const matchesSearch =
                record.plate.toLowerCase().includes(searchValue) ||
                record.user.toLowerCase().includes(searchValue) ||
                record.faculty.toLowerCase().includes(searchValue) ||
                record.location.toLowerCase().includes(searchValue);

            const matchesPayment =
                paymentValue === "all" ||
                record.payment === paymentValue;

            // Convert sample date into YYYY-MM-DD
            const recordDate = new Date(
                record.date + " " + record.time
            );

            const formattedDate =
                recordDate.getFullYear() + "-" +
                String(recordDate.getMonth() + 1).padStart(2, "0") + "-" +
                String(recordDate.getDate()).padStart(2, "0");

            const matchesDate =
                dateValue === "" ||
                formattedDate === dateValue;

            return matchesSearch && matchesPayment && matchesDate;
        });


        // SAVE FILTERED RECORDS FOR EXPORT
        if (tableId === "currentViolationList") {

            currentFilteredViolations = filteredRecords;

        } else if (tableId === "violationHistoryList") {

            filteredViolationHistory = filteredRecords;

        }

        displayViolations(filteredRecords, tableId);
    }

    searchInput.addEventListener("input", applyFilters);
    paymentFilter.addEventListener("change", applyFilters);
    dateFilter.addEventListener("change", applyFilters);
}


/* =====================================
   EXPORT VIOLATION RECORDS TO CSV
===================================== */

function exportViolationsToCSV(records, filename) {

    if (records.length === 0) {

        alert("No violation records available to export.");

        return;
    }

    const headers = [
        "Date",
        "Time",
        "Plate Number",
        "User",
        "School / Faculty",
        "Location",
        "Violation Type",
        "Warning Status",
        "Grace Period",
        "Fine Amount",
        "Payment Status"
    ];

    const csvRows = [headers];

    records.forEach(record => {

        csvRows.push([
            record.date,
            record.time,
            record.plate,
            record.user,
            record.faculty,
            record.location,
            record.type,
            record.warning,
            record.gracePeriod,
            record.fine,
            record.payment
        ]);

    });


    // CONVERT DATA INTO CSV FORMAT
    const csvContent = csvRows.map(row => {

        return row.map(value => {

            return `"${String(value ?? "").replace(/"/g, '""')}"`;

        }).join(",");

    }).join("\r\n");


    // CREATE EXCEL-COMPATIBLE CSV FILE
    const blob = new Blob(
        ["\uFEFF" + csvContent],
        { type: "text/csv;charset=utf-8;" }
    );

    const url = URL.createObjectURL(blob);

    const downloadLink = document.createElement("a");

    downloadLink.href = url;
    downloadLink.download = filename;

    document.body.appendChild(downloadLink);

    downloadLink.click();

    document.body.removeChild(downloadLink);

    URL.revokeObjectURL(url);

}


/* =====================================
   START JK DASHBOARD
===================================== */

displayViolations(
    currentViolations,
    "currentViolationList"
);

displayViolations(
    violationHistory,
    "violationHistoryList"
);

updateJKSummary();


/* CURRENT VIOLATIONS SEARCH & FILTER */

setupViolationSearch(
    "currentViolationSearch",
    "currentPaymentFilter",
    "currentDateFilter",
    currentViolations,
    "currentViolationList"
);


/* VIOLATION HISTORY SEARCH & FILTER */

setupViolationSearch(
    "historyViolationSearch",
    "historyPaymentFilter",
    "historyDateFilter",
    violationHistory,
    "violationHistoryList"
);


/* =====================================
   EXPORT CURRENT VIOLATIONS
===================================== */

document.getElementById("exportCurrentViolations")
    .addEventListener("click", function() {

        exportViolationsToCSV(
            currentFilteredViolations,
            "SCPS_Current_Violations.csv"
        );

    });


/* =====================================
   EXPORT VIOLATION HISTORY
===================================== */

document.getElementById("exportViolationHistory")
    .addEventListener("click", function() {

        exportViolationsToCSV(
            filteredViolationHistory,
            "SCPS_Violation_History.csv"
        );

    });


/* =====================================
   JK OFFICER LOGOUT
===================================== */

const logoutButton = document.querySelector(".logout-link");

logoutButton.addEventListener("click", function(event) {

    event.preventDefault();

    sessionStorage.removeItem("scpsJKAuthenticated");

    window.location.href = "login.html";

});


console.log("SCPS JK Dashboard Loaded Successfully");
