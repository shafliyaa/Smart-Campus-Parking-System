
/* ==================================
   SCPS VEHICLE REGISTRATION
   FRONTEND DEMONSTRATION VERSION
================================== */

document.addEventListener("DOMContentLoaded", function () {

    const vehicleForm = document.getElementById("vehicleForm");
    const vehicleMessage = document.getElementById("vehicleMessage");

    vehicleForm.addEventListener("submit", function (event) {

        event.preventDefault();

        // Get registered user
        const savedUser = localStorage.getItem("scpsUser");

        if (!savedUser) {
            vehicleMessage.textContent =
                "Please log in before registering a vehicle.";
            vehicleMessage.style.color = "red";
            return;
        }

        const user = JSON.parse(savedUser);

        // Get vehicle details
        const plateNumber = document.getElementById("plateNumber")
            .value.trim().toUpperCase();

        const vehicleType = document.getElementById("vehicleType").value;
        const vehicleBrand = document.getElementById("vehicleBrand")
            .value.trim();
        const vehicleModel = document.getElementById("vehicleModel")
            .value.trim();
        const vehicleColor = document.getElementById("vehicleColor")
            .value.trim();

        // Get existing vehicles
        let vehicles = JSON.parse(
            localStorage.getItem("scpsVehicles") || "[]"
        );

        // Check duplicate plate number
        const duplicatePlate = vehicles.some(function (vehicle) {
            return vehicle.plateNumber === plateNumber;
        });

        if (duplicatePlate) {
            vehicleMessage.textContent =
                "This vehicle plate number is already registered.";
            vehicleMessage.style.color = "red";
            return;
        }

        // Create vehicle record
        const newVehicle = {
            ownerEmail: user.email,
            ownerName: user.name,
            ownerRole: user.role,
            plateNumber: plateNumber,
            vehicleType: vehicleType,
            vehicleBrand: vehicleBrand,
            vehicleModel: vehicleModel,
            vehicleColor: vehicleColor,
            registeredAt: new Date().toISOString()
        };

        // Save vehicle
        vehicles.push(newVehicle);

        localStorage.setItem(
            "scpsVehicles",
            JSON.stringify(vehicles)
        );

        vehicleMessage.textContent =
            "Vehicle registered successfully!";
        vehicleMessage.style.color = "green";

        vehicleForm.reset();

    });

});
