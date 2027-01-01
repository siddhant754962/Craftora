
document.addEventListener("DOMContentLoaded", () => {

    // ==========================================
    // ELEMENTS
    // ==========================================

    const loading = document.getElementById("profileLoading");
    const content = document.getElementById("profileContent");
    const form = document.getElementById("sellerProfileForm");
    const messageBox = document.getElementById("profileMessage");
    const saveButton = document.getElementById("saveSellerProfile");

    const API_URL = "/sellers/profile-data/";

    // ==========================================
    // AUTH CHECK
    // ==========================================

    if (!window.CraftoraAuth || !CraftoraAuth.isLoggedIn()) {
        window.location.href = "/accounts/login-page/";
        return;
    }

    // ==========================================
    // MESSAGE
    // ==========================================

    function showMessage(message, type = "success") {

        messageBox.textContent = message;
        messageBox.className = `profile-message show ${type}`;

        window.scrollTo({
            top: 0,
            behavior: "smooth"
        });

    }

    // ==========================================
    // IMAGE PREVIEW
    // ==========================================

    function setImagePreview(elementId, imageURL) {

        const image = document.getElementById(elementId);

        if (!image) return;

        if (imageURL) {
            image.src = imageURL;
            image.style.display = "inline-block";
        } else {
            image.removeAttribute("src");
            image.style.display = "none";
        }

    }

    function previewSelectedImage(inputId, previewId) {

        const input = document.getElementById(inputId);

        input.addEventListener("change", () => {

            const file = input.files[0];

            if (!file) return;

            if (!file.type.startsWith("image/")) {
                showMessage("Please select a valid image file.", "error");
                input.value = "";
                return;
            }

            const previewURL = URL.createObjectURL(file);

            setImagePreview(previewId, previewURL);

        });

    }

    previewSelectedImage("shopLogo", "shopLogoPreview");
    previewSelectedImage("shopBanner", "shopBannerPreview");

    // ==========================================
    // LOAD PROFILE DATA
    // ==========================================

    async function loadSellerProfile() {

        try {

            const response = await CraftoraAuth.apiFetch(API_URL);

            if (response.status === 401) {

                CraftoraAuth.clearTokens();

                window.location.href = "/accounts/login-page/";

                return;
            }

            if (!response.ok) {

                const errorData = await response.json().catch(() => ({}));

                throw new Error(
                    errorData.detail || "Unable to load seller profile."
                );

            }

            const data = await response.json();

            // ==================================
            // FORM FIELDS
            // ==================================

            document.getElementById("shopName").value =
                data.shop_name || "";

            document.getElementById("shopDescription").value =
                data.description || "";

            document.getElementById("shopPhone").value =
                data.phone || "";

            document.getElementById("shopLocation").value =
                data.location || "";

            document.getElementById("shopWebsite").value =
                data.website || "";

            document.getElementById("shopInstagram").value =
                data.instagram || "";

            // ==================================
            // IMAGE FIELDS
            // ==================================

            setImagePreview(
                "shopLogoPreview",
                data.logo
            );

            setImagePreview(
                "shopBannerPreview",
                data.banner
            );

            // ==================================
            // SELLER INFORMATION
            // ==================================

            const status = data.status || "UNKNOWN";

            document.getElementById("sellerProfileStatus").textContent =
                status;

            document.getElementById("profileShopName").textContent =
                data.shop_name || "-";

            document.getElementById("profileSellerStatus").textContent =
                status;

            document.getElementById("profileCommissionRate").textContent =
                `${data.commission_rate || 0}%`;

            document.getElementById("profileShopSlug").textContent =
                data.slug || "-";

            document.getElementById("profileVerificationNote").textContent =
                data.verification_note || "No verification note";

            loading.classList.add("d-none");
            content.classList.remove("d-none");

            console.log("Seller Profile Loaded:", data);

        } catch (error) {

            console.error("Seller Profile Error:", error);

            loading.innerHTML = `
                <div class="text-danger">
                    <i class="bi bi-exclamation-circle fs-2"></i>
                    <p class="mt-3">${error.message}</p>
                    <button class="btn btn-outline-secondary"
                            onclick="window.location.reload()">
                        Try Again
                    </button>
                </div>
            `;

        }

    }

    // ==========================================
    // SAVE PROFILE
    // ==========================================

    form.addEventListener("submit", async (event) => {

        event.preventDefault();

        const shopName =
            document.getElementById("shopName").value.trim();

        if (!shopName) {
            showMessage("Shop name is required.", "error");
            return;
        }

        const formData = new FormData();

        formData.append(
            "shop_name",
            shopName
        );

        formData.append(
            "description",
            document.getElementById("shopDescription").value
        );

        formData.append(
            "phone",
            document.getElementById("shopPhone").value.trim()
        );

        formData.append(
            "location",
            document.getElementById("shopLocation").value.trim()
        );

        formData.append(
            "website",
            document.getElementById("shopWebsite").value.trim()
        );

        formData.append(
            "instagram",
            document.getElementById("shopInstagram").value.trim()
        );

        // Append images only when a new file is selected.
        const logoFile =
            document.getElementById("shopLogo").files[0];

        const bannerFile =
            document.getElementById("shopBanner").files[0];

        if (logoFile) {
            formData.append("logo", logoFile);
        }

        if (bannerFile) {
            formData.append("banner", bannerFile);
        }

        const originalButtonHTML = saveButton.innerHTML;

        saveButton.disabled = true;

        saveButton.innerHTML = `
            <span class="spinner-border spinner-border-sm me-2"></span>
            Saving...
        `;

        try {

            const response = await CraftoraAuth.apiFetch(
                API_URL,
                {
                    method: "PATCH",
                    body: formData
                }
            );

            if (response.status === 401) {

                CraftoraAuth.clearTokens();

                window.location.href = "/accounts/login-page/";

                return;
            }

            const data = await response.json().catch(() => ({}));

            if (!response.ok) {

                let errorMessage =
                    data.detail || "Unable to update seller profile.";

                if (typeof data === "object" && !data.detail) {

                    errorMessage = Object.entries(data)
                        .map(([field, errors]) => {
                            return `${field}: ${
                                Array.isArray(errors)
                                    ? errors.join(", ")
                                    : errors
                            }`;
                        })
                        .join("\n");
                }

                throw new Error(errorMessage);
            }

            // ==================================
            // UPDATE PROFILE INFORMATION
            // ==================================

            document.getElementById("profileShopName").textContent =
                data.shop_name || "-";

            document.getElementById("profileShopSlug").textContent =
                data.slug || "-";

            document.getElementById("profileSellerStatus").textContent =
                data.status || "-";

            document.getElementById("sellerProfileStatus").textContent =
                data.status || "-";

            document.getElementById("profileCommissionRate").textContent =
                `${data.commission_rate || 0}%`;

            document.getElementById("profileVerificationNote").textContent =
                data.verification_note || "No verification note";

            // Update image previews
            setImagePreview("shopLogoPreview", data.logo);
            setImagePreview("shopBannerPreview", data.banner);

            // Reset file inputs
            document.getElementById("shopLogo").value = "";
            document.getElementById("shopBanner").value = "";

            showMessage(
                "Seller profile updated successfully!",
                "success"
            );

            console.log("Seller Profile Updated:", data);

        } catch (error) {

            console.error("Seller Profile Update Error:", error);

            showMessage(
                error.message || "Something went wrong.",
                "error"
            );

        } finally {

            saveButton.disabled = false;
            saveButton.innerHTML = originalButtonHTML;

        }

    });

    // ==========================================
    // INITIALIZE
    // ==========================================

    loadSellerProfile();

});
