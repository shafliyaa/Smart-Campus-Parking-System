
/* ==================================
   SCPS VEHICLE REGISTRATION
   FLASK + TiDB VERSION
================================== */

document.addEventListener("DOMContentLoaded", function () {

    const vehicleForm = document.getElementById("vehicleForm");
    const vehicleMessage = document.getElementById("vehicleMessage");

    vehicleForm.addEventListener("submit", async function (event) {

        event.preventDefault();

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

        // Check whether plate number is entered
        if (!plateNumber) {
            vehicleMessage.textContent =
                "Please enter your vehicle plate number.";
            vehicleMessage.style.color = "red";
            return;
        }

        try {

            // Send vehicle details to Flask backend
            const response = await fetch("/api/register-vehicle", {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                credentials: "include",

                body: JSON.stringify({
                    plate_number: plateNumber,
                    vehicle_type: vehicleType,
                    vehicle_brand: vehicleBrand,
                    vehicle_model: vehicleModel,
                    vehicle_color: vehicleColor
                })
            });

            const result = await response.json();

            // Registration successful
            if (response.ok) {

                vehicleMessage.textContent =
                    "Vehicle registered successfully!";

                vehicleMessage.style.color = "green";

                // Clear form after successful registration
                vehicleForm.reset();

            } else {

                // Display backend error message
                vehicleMessage.textContent =
                    result.message ||
                    "Vehicle registration failed.";

                vehicleMessage.style.color = "red";
            }

        } catch (error) {

            console.error("Vehicle registration error:", error);

            vehicleMessage.textContent =
                "Unable to connect to the server. Please try again.";

            vehicleMessage.style.color = "red";
        }

    });

});
