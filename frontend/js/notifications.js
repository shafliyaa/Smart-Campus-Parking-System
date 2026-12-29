
/* ==================================
   SCPS NOTIFICATION SYSTEM
   LIVE DATABASE VERSION
================================== */

document.addEventListener("DOMContentLoaded", function () {

    const notificationList = document.getElementById("notificationList");
    const filterButtons = document.querySelectorAll(".notification-filter");

    // User information elements
    const userName = document.getElementById("userName");
    const userRole = document.getElementById("userRole");
    const userAvatar = document.getElementById("userAvatar");

    // Store notifications from backend
    let notifications = [];

    /* LOAD LOGGED-IN USER INFORMATION */
    async function loadUserInfo() {
        try {
            const response = await fetch("/api/profile");

            if (!response.ok) {
                throw new Error("Unable to load user information");
            }

            const data = await response.json();

            const name = data.fullname || data.name || "User";
            const role = data.role || "User";

            if (userName) {
                userName.textContent = name;
            }

            if (userRole) {
                userRole.textContent = role;
            }

            if (userAvatar) {
                userAvatar.textContent = name.charAt(0).toUpperCase();
            }

        } catch (error) {
            console.error("Error loading user information:", error);
        }
    }

    /* FORMAT DATE AND TIME */
    function formatDate(dateInput) {
        const date = new Date(dateInput);
        if (isNaN(date.getTime())) return dateInput;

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
            if (filter === "all") return true;
            return item.type === filter;
        });

        if (filteredNotifications.length === 0) {
            const emptyMessage = document.createElement("p");

            emptyMessage.textContent = notifications.length === 0
                ? "No notifications yet. You're all caught up!"
                : "No notifications available in this category.";

            notificationList.appendChild(emptyMessage);
            return;
        }

        filteredNotifications.forEach(function (item) {
            const card = document.createElement("div");
            card.className = "violation-notification-card " + (item.style || "warning-card");

            const icon = document.createElement("div");
            icon.className = "violation-notification-icon";
            icon.textContent = item.icon || "🔔";

            const content = document.createElement("div");
            content.className = "violation-notification-content";

            const heading = document.createElement("div");
            heading.className = "violation-notification-heading";

            const title = document.createElement("h3");
            title.textContent = item.title;

            const status = document.createElement("span");
            status.className = "notification-status " + (item.statusStyle || "warning-status");
            status.textContent = item.status || "Info";

            const message = document.createElement("p");
            message.textContent = item.message;

            const trigger = document.createElement("small");
            trigger.textContent = "Trigger: " + (item.trigger || "System Alert");

            const date = document.createElement("small");
            date.className = "notification-date";
            date.textContent = "Date: " + formatDate(item.createdAt);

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

    /* FETCH LIVE NOTIFICATIONS FROM FLASK API */
    async function loadNotifications() {
        try {
            const response = await fetch("/api/notifications");

            if (!response.ok) {
                notifications = [];
            } else {
                const data = await response.json();
                notifications = Array.isArray(data) ? data : [];
            }

        } catch (error) {
            console.log("Notifications API not connected yet:", error);
            notifications = [];
        }

        displayNotifications("all");
    }

    /* NOTIFICATION FILTER BUTTONS */
    filterButtons.forEach(function (button) {
        button.addEventListener("click", function () {

            filterButtons.forEach(function (item) {
                item.classList.remove("active");
            });

            button.classList.add("active");

            const selectedFilter = button.getAttribute("data-filter");
            displayNotifications(selectedFilter);
        });
    });

    /* INITIAL LOAD */
    loadUserInfo();
    loadNotifications();

});

console.log("SCPS Notification System Loaded Successfully");
