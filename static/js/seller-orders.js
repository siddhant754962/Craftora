
document.addEventListener("DOMContentLoaded", () => {

    // =========================================
    // API CONFIGURATION
    // =========================================

    const API_URL = "/orders/seller/fulfillments/";
    const AUTO_REFRESH_INTERVAL = 15000;

    const loading = document.getElementById("ordersLoading");
    const errorBox = document.getElementById("ordersError");
    const tableWrapper = document.getElementById("ordersTableWrapper");
    const emptyBox = document.getElementById("ordersEmpty");
    const tableBody = document.getElementById("sellerOrdersTableBody");

    const searchInput = document.getElementById("orderSearch");
    const statusFilter = document.getElementById("orderStatusFilter");

    const totalOrders = document.getElementById("totalOrders");
    const pendingOrders = document.getElementById("pendingOrders");
    const shippedOrders = document.getElementById("shippedOrders");
    const deliveredOrders = document.getElementById("deliveredOrders");

    // Modal elements
    const modalElement = document.getElementById("sellerOrderModal");

    const modalOrderNumber = document.getElementById("modalOrderNumber");
    const modalFulfillmentId = document.getElementById("modalFulfillmentId");
    const modalCurrentStatus = document.getElementById("modalCurrentStatus");

    const modalOrderItems = document.getElementById("modalOrderItems");
    const modalLoading = document.getElementById("modalOrderLoading");
    const modalError = document.getElementById("modalOrderError");
    const modalContent = document.getElementById("modalOrderContent");

    const fulfillmentForm = document.getElementById("fulfillmentUpdateForm");
    const fulfillmentStatus = document.getElementById("fulfillmentStatus");
    const trackingNumber = document.getElementById("trackingNumber");
    const shippingProvider = document.getElementById("shippingProvider");

    const updateButton = document.getElementById("updateFulfillmentButton");
    const updateMessage = document.getElementById("fulfillmentUpdateMessage");

    let allOrders = [];
    let currentFulfillmentId = null;
    let currentPaymentStatus = "PENDING";
    let currentPaymentMethod = "RAZORPAY";

    let orderModal = null;
    let isLoadingOrders = false;
    let isUpdatingFulfillment = false;

    if (modalElement && window.bootstrap) {
        orderModal = bootstrap.Modal.getOrCreateInstance(modalElement);
    }

    // =========================================
    // AUTHENTICATION
    // =========================================

    if (!window.CraftoraAuth || !CraftoraAuth.isLoggedIn()) {

        loading.classList.add("d-none");

        errorBox.innerHTML = `
            Please login to access seller orders.

            <a href="/accounts/login-page/" class="alert-link">
                Login Now
            </a>
        `;

        errorBox.classList.remove("d-none");
        return;
    }

    // =========================================
    // HTML ESCAPE
    // =========================================

    function escapeHTML(value) {
        return String(value ?? "").replace(/[&<>"']/g, char => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        })[char]);
    }

    // =========================================
    // DATE FORMAT
    // =========================================

    function formatDate(value) {

        if (!value) return "—";

        const date = new Date(value);

        if (Number.isNaN(date.getTime())) return "—";

        return date.toLocaleDateString("en-IN", {
            day: "2-digit",
            month: "short",
            year: "numeric"
        });
    }

    // =========================================
    // STATUS FORMAT
    // =========================================

    function statusClass(status) {
        return `status-${String(status || "").toLowerCase()}`;
    }

    function formatStatus(status) {
        return String(status || "UNKNOWN").replaceAll("_", " ");
    }

    // =========================================
    // PAYMENT STATUS
    // =========================================

    function normalizePaymentStatus(status) {
        return String(status || "PENDING").trim().toUpperCase();
    }

    function normalizePaymentMethod(method) {
        return String(method || "RAZORPAY").trim().toUpperCase();
    }

    function getPaymentStatusBadge(status) {

        const paymentStatus = normalizePaymentStatus(status);

        const badgeClasses = {
            PAID: "bg-success",
            PENDING: "bg-warning text-dark",
            FAILED: "bg-danger",
            REFUNDED: "bg-secondary",
            AUTHORIZED: "bg-info text-dark",
            CREATED: "bg-secondary"
        };

        const badgeClass = badgeClasses[paymentStatus] || "bg-secondary";

        return `
            <span class="badge ${badgeClass}">
                ${escapeHTML(formatStatus(paymentStatus))}
            </span>
        `;
    }

    function isPaymentConfirmed(status) {
        return normalizePaymentStatus(status) === "PAID";
    }

    // =========================================
    // PRICE FORMAT
    // =========================================

    function formatPrice(value) {

        return Number(value || 0).toLocaleString("en-IN", {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        });
    }

    // =========================================
    // ORDER ITEMS SUMMARY
    // =========================================

    function getItemsSummary(items) {

        if (!Array.isArray(items) || !items.length) {
            return "No items";
        }

        return items.map(item => {

            const name = escapeHTML(item.product_name || "Product");
            const quantity = Number(item.quantity) || 0;

            return `
                <div class="small mb-1">
                    ${name}
                    <strong>× ${quantity}</strong>
                </div>
            `;

        }).join("");
    }

    // =========================================
    // UPDATE STATISTICS
    // =========================================

    function updateStatistics(orders) {

        totalOrders.textContent = orders.length;

        pendingOrders.textContent = orders.filter(
            order => order.status === "PENDING"
        ).length;

        shippedOrders.textContent = orders.filter(
            order => order.status === "SHIPPED"
        ).length;

        deliveredOrders.textContent = orders.filter(
            order => order.status === "DELIVERED"
        ).length;
    }

    // =========================================
    // RENDER ORDERS
    // =========================================

    function renderOrders(orders) {

        tableBody.innerHTML = "";

        if (!orders.length) {

            tableWrapper.classList.add("d-none");
            emptyBox.classList.remove("d-none");

            return;
        }

        emptyBox.classList.add("d-none");
        tableWrapper.classList.remove("d-none");

        tableBody.innerHTML = orders.map(order => {

            const orderNumber = escapeHTML(
                order.order_number || "N/A"
            );

            const fulfillmentId = escapeHTML(order.id);

            const status = escapeHTML(order.status);

            const paymentBadge = getPaymentStatusBadge(
                order.payment_status
            );

            const date = formatDate(order.created_at);

            return `
                <tr>

                    <td>
                        <strong class="order-number">
                            #${orderNumber.slice(0, 8)}
                        </strong>

                        <div class="text-muted small">
                            ${orderNumber}
                        </div>
                    </td>

                    <td>
                        <strong>
                            Fulfillment #${fulfillmentId}
                        </strong>
                    </td>

                    <td>
                        ${getItemsSummary(order.items)}
                    </td>

                    <td>
                        ${date}
                    </td>

                    <td>
                        <span class="order-status ${statusClass(status)}">
                            ${formatStatus(status)}
                        </span>
                    </td>

                    <td>
                        ${paymentBadge}
                    </td>

                    <td>
                        <button
                            type="button"
                            class="view-order-btn"
                            data-fulfillment-id="${fulfillmentId}"
                        >
                            <i class="bi bi-eye me-1"></i>
                            Details
                        </button>
                    </td>

                </tr>
            `;

        }).join("");
    }

    // =========================================
    // FILTER ORDERS
    // =========================================

    function applyFilters() {

        const search = searchInput.value.trim().toLowerCase();

        const selectedStatus = statusFilter.value;

        const filteredOrders = allOrders.filter(order => {

            const orderNumber = String(
                order.order_number || ""
            ).toLowerCase();

            const fulfillmentId = String(
                order.id || ""
            ).toLowerCase();

            const itemNames = (order.items || [])
                .map(item => item.product_name || "")
                .join(" ")
                .toLowerCase();

            const matchesSearch =
                orderNumber.includes(search) ||
                fulfillmentId.includes(search) ||
                itemNames.includes(search);

            const matchesStatus =
                !selectedStatus ||
                selectedStatus === "ALL" ||
                order.status === selectedStatus;

            return matchesSearch && matchesStatus;

        });

        renderOrders(filteredOrders);
    }

    // =========================================
    // LOAD ORDERS
    // =========================================

    async function loadOrders(options = {}) {

        const silent = options.silent === true;

        // Prevent overlapping API requests.
        if (isLoadingOrders) return;

        isLoadingOrders = true;

        if (!silent) {
            loading.classList.remove("d-none");
            errorBox.classList.add("d-none");
        }

        try {

            const response = await CraftoraAuth.apiFetch(API_URL);

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.detail ||
                    "Unable to load seller orders."
                );
            }

            allOrders = Array.isArray(data)
                ? data
                : (
                    Array.isArray(data.results)
                        ? data.results
                        : []
                );

            updateStatistics(allOrders);

            applyFilters();

            if (!silent) {
                errorBox.classList.add("d-none");
            }

        } catch (error) {

            console.error("Seller orders error:", error);

            // Background refresh should not hide existing dashboard.
            if (!silent) {

                errorBox.textContent =
                    error.message ||
                    "Something went wrong while loading orders.";

                errorBox.classList.remove("d-none");
            }

        } finally {

            if (!silent) {
                loading.classList.add("d-none");
            }

            isLoadingOrders = false;
        }
    }

    // =========================================
    // MODAL LOADING STATE
    // =========================================

    function showModalLoading() {

        modalLoading.classList.remove("d-none");
        modalContent.classList.add("d-none");
        modalError.classList.add("d-none");
    }

    function hideModalLoading() {

        modalLoading.classList.add("d-none");
        modalContent.classList.remove("d-none");
    }

    // =========================================
    // RENDER MODAL PRODUCTS
    // =========================================

    function renderModalItems(items) {

        if (!Array.isArray(items) || !items.length) {

            return `
                <div class="alert alert-light">
                    No product information available.
                </div>
            `;
        }

        return items.map(item => {

            const image = item.product_image;

            const productName = escapeHTML(
                item.product_name || "Product"
            );

            const quantity = Number(item.quantity || 0);

            const unitPrice = formatPrice(item.unit_price);

            const totalPrice = formatPrice(item.total_price);

            return `
                <div class="modal-product d-flex
                    align-items-center gap-3 mb-3">

                    ${
                        image
                            ? `
                                <img
                                    src="${escapeHTML(image)}"
                                    class="modal-product-image"
                                    alt="${productName}"
                                >
                            `
                            : `
                                <div class="modal-product-image
                                    d-flex align-items-center
                                    justify-content-center">

                                    <i class="bi bi-image fs-3"></i>

                                </div>
                            `
                    }

                    <div class="flex-grow-1">

                        <h6 class="fw-bold mb-1">
                            ${productName}
                        </h6>

                        <small class="text-muted">
                            Quantity: ${quantity}
                        </small>

                        <div class="small text-muted">
                            Unit Price: ₹${unitPrice}
                        </div>

                    </div>

                    <strong>
                        ₹${totalPrice}
                    </strong>

                </div>
            `;

        }).join("");
    }

    // =========================================
    // SET STATUS OPTIONS
    // =========================================

    function setStatusOptions(currentStatus, paymentStatus, paymentMethod) {

        const transitions = {
            PENDING: ["CONFIRMED"],
            CONFIRMED: ["PROCESSING"],
            PROCESSING: ["SHIPPED"],
            SHIPPED: ["DELIVERED"],
            DELIVERED: [],
            CANCELLED: []
        };

        const current = String(currentStatus || "").trim().toUpperCase();
        const payment = normalizePaymentStatus(paymentStatus);
        const method = normalizePaymentMethod(paymentMethod);

        let allowedStatuses = transitions[current] || [];

        // Razorpay requires verified payment before delivery.
        // COD allows Delivered, with cash confirmation on submit.
        if (
            allowedStatuses.includes("DELIVERED") &&
            method !== "COD" &&
            !isPaymentConfirmed(payment)
        ) {
            allowedStatuses = allowedStatuses.filter(
                status => status !== "DELIVERED"
            );
        }

        fulfillmentStatus.innerHTML = `
            <option value="">Select next status</option>
        `;

        allowedStatuses.forEach(status => {

            const option = document.createElement("option");

            option.value = status;
            option.textContent = formatStatus(status);

            fulfillmentStatus.appendChild(option);
        });

        const canUpdate = allowedStatuses.length > 0;

        fulfillmentStatus.disabled = !canUpdate;
        trackingNumber.disabled = !canUpdate;
        shippingProvider.disabled = !canUpdate;
        updateButton.disabled = !canUpdate;

        if (current === "SHIPPED" && method === "COD") {

            updateMessage.className = "alert alert-info mt-3";

            updateMessage.textContent =
                "COD order: select Delivered only after receiving the full cash payment. You will be asked to confirm.";

            updateMessage.classList.remove("d-none");

        } else if (
            current === "SHIPPED" &&
            method !== "COD" &&
            !isPaymentConfirmed(payment)
        ) {

            updateMessage.className = "alert alert-warning mt-3";

            updateMessage.textContent =
                "Razorpay payment is not confirmed yet. This order cannot be marked as Delivered.";

            updateMessage.classList.remove("d-none");

        } else if (!canUpdate) {

            updateMessage.className = "alert alert-secondary mt-3";

            updateMessage.textContent =
                "This fulfillment cannot be updated further.";

            updateMessage.classList.remove("d-none");

        } else {

            updateMessage.classList.add("d-none");
        }
    }

    // =========================================
    // REFRESH OPEN MODAL DATA
    // =========================================

    async function refreshOpenModal() {

        if (!currentFulfillmentId || !orderModal || !modalElement.classList.contains("show")) {
            return;
        }

        // Do not refresh while seller is submitting an update.
        if (isUpdatingFulfillment) return;

        try {

            const response = await CraftoraAuth.apiFetch(
                `${API_URL}${encodeURIComponent(currentFulfillmentId)}/`
            );

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.detail ||
                    "Unable to refresh order details."
                );
            }

            // Preserve seller's currently typed tracking information.
            const previousTrackingNumber = trackingNumber.value;
            const previousShippingProvider = shippingProvider.value;

            currentPaymentStatus = normalizePaymentStatus(
                data.payment_status
            );

            currentPaymentMethod = normalizePaymentMethod(
                data.payment_method
            );

            modalOrderNumber.textContent =
                `Order: ${data.order_number || "N/A"}`;

            modalFulfillmentId.textContent =
                data.id ?? "—";

            modalCurrentStatus.textContent =
                `${formatStatus(data.status)} | ${currentPaymentMethod} | Payment: ${currentPaymentStatus}`;

            modalOrderItems.innerHTML =
                renderModalItems(data.items);

            // Do not overwrite user input if they have started editing.
            if (document.activeElement !== trackingNumber) {
                trackingNumber.value =
                    data.tracking_number || previousTrackingNumber;
            }

            if (document.activeElement !== shippingProvider) {
                shippingProvider.value =
                    data.shipping_provider || previousShippingProvider;
            }

            setStatusOptions(
                data.status,
                currentPaymentStatus,
                currentPaymentMethod
            );

        } catch (error) {

            console.error("Modal auto-refresh error:", error);
        }
    }

    // =========================================
    // OPEN ORDER DETAILS
    // =========================================

    async function openOrderDetails(fulfillmentId) {

        if (!orderModal) {

            alert(
                "Bootstrap modal is not available. Please check base.html."
            );

            return;
        }

        currentFulfillmentId = fulfillmentId;

        currentPaymentStatus = "PENDING";
        currentPaymentMethod = "RAZORPAY";

        fulfillmentForm.reset();

        updateMessage.className = "alert d-none mt-3";
        updateMessage.textContent = "";

        modalOrderNumber.textContent = "";
        modalFulfillmentId.textContent = "—";
        modalCurrentStatus.textContent = "—";

        modalOrderItems.innerHTML = "";

        fulfillmentStatus.disabled = false;
        trackingNumber.disabled = false;
        shippingProvider.disabled = false;
        updateButton.disabled = false;

        showModalLoading();

        orderModal.show();

        try {

            const response = await CraftoraAuth.apiFetch(
                `${API_URL}${encodeURIComponent(fulfillmentId)}/`
            );

            const data = await response.json();

            if (!response.ok) {

                throw new Error(
                    data.detail ||
                    "Unable to load order details."
                );
            }

            currentPaymentStatus = normalizePaymentStatus(
                data.payment_status
            );

            currentPaymentMethod = normalizePaymentMethod(
                data.payment_method
            );

            modalOrderNumber.textContent =
                `Order: ${data.order_number || "N/A"}`;

            modalFulfillmentId.textContent =
                data.id ?? "—";

            modalCurrentStatus.textContent =
                `${formatStatus(data.status)} | ${currentPaymentMethod} | Payment: ${currentPaymentStatus}`;

            modalOrderItems.innerHTML =
                renderModalItems(data.items);

            trackingNumber.value =
                data.tracking_number || "";

            shippingProvider.value =
                data.shipping_provider || "";

            setStatusOptions(
                data.status,
                currentPaymentStatus,
                currentPaymentMethod
            );

            hideModalLoading();

        } catch (error) {

            console.error("Order detail error:", error);

            modalLoading.classList.add("d-none");
            modalContent.classList.add("d-none");

            modalError.textContent =
                error.message ||
                "Unable to load order details.";

            modalError.classList.remove("d-none");
        }
    }

    // =========================================
    // DETAILS BUTTON EVENT
    // =========================================

    tableBody.addEventListener("click", event => {

        const button = event.target.closest(
            ".view-order-btn"
        );

        if (!button) return;

        const fulfillmentId =
            button.dataset.fulfillmentId;

        if (!fulfillmentId) return;

        openOrderDetails(fulfillmentId);
    });

    // =========================================
    // UPDATE FULFILLMENT
    // =========================================

    fulfillmentForm.addEventListener("submit", async event => {

        event.preventDefault();

        if (!currentFulfillmentId) {
            return;
        }

        const newStatus = fulfillmentStatus.value;

        if (!newStatus) {

            updateMessage.className =
                "alert alert-warning mt-3";

            updateMessage.textContent =
                "Please select the next fulfillment status.";

            updateMessage.classList.remove("d-none");

            return;
        }

        // Razorpay delivery requires verified payment.
        if (
            newStatus === "DELIVERED" &&
            currentPaymentMethod !== "COD" &&
            !isPaymentConfirmed(currentPaymentStatus)
        ) {

            updateMessage.className = "alert alert-danger mt-3";

            updateMessage.textContent =
                "Razorpay payment is not confirmed. This order cannot be marked as Delivered.";

            updateMessage.classList.remove("d-none");

            return;
        }

        // COD delivery requires explicit seller confirmation.
        let cashReceived = false;

        if (
            newStatus === "DELIVERED" &&
            currentPaymentMethod === "COD"
        ) {

            cashReceived = window.confirm(
                "Confirm that you have received the FULL order amount in cash from the customer?\n\n" +
                "Choose OK only if the cash has actually been received. If not, choose Cancel."
            );

            if (!cashReceived) {

                updateMessage.className = "alert alert-warning mt-3";

                updateMessage.textContent =
                    "Delivery was not marked as Delivered because cash receipt was not confirmed.";

                updateMessage.classList.remove("d-none");

                return;
            }
        }

        // Tracking number is compulsory before shipping.
        if (
            newStatus === "SHIPPED" &&
            !trackingNumber.value.trim()
        ) {

            updateMessage.className =
                "alert alert-warning mt-3";

            updateMessage.textContent =
                "Tracking number is required before shipping.";

            updateMessage.classList.remove("d-none");

            trackingNumber.focus();

            return;
        }

        const payload = {

            status: newStatus,

            tracking_number: trackingNumber.value.trim(),

            shipping_provider: shippingProvider.value.trim(),

            cash_received: cashReceived
        };

        isUpdatingFulfillment = true;

        updateButton.disabled = true;

        updateButton.innerHTML = `
            <span class="spinner-border spinner-border-sm me-2"></span>
            Updating...
        `;

        updateMessage.className = "alert d-none mt-3";

        try {

            const response = await CraftoraAuth.apiFetch(
                `${API_URL}${encodeURIComponent(currentFulfillmentId)}/`,
                {
                    method: "PATCH",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify(payload)
                }
            );

            const data = await response.json();

            if (!response.ok) {

                let errorMessage =
                    data.detail ||
                    data.non_field_errors?.join(" ") ||
                    "Unable to update fulfillment.";

                if (typeof data === "object" && !data.detail) {

                    const fieldErrors = Object.entries(data)
                        .map(([field, messages]) => {

                            const message = Array.isArray(messages)
                                ? messages.join(" ")
                                : String(messages);

                            return `${field}: ${message}`;

                        });

                    if (fieldErrors.length) {
                        errorMessage = fieldErrors.join(" | ");
                    }
                }

                throw new Error(errorMessage);
            }

            currentPaymentStatus = normalizePaymentStatus(
                data.payment_status || currentPaymentStatus
            );

            currentPaymentMethod = normalizePaymentMethod(
                data.payment_method || currentPaymentMethod
            );

            updateMessage.className =
                "alert alert-success mt-3";

            updateMessage.textContent =
                "Fulfillment updated successfully!";

            updateMessage.classList.remove("d-none");

            // Reload seller orders.
            await loadOrders();

            // Refresh modal information.
            modalCurrentStatus.textContent =
                `${formatStatus(data.status)} | ${currentPaymentMethod} | Payment: ${currentPaymentStatus}`;

            trackingNumber.value =
                data.tracking_number || "";

            shippingProvider.value =
                data.shipping_provider || "";

            setStatusOptions(
                data.status,
                currentPaymentStatus,
                currentPaymentMethod
            );

            // Keep success message visible.
            updateMessage.className =
                "alert alert-success mt-3";

            updateMessage.textContent =
                "Fulfillment updated successfully!";

            updateMessage.classList.remove("d-none");

        } catch (error) {

            console.error("Fulfillment update error:", error);

            updateMessage.className =
                "alert alert-danger mt-3";

            updateMessage.textContent =
                error.message ||
                "Something went wrong.";

            updateMessage.classList.remove("d-none");

        } finally {

            isUpdatingFulfillment = false;

            updateButton.disabled =
                fulfillmentStatus.disabled;

            updateButton.innerHTML = `
                <i class="bi bi-check-circle me-2"></i>
                Update Fulfillment
            `;
        }
    });

    // =========================================
    // SEARCH AND FILTER EVENTS
    // =========================================

    searchInput.addEventListener("input", applyFilters);

    statusFilter.addEventListener("change", applyFilters);

    // =========================================
    // REFRESH BUTTON
    // =========================================

    document.getElementById("refreshOrders")
        .addEventListener("click", () => {
            loadOrders();
            refreshOpenModal();
        });

    // =========================================
    // AUTOMATIC PAYMENT STATUS REFRESH
    // =========================================

    // Fetch latest backend order/payment status every 15 seconds.
    // Razorpay PAID status will automatically unlock Delivered.
    const autoRefreshTimer = window.setInterval(() => {

        if (document.hidden) return;

        loadOrders({ silent: true });

        refreshOpenModal();

    }, AUTO_REFRESH_INTERVAL);

    // Stop polling when the page is being unloaded.
    window.addEventListener("beforeunload", () => {
        window.clearInterval(autoRefreshTimer);
    });

    // =========================================
    // INITIALIZE
    // =========================================

    loadOrders();

});
