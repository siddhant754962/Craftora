
document.addEventListener("DOMContentLoaded", () => {

    // ==================================
    // ELEMENTS
    // ==================================

    const loading = document.getElementById("analyticsLoading");
    const errorBox = document.getElementById("analyticsError");
    const content = document.getElementById("analyticsContent");

    // ==================================
    // HELPERS
    // ==================================

    function formatNumber(value) {
        return Number(value || 0).toLocaleString("en-IN");
    }

    function formatCurrency(value) {
        return Number(value || 0).toLocaleString("en-IN", {
            style: "currency",
            currency: "INR",
            maximumFractionDigits: 2
        });
    }

    function setText(id, value) {
        const element = document.getElementById(id);

        if (element) {
            element.textContent = value;
        }
    }

    function setProgress(barId, percentage) {
        const bar = document.getElementById(barId);

        if (bar) {
            bar.style.width = `${Math.min(100, Math.max(0, percentage))}%`;
        }
    }

    function showError(message) {

        loading.classList.add("d-none");
        content.classList.add("d-none");
        errorBox.classList.remove("d-none");

        errorBox.innerHTML = `
            <i class="bi bi-exclamation-circle fs-2"></i>
            <h5 class="mt-3">Unable to load analytics</h5>
            <p>${message}</p>
            <button class="btn btn-outline-secondary mt-2"
                    onclick="window.location.reload()">
                Try Again
            </button>
        `;
    }

    // ==================================
    // LOAD SELLER ANALYTICS
    // ==================================

    async function loadAnalytics() {

        if (!window.CraftoraAuth ||
            !CraftoraAuth.isLoggedIn()) {

            window.location.href = "/accounts/login-page/";
            return;
        }

        try {

            const response = await CraftoraAuth.apiFetch(
                "/sellers/analytics-api/"
            );

            if (response.status === 401) {
                CraftoraAuth.clearTokens();
                window.location.href = "/accounts/login-page/";
                return;
            }

            if (!response.ok) {

                let message = "Something went wrong.";

                try {
                    const data = await response.json();
                    message = data.detail || message;
                } catch (error) {}

                throw new Error(message);
            }

            const data = await response.json();

            // ==================================
            // SHOP STATUS
            // ==================================

            const statusElement =
                document.getElementById("analyticsStatus");

            if (statusElement) {

                statusElement.textContent =
                    data.status || "UNKNOWN";

                if (data.status === "APPROVED") {
                    statusElement.style.background = "#e5f3e9";
                    statusElement.style.color = "#277444";
                } else {
                    statusElement.style.background = "#fff0d9";
                    statusElement.style.color = "#a56b20";
                }
            }

            // ==================================
            // SUMMARY CARDS
            // ==================================

            const totalProducts =
                Number(data.total_products || 0);

            const publishedProducts =
                Number(data.published_products || 0);

            const draftProducts =
                Number(data.draft_products || 0);

            const featuredProducts =
                Number(data.featured_products || 0);

            setText("totalProducts", formatNumber(totalProducts));

            setText(
                "publishedProducts",
                formatNumber(publishedProducts)
            );

            setText(
                "draftProducts",
                formatNumber(draftProducts)
            );

            setText(
                "featuredProducts",
                formatNumber(featuredProducts)
            );
            const outOfStockProducts =
    Number(data.out_of_stock_products || 0);

setText(
    "outOfStockProducts",
    formatNumber(outOfStockProducts)
);







// ==================================
// SALES ANALYTICS
// ==================================

const totalOrders = Number(data.total_orders || 0);

const totalRevenue = Number(data.total_revenue || 0);

const pendingOrders = Number(data.pending_orders || 0);

const completedOrders = Number(data.completed_orders || 0);

setText(
    "totalOrders",
    formatNumber(totalOrders)
);

setText(
    "totalRevenue",
    formatCurrency(totalRevenue)
);

setText(
    "pendingOrders",
    formatNumber(pendingOrders)
);

setText(
    "completedOrders",
    formatNumber(completedOrders)
);


            // ==================================
            // INVENTORY DETAILS
            // ==================================

            setText(
                "inventoryValue",
                formatCurrency(data.inventory_value)
            );

            setText(
                "averageProductPrice",
                formatCurrency(data.average_product_price)
            );

            setText(
                "totalStockUnits",
                formatNumber(data.total_stock_units)
            );

            // ==================================
            // PROGRESS BARS
            // ==================================

            const publishedPercentage =
                totalProducts > 0
                    ? (publishedProducts / totalProducts) * 100
                    : 0;

            const draftPercentage =
                totalProducts > 0
                    ? (draftProducts / totalProducts) * 100
                    : 0;

            const featuredPercentage =
                totalProducts > 0
                    ? (featuredProducts / totalProducts) * 100
                    : 0;

            setText(
                "publishedPercentage",
                `${publishedPercentage.toFixed(1)}%`
            );

            setText(
                "draftPercentage",
                `${draftPercentage.toFixed(1)}%`
            );

            setText(
                "featuredPercentage",
                `${featuredPercentage.toFixed(1)}%`
            );

            setProgress("publishedBar", publishedPercentage);
            setProgress("draftBar", draftPercentage);
            setProgress("featuredBar", featuredPercentage);

            // ==================================
            // SHOW DASHBOARD
            // ==================================

            loading.classList.add("d-none");
            errorBox.classList.add("d-none");
            content.classList.remove("d-none");

            console.log("Seller Analytics Loaded:", data);

        } catch (error) {

            console.error("Seller Analytics Error:", error);

            showError(
                error.message || "Unable to load seller analytics."
            );
        }
    }

    // ==================================
    // INITIALIZE
    // ==================================

    loadAnalytics();

});
