
document.addEventListener("DOMContentLoaded", async function () {

    // ==========================================
    // ELEMENTS & HELPERS
    // ==========================================

    const messageBox = document.getElementById(
        "sellerDashboardMessage"
    );

    function showMessage(message, type = "warning") {

        if (!messageBox) return;

        messageBox.textContent = message;
        messageBox.style.display = "block";

        if (type === "error") {
            messageBox.style.background = "#f8d7da";
            messageBox.style.color = "#842029";
        } else {
            messageBox.style.background = "#fff3cd";
            messageBox.style.color = "#856404";
        }
    }

    function setText(id, value) {

        const element = document.getElementById(id);

        if (element) {
            element.textContent = value;
        }
    }

    function redirect(url) {
        window.location.replace(url);
    }


    // ==========================================
    // STEP 1: AUTHENTICATION CHECK
    // ==========================================

    if (!window.CraftoraAuth) {

        console.error("CraftoraAuth is not loaded.");

        showMessage(
            "Authentication system could not be loaded. Please refresh the page.",
            "error"
        );

        return;
    }

    if (!CraftoraAuth.isLoggedIn()) {

        console.warn("No login token found.");

        redirect("/accounts/login-page/");
        return;
    }


    try {

        // ==========================================
        // STEP 2: VERIFY USER PROFILE
        // ==========================================

        const profileResponse = await CraftoraAuth.apiFetch(
            "/accounts/profile/"
        );

        console.log(
            "PROFILE API STATUS:",
            profileResponse.status
        );

        if (profileResponse.status === 401) {

            CraftoraAuth.clearTokens();
            redirect("/accounts/login-page/");
            return;
        }

        if (!profileResponse.ok) {

            throw new Error(
                "Unable to verify your account. Please try again."
            );
        }

        const profile = await profileResponse.json();

        console.log("SELLER DEBUG PROFILE:", profile);
        console.log("SELLER DEBUG ROLE:", profile.role);


        // ==========================================
        // STEP 3: ROLE VALIDATION
        // ==========================================

        const userRole = String(
            profile.role || ""
        ).trim().toUpperCase();

        if (userRole !== "ARTIST") {

            console.warn(
                "Access denied. User role:",
                userRole
            );

            redirect("/");
            return;
        }


        // ==========================================
        // STEP 4: FETCH SELLER DASHBOARD API
        // ==========================================

        const response = await CraftoraAuth.apiFetch(
            "/sellers/dashboard-data/"
        );

        console.log(
            "DASHBOARD API STATUS:",
            response.status
        );


        // Seller profile does not exist
        if (response.status === 404) {

            console.warn(
                "Seller profile not found. Redirecting to registration."
            );

            redirect("/sellers/register-page/");
            return;
        }

        if (response.status === 401) {

            CraftoraAuth.clearTokens();
            redirect("/accounts/login-page/");
            return;
        }

        const data = await response.json();

        console.log(
            "SELLER DASHBOARD DATA:",
            data
        );

        if (!response.ok) {

            throw new Error(
                data.detail ||
                "Unable to load seller dashboard."
            );
        }


        // ==========================================
        // STEP 5: RENDER SHOP INFORMATION
        // ==========================================

        setText(
            "sellerShopName",
            data.shop_name || "Artist"
        );

        setText(
            "overviewShopName",
            data.shop_name || "-"
        );

        setText(
            "sellerStatus",
            data.status || "UNKNOWN"
        );

        setText(
            "overviewStatus",
            data.status || "-"
        );

        setText(
            "commissionRate",
            `${data.commission_rate ?? 0}%`
        );
        







        // ==========================================
// VIEW MY PUBLIC SHOP
// ==========================================

const viewMyShopButton = document.getElementById(
    "viewMyShopButton"
);

if (viewMyShopButton) {

    viewMyShopButton.style.display = "none";

    if (String(data.status || "").toUpperCase() === "APPROVED") {

        const profileResponse = await CraftoraAuth.apiFetch(
            "/sellers/profile-data/"
        );

        if (profileResponse.ok) {

            const shopProfile = await profileResponse.json();

            if (shopProfile.slug && shopProfile.is_active) {

                viewMyShopButton.href =
                    `/sellers/shop/${encodeURIComponent(shopProfile.slug)}/`;

                viewMyShopButton.style.display = "flex";
            }
        }
    }
}

        // ==========================================
        // STEP 6: PRODUCT STATISTICS
        // ==========================================

        setText(
            "totalProducts",
            data.total_products ?? 0
        );

        setText(
            "publishedProducts",
            data.published_products ?? 0
        );

        setText(
            "draftProducts",
            data.draft_products ?? 0
        );

        setText(
            "totalStock",
            data.total_stock ?? 0
        );

        setText(
            "featuredProducts",
            data.featured_products ?? 0
        );


        // ==========================================
        // STEP 7: SELLER STATUS STYLING
        // ==========================================

        const status = String(
            data.status || ""
        ).trim().toUpperCase();

        const statusElement = document.getElementById(
            "sellerStatus"
        );

        if (statusElement) {

            if (status === "APPROVED") {

                statusElement.style.background = "#d1e7dd";
                statusElement.style.color = "#0f5132";

            } else if (
                status === "REJECTED" ||
                status === "SUSPENDED"
            ) {

                statusElement.style.background = "#f8d7da";
                statusElement.style.color = "#842029";

            } else if (status === "PENDING") {

                statusElement.style.background = "#fff3cd";
                statusElement.style.color = "#856404";

            }
        }


        // ==========================================
        // STEP 8: APPLICATION STATUS MESSAGE
        // ==========================================

        if (status === "PENDING") {

            showMessage(
                "Your seller application is pending admin approval. You can manage your shop after approval."
            );

        } else if (status === "REJECTED") {

            showMessage(
                "Your seller application has been rejected. Please contact Craftora support for assistance.",
                "error"
            );

        } else if (status === "SUSPENDED") {

            showMessage(
                "Your seller account is currently suspended. Please contact Craftora support.",
                "error"
            );

        } else if (status === "APPROVED") {

            if (messageBox) {
                messageBox.style.display = "none";
            }

        } else {

            showMessage(
                "Your seller account status could not be identified. Please contact support.",
                "error"
            );
        }


        // ==========================================
        // STEP 9: SUCCESS
        // ==========================================

        console.log(
            "Craftora Seller Dashboard loaded successfully!"
        );

    } catch (error) {

        console.error(
            "Seller Dashboard Error:",
            error
        );

        showMessage(
            error.message ||
            "Unable to load dashboard information.",
            "error"
        );
    }

});
