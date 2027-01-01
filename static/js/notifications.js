
document.addEventListener("DOMContentLoaded", function () {

    const notificationBell = document.getElementById("notificationBell");
    const notificationBadge = document.getElementById("notificationBadge");
    const notificationList = document.getElementById("notificationList");
    const notificationSubtitle = document.getElementById("notificationSubtitle");
    const markAllButton = document.getElementById("markAllNotificationsRead");

    if (!notificationBell || !notificationList) return;

    const API_URL = "/notifications/";

    // Escape HTML to prevent unsafe content rendering
    function escapeHTML(value) {
        return String(value ?? "").replace(/[&<>"']/g, function (char) {
            return {
                "&": "&amp;",
                "<": "&lt;",
                ">": "&gt;",
                '"': "&quot;",
                "'": "&#039;"
            }[char];
        });
    }

    // API request helper
    async function apiRequest(url, options = {}) {

        if (!window.CraftoraAuth ||
            typeof CraftoraAuth.apiFetch !== "function") {
            throw new Error("Authentication service is not available.");
        }

        return CraftoraAuth.apiFetch(url, options);
    }

    // Format notification date
    function formatDate(dateString) {

        if (!dateString) return "";

        const date = new Date(dateString);

        if (isNaN(date.getTime())) return "";

        return date.toLocaleString("en-IN", {
            day: "numeric",
            month: "short",
            hour: "2-digit",
            minute: "2-digit"
        });
    }

    // Update unread notification badge
    async function loadUnreadCount() {

        try {

            const response = await apiRequest(
                API_URL + "unread-count/"
            );

            if (!response.ok) {
                throw new Error("Unable to load unread count.");
            }

            const data = await response.json();
            const count = Number(data.unread_count) || 0;

            if (count > 0) {

                notificationBadge.textContent =
                    count > 99 ? "99+" : count;

                notificationBadge.classList.remove("d-none");

            } else {

                notificationBadge.classList.add("d-none");

            }

            notificationSubtitle.textContent =
                count > 0
                    ? `${count} unread notification(s)`
                    : "You're all caught up!";

        } catch (error) {

            console.error("Unread notification error:", error);

        }
    }

    // Get notification icon
    function getNotificationIcon(type) {

        const icons = {
            ORDER_PLACED: "bi-bag-check",
            PAYMENT_SUCCESS: "bi-credit-card",
            ORDER_SHIPPED: "bi-truck",
            ORDER_DELIVERED: "bi-box-seam",
            ORDER_CANCELLED: "bi-x-circle",
            NEW_ORDER: "bi-cart-check",
            CUSTOM_ORDER: "bi-palette",
            SELLER_REGISTERED: "bi-shop",
            SELLER_APPROVED: "bi-patch-check",
            SELLER_REJECTED: "bi-exclamation-circle",
            GENERAL: "bi-bell"
        };

        return icons[type] || "bi-bell";
    }

    // Display notification list
    function renderNotifications(notifications) {

        if (!notifications.length) {

            notificationList.innerHTML = `
                <div class="notification-empty">
                    <i class="bi bi-bell-slash"></i>
                    <p>No notifications yet</p>
                </div>
            `;

            return;
        }

        notificationList.innerHTML = notifications.map(item => {

            const icon = getNotificationIcon(item.notification_type);

            return `
                <a href="${escapeHTML(item.link || "#")}"
                   class="notification-item ${item.is_read ? "" : "unread"}"
                   data-notification-id="${Number(item.id)}">

                    <div class="notification-item-icon">
                        <i class="bi ${icon}"></i>
                    </div>

                    <div class="notification-item-content">

                        <strong>
                            ${escapeHTML(item.title)}
                        </strong>

                        <p>
                            ${escapeHTML(item.message)}
                        </p>

                        <small>
                            ${escapeHTML(formatDate(item.created_at))}
                        </small>

                    </div>

                    ${item.is_read ? "" : `
                        <span class="notification-unread-dot"></span>
                    `}

                </a>
            `;

        }).join("");

    }

    // Load notifications
    async function loadNotifications() {

        notificationList.innerHTML = `
            <div class="notification-empty">
                <i class="bi bi-arrow-repeat"></i>
                <p>Loading notifications...</p>
            </div>
        `;

        try {

            const response = await apiRequest(API_URL);

            if (!response.ok) {
                throw new Error("Unable to load notifications.");
            }

            const data = await response.json();

            // Supports both paginated and normal DRF responses
            const notifications = Array.isArray(data)
                ? data
                : (data.results || []);

            renderNotifications(notifications);

            await loadUnreadCount();

        } catch (error) {

            console.error("Notification loading error:", error);

            notificationList.innerHTML = `
                <div class="notification-empty">
                    <i class="bi bi-exclamation-circle"></i>
                    <p>Unable to load notifications.</p>
                </div>
            `;

        }
    }

    // Mark single notification as read
    async function markNotificationRead(id) {

        const response = await apiRequest(
            `${API_URL}${id}/read/`,
            {
                method: "PATCH",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    is_read: true
                })
            }
        );

        if (!response.ok) {
            throw new Error("Unable to mark notification as read.");
        }

        return response;
    }

    // Notification click
    notificationList.addEventListener("click", async function (event) {

        const item = event.target.closest(".notification-item");

        if (!item) return;

        event.preventDefault();

        const id = item.dataset.notificationId;
        const targetURL = item.getAttribute("href");

        try {

            if (item.classList.contains("unread")) {
                await markNotificationRead(id);
            }

            if (targetURL && targetURL !== "#") {
                window.location.href = targetURL;
            } else {
                await loadNotifications();
            }

        } catch (error) {

            console.error("Notification read error:", error);
            alert("Unable to update notification. Please try again.");

        }

    });

    // Mark all notifications as read
    if (markAllButton) {

        markAllButton.addEventListener("click", async function () {

            markAllButton.disabled = true;

            try {

                const response = await apiRequest(
                    API_URL + "mark-all-read/",
                    {
                        method: "POST"
                    }
                );

                if (!response.ok) {
                    throw new Error("Unable to mark all notifications as read.");
                }

                await loadNotifications();

            } catch (error) {

                console.error("Mark all read error:", error);
                alert("Unable to mark notifications as read.");

            } finally {

                markAllButton.disabled = false;

            }

        });

    }

    // Refresh whenever notification dropdown opens
    notificationBell.addEventListener("click", function () {
        loadNotifications();
    });

    // Initial unread count
    if (sessionStorage.getItem("craftora_access")) {
        loadUnreadCount();
    }

});
