
/* ==================================
   SCPS NOTIFICATION SYSTEM
   FRONTEND DEMONSTRATION VERSION
================================== */

document.addEventListener("DOMContentLoaded", function () {

    const notificationList =
        document.getElementById("notificationList");

    const filterButtons =
        document.querySelectorAll(".notification-filter");


    /* SAMPLE NOTIFICATION DATA */

    const notifications = [

        {
            id: 1,
            type: "violation",
            icon: "⚠️",
            title: "Unauthorised Parking – Staff Zone",
            message: "Your vehicle has been detected in a Staff Parking space. Please move your vehicle within the permitted 10-minute grace period.",
            trigger: "Student vehicle detected in Staff Parking",
            status: "Initial Alert",
            style: "warning-card",
            statusStyle: "warning-status",
            createdAt: new Date()
        },

        {
            id: 2,
            type: "violation",
            icon: "⏰",
            title: "Parking Warning – 2 Minutes Remaining",
            message: "Your 10-minute grace period is almost over. Please move your vehicle immediately to avoid enforcement action.",
            trigger: "8 minutes have passed",
            status: "Reminder",
            style: "reminder-card",
            statusStyle: "reminder-status",
            createdAt: new Date()
        },

        {
            id: 3,
            type: "violation",
            icon: "🚨",
            title: "Parking Violation – Action Required",
            message: "Your 10-minute grace period has expired. The Jawatankuasa Kerja may take enforcement action, including clamping your vehicle or requiring payment of the applicable fine.",
            trigger: "10 minutes have passed and the vehicle remains in Staff Parking",
            status: "Grace Period Expired",
            style: "danger-card",
            statusStyle: "danger-status",
            createdAt: new Date()
        },

        {
            id: 4,
            type: "payment",
            icon: "💳",
            title: "Parking Violation Fee Due",
            message: "You have an outstanding parking violation fee of RM 10.00. Please proceed to the Payment Centre.",
            trigger: "Outstanding payment detected",
            status: "Payment Due",
            style: "warning-card",
            statusStyle: "warning-status",
            createdAt: new Date(),
            link: "payment.html"
        },

        {
            id: 5,
            type: "resolved",
            icon: "✅",
            title: "Parking Violation Resolved",
            message: "Your previous parking violation has been resolved. Thank you for taking the necessary action.",
            trigger: "Demonstration resolved notification",
            status: "Resolved",
            style: "reminder-card",
            statusStyle: "reminder-status",
            createdAt: new Date()
        }

    ];


    /* FORMAT DATE AND TIME */

    function formatDate(date) {

        return date.toLocaleString("en-MY", {
            day: "2-digit",
            month: "short",
            year: "numeric",
            hour: "2-digit",
            minute: "2-digit"
        });

    }


    /* DISPLAY NOTIFICATIONS */

    function displayNotifications(filter = "all") {

        notificationList.innerHTML = "";

        const filteredNotifications = notifications.filter(function (item) {

            if (filter === "all") {
                return true;
            }

            return item.type === filter;

        });


        if (filteredNotifications.length === 0) {

            const emptyMessage = document.createElement("p");

            emptyMessage.textContent =
                "No notifications available in this category.";

            notificationList.appendChild(emptyMessage);

            return;

        }


        filteredNotifications.forEach(function (item) {

            const card = document.createElement("div");

            card.className =
                "violation-notification-card " + item.style;


            const icon = document.createElement("div");

            icon.className = "violation-notification-icon";
            icon.textContent = item.icon;


            const content = document.createElement("div");

            content.className =
                "violation-notification-content";


            const heading = document.createElement("div");

            heading.className =
                "violation-notification-heading";


            const title = document.createElement("h3");

            title.textContent = item.title;


            const status = document.createElement("span");

            status.className =
                "notification-status " + item.statusStyle;

            status.textContent = item.status;


            const message = document.createElement("p");

            message.textContent = item.message;


            const trigger = document.createElement("small");

            trigger.textContent =
                "Trigger: " + item.trigger;


            const date = document.createElement("small");

            date.className = "notification-date";

            date.textContent =
                "Date: " + formatDate(item.createdAt);


            heading.appendChild(title);
            heading.appendChild(status);

            content.appendChild(heading);
            content.appendChild(message);
            content.appendChild(trigger);
            content.appendChild(date);


            if (item.link) {

                const link = document.createElement("a");

                link.href = item.link;
                link.textContent = "Go to Payment Centre →";
                link.className = "notification-action-link";

                content.appendChild(link);

            }


            card.appendChild(icon);
            card.appendChild(content);

            notificationList.appendChild(card);

        });

    }


    /* NOTIFICATION FILTER BUTTONS */

    filterButtons.forEach(function (button) {

        button.addEventListener("click", function () {

            filterButtons.forEach(function (item) {
                item.classList.remove("active");
            });

            button.classList.add("active");

            const selectedFilter =
                button.getAttribute("data-filter");

            displayNotifications(selectedFilter);

        });

    });


    /* INITIAL DISPLAY */

    displayNotifications("all");

});


console.log("SCPS Notification System Loaded Successfully");
