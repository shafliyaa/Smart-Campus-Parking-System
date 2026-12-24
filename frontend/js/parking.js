
/* =====================================
   SCPS PARKING MAP SAMPLE DATA
===================================== */

const studentParking = [
    { id: "S01", status: "available" },
    { id: "S02", status: "occupied" },
    { id: "S03", status: "available" },
    { id: "S04", status: "occupied" },
    { id: "S05", status: "available" },
    { id: "S06", status: "available" }
];

const staffParking = [
    { id: "T01", status: "occupied" },
    { id: "T02", status: "available" },
    { id: "T03", status: "available" },
    { id: "T04", status: "occupied" }
];


/* =====================================
   DISPLAY PARKING SPACES
===================================== */

function displayMapSlots(slots, containerId) {

    const container = document.getElementById(containerId);

    container.innerHTML = "";

    slots.forEach(slot => {

        const slotElement = document.createElement("div");
        slotElement.classList.add("map-slot");

        let icon = "🟢";
        let statusClass = "slot-available";
        let statusText = "Available";

        if (slot.status === "occupied") {
            icon = "🔴";
            statusClass = "slot-occupied";
            statusText = "Occupied";
        }

        if (slot.status === "unknown") {
            icon = "⚪";
            statusClass = "slot-unknown";
            statusText = "Unknown";
        }

        slotElement.classList.add(statusClass);

        if (slot.status === "available") {
            slotElement.style.cursor = "pointer";
            slotElement.title = "Click to view on campus map";
            slotElement.addEventListener("click", function() {
                window.location.href = `/campus-map?slot=${slot.id}`;
            });
        }

        slotElement.innerHTML = `
            <span class="slot-icon">${icon}</span>
            <span>${slot.id}</span>
            <small>${statusText}</small>
        `;

        container.appendChild(slotElement);

    });
}


/* =====================================
   UPDATE PARKING SUMMARY
===================================== */

function updateMapSummary() {

    const allSlots = [...studentParking, ...staffParking];

    const total = allSlots.length;

    const available = allSlots.filter(
        slot => slot.status === "available"
    ).length;

    const occupied = allSlots.filter(
        slot => slot.status === "occupied"
    ).length;

    document.getElementById("mapTotal").textContent = total;

    document.getElementById("mapAvailable").textContent = available;

    document.getElementById("mapOccupied").textContent = occupied;

}


/* =====================================
   PARKING ZONE FILTER
===================================== */

function setupMapFilters() {

    const filterButtons = document.querySelectorAll(".map-filter");

    const studentZone = document.getElementById("studentZone");

    const staffZone = document.getElementById("staffZone");

    filterButtons.forEach(button => {

        button.addEventListener("click", function() {

            // Remove active style from all buttons
            filterButtons.forEach(btn => {
                btn.classList.remove("active");
            });

            // Highlight selected button
            this.classList.add("active");

            const filter = this.dataset.filter;

            if (filter === "all") {
                studentZone.style.display = "block";
                staffZone.style.display = "block";
            }

            else if (filter === "student") {
                studentZone.style.display = "block";
                staffZone.style.display = "none";
            }

            else if (filter === "staff") {
                studentZone.style.display = "none";
                staffZone.style.display = "block";
            }

        });

    });

}



/* =====================================
   DISPLAY PARKING SPACES
===================================== */

function displayMapSlots(slots, containerId) {

    const container = document.getElementById(containerId);

    container.innerHTML = "";

    slots.forEach(slot => {

        const slotElement = document.createElement("div");
        slotElement.classList.add("map-slot");

        let icon = "🅿️";
        let statusClass = "slot-available";
        let statusText = "Available";

        if (slot.status === "occupied") {
            icon = "🚗";
            statusClass = "slot-occupied";
            statusText = "Occupied";
        }

        if (slot.status === "unknown") {
            icon = "❔";
            statusClass = "slot-unknown";
            statusText = "Unknown";
        }

        slotElement.classList.add(statusClass);

        slotElement.innerHTML = `
            <span class="slot-icon">${icon}</span>
            <strong>${slot.id}</strong>
            <small>${statusText}</small>
        `;

        if (slot.status === "available") {
         slotElement.style.cursor = "pointer";
         slotElement.title = "Click to view on campus map";
         slotElement.addEventListener("click", function() {
             window.location.href = `/campus-map?slot=${slot.id}`;
         });
     }

        container.appendChild(slotElement);

    });
}

/* START PARKING MAP */

displayMapSlots(studentParking, "studentMapSlots");

displayMapSlots(staffParking, "staffMapSlots");

updateMapSummary();

setupMapFilters();

console.log("SCPS Parking Map Loaded Successfully");


/* =====================================
   PARKING MAP ZOOM CONTROLS
===================================== */

let mapZoom = 1;

const studentGrid = document.getElementById("studentMapSlots");
const staffGrid = document.getElementById("staffMapSlots");

function updateMapZoom() {
    studentGrid.style.transform = `scale(${mapZoom})`;
    staffGrid.style.transform = `scale(${mapZoom})`;
}

document.getElementById("zoomIn").addEventListener("click", function() {
    if (mapZoom < 1.5) {
        mapZoom += 0.1;
        updateMapZoom();
    }
});

document.getElementById("zoomOut").addEventListener("click", function() {
    if (mapZoom > 0.7) {
        mapZoom -= 0.1;
        updateMapZoom();
    }
});

document.getElementById("zoomReset").addEventListener("click", function() {
    mapZoom = 1;
    updateMapZoom();
});
