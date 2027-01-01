
document.addEventListener("DOMContentLoaded", function () {

    const container = document.getElementById("productDetailContainer");

    if (!container) return;

    const productId = container.dataset.productId;

    const API_URL = `/api/products/${productId}/`;
    const REVIEW_API_URL = `/reviews/?product=${productId}`;

    let currentProduct = null;
    let currentReviews = [];

    // ==========================================
    // HELPER FUNCTIONS
    // ==========================================

    function escapeHTML(value) {

        return String(value ?? "").replace(/[&<>"']/g, char => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        })[char]);

    }

    function formatPrice(price) {

        return Number(price || 0).toLocaleString("en-IN", {
            maximumFractionDigits: 2
        });

    }

    function formatDate(date) {

        if (!date) return "Recently";

        const parsedDate = new Date(date);

        if (Number.isNaN(parsedDate.getTime())) {
            return "Recently";
        }

        return parsedDate.toLocaleDateString("en-IN", {
            day: "numeric",
            month: "short",
            year: "numeric"
        });

    }

    async function getResponseData(response) {

        try {
            return await response.json();
        } catch {
            return {};
        }

    }

    function showLoginRedirect() {

        window.location.href =
            "/accounts/login-page/?next=" +
            encodeURIComponent(
                window.location.pathname + window.location.search
            );

    }

    function isLoggedIn() {

        return window.CraftoraAuth &&
            CraftoraAuth.isLoggedIn();

    }

    // ==========================================
    // LOAD PRODUCT
    // ==========================================

    async function loadProduct() {

        try {

            const response = await fetch(API_URL);

            if (!response.ok) {
                throw new Error("Product not found.");
            }

            currentProduct = await response.json();

            renderProduct();

            loadReviews();

        } catch (error) {

            console.error("Product loading error:", error);

            container.innerHTML = `
                <div class="text-center py-5">

                    <i class="bi bi-exclamation-circle fs-1 text-danger"></i>

                    <h4 class="mt-3">Product not found</h4>

                    <a href="/products/" class="btn btn-dark mt-3">
                        Back to Shop
                    </a>

                </div>
            `;

        }

    }

    // ==========================================
    // RENDER PRODUCT
    // ==========================================

    function renderProduct() {

        const product = currentProduct;

        const image = product.main_image
            ? `
                <img
                    src="${escapeHTML(product.main_image)}"
                    alt="${escapeHTML(product.name)}"
                    class="img-fluid rounded-4 w-100"
                    style="max-height:520px; object-fit:cover;"
                >
            `
            : `
                <div class="bg-light rounded-4 d-flex justify-content-center align-items-center"
                     style="height:400px;">

                    <i class="bi bi-image fs-1 text-muted"></i>

                </div>
            `;

        const inStock = Number(product.stock) > 0;

        container.innerHTML = `

            <div class="row g-5 align-items-start">

                <div class="col-lg-6">
                    ${image}
                </div>

                <div class="col-lg-6">

                    <span class="badge bg-light text-dark mb-3">

                        ${escapeHTML(product.category_name || "Handmade")}

                    </span>

                    <h1 class="fw-bold mb-3">

                        ${escapeHTML(product.name)}

                    </h1>

                    

                <div class="d-flex align-items-center gap-3 mb-4">

    ${
        product.shop_slug
        ? `
            <a
                href="/sellers/shop/${encodeURIComponent(product.shop_slug)}/"
                class="text-decoration-none flex-shrink-0"
                title="Visit ${escapeHTML(product.shop_name || "Artist Shop")}"
            >
                ${
                    product.shop_logo
                    ? `
                        <img
                            src="${escapeHTML(product.shop_logo)}"
                            alt="${escapeHTML(product.shop_name || "Shop Logo")}"
                            class="rounded-circle border"
                            style="
                                width:52px;
                                height:52px;
                                object-fit:cover;
                            "
                        >
                    `
                    : `
                        <div
                            class="rounded-circle border bg-light d-flex align-items-center justify-content-center"
                            style="width:52px;height:52px;"
                        >
                            <i class="bi bi-shop fs-4 text-muted"></i>
                        </div>
                    `
                }
            </a>
        `
        : `
            <div
                class="rounded-circle border bg-light d-flex align-items-center justify-content-center"
                style="width:52px;height:52px;"
            >
                <i class="bi bi-shop fs-4 text-muted"></i>
            </div>
        `
    }

    <div>

        <small class="text-muted d-block">
            Created by
        </small>

        <strong class="text-dark">
            ${escapeHTML(product.artist_name || "Craftora Artist")}
        </strong>

        ${
            product.shop_slug
            ? `
                <a
                    href="/sellers/shop/${encodeURIComponent(product.shop_slug)}/"
                    class="d-block small text-decoration-none"
                    style="color:#B77945;"
                >
                    Visit Shop <i class="bi bi-arrow-up-right"></i>
                </a>
            `
            : ""
        }

    </div>

</div>








                    <h2 class="fw-bold mb-3">

                        ₹${formatPrice(product.price)}

                    </h2>

                    <span class="badge ${inStock ? "bg-success" : "bg-danger"} mb-4">

                        ${inStock ? `${product.stock} Available` : "Out of Stock"}

                    </span>

                    <hr>

                    <h5 class="fw-bold">
                        Product Description
                    </h5>

                    <p class="text-muted" style="white-space:pre-line;">

                        ${escapeHTML(product.description || "No description available.")}

                    </p>

                    <hr>

                    <!-- Quantity -->
                    <div class="mb-4">

                        <label class="form-label fw-semibold">
                            Select Quantity
                        </label>

                        <div class="d-flex align-items-center gap-3">

                            <button
                                type="button"
                                class="btn btn-outline-dark"
                                id="decreaseQuantity">

                                <i class="bi bi-dash"></i>

                            </button>

                            <span id="quantityValue" class="fw-bold fs-5">
                                1
                            </span>

                            <button
                                type="button"
                                class="btn btn-outline-dark"
                                id="increaseQuantity">

                                <i class="bi bi-plus"></i>

                            </button>

                        </div>

                    </div>

                    <!-- Add to Cart -->
                    <button
                        type="button"
                        class="btn btn-dark btn-lg w-100 mb-2"
                        id="addToCartButton"
                        ${inStock ? "" : "disabled"}>

                        <i class="bi bi-bag-plus"></i>
                        Add to Cart

                    </button>

                    <!-- Add to Wishlist -->
                    <button
                        type="button"
                        class="btn btn-outline-danger btn-lg w-100"
                        id="addToWishlistButton">

                        <i class="bi bi-heart"></i>
                        Add to Wishlist

                    </button>

                    <div id="cartMessage" class="mt-3"></div>

                    <div id="wishlistMessage" class="mt-2"></div>

                </div>

            </div>

        `;

        initializeQuantity();

        initializeAddToCart();

        initializeAddToWishlist();

    }

    // ==========================================
    // QUANTITY
    // ==========================================

    function initializeQuantity() {

        let quantity = 1;

        const quantityValue =
            document.getElementById("quantityValue");

        document.getElementById("decreaseQuantity")
            .addEventListener("click", function () {

                if (quantity > 1) {

                    quantity--;

                    quantityValue.textContent = quantity;

                }

            });

        document.getElementById("increaseQuantity")
            .addEventListener("click", function () {

                if (quantity < Number(currentProduct.stock)) {

                    quantity++;

                    quantityValue.textContent = quantity;

                }

            });

    }

    // ==========================================
    // ADD TO CART
    // ==========================================

    function initializeAddToCart() {

        const button =
            document.getElementById("addToCartButton");

        const message =
            document.getElementById("cartMessage");

        button.addEventListener("click", async function () {

            if (!isLoggedIn()) {

                showLoginRedirect();

                return;

            }

            const quantity = Number(
                document.getElementById("quantityValue").textContent
            );

            button.disabled = true;

            button.innerHTML = `
                <span class="spinner-border spinner-border-sm"></span>
                Adding...
            `;

            message.innerHTML = "";

            try {

                const response = await CraftoraAuth.apiFetch(
                    "/cart/add/",
                    {
                        method: "POST",

                        headers: {
                            "Content-Type": "application/json"
                        },

                        body: JSON.stringify({
                            product_id: currentProduct.id,
                            quantity: quantity
                        })
                    }
                );

                const data = await getResponseData(response);

                if (!response.ok) {

                    throw new Error(
                        data.detail ||
                        data.message ||
                        JSON.stringify(data)
                    );

                }

                message.innerHTML = `
                    <div class="alert alert-success">

                        <i class="bi bi-check-circle-fill"></i>

                        Product added to your cart successfully!

                        <a href="/cart/page/" class="alert-link">
                            View Cart
                        </a>

                    </div>
                `;

            } catch (error) {

                console.error("Add to cart error:", error);

                message.innerHTML = `
                    <div class="alert alert-danger">

                        ${escapeHTML(error.message || "Unable to add product to cart.")}

                    </div>
                `;

            } finally {

                button.disabled = Number(currentProduct.stock) <= 0;

                button.innerHTML = `
                    <i class="bi bi-bag-plus"></i>
                    Add to Cart
                `;

            }

        });

    }

    // ==========================================
    // ADD TO WISHLIST
    // ==========================================

    function initializeAddToWishlist() {

        const button =
            document.getElementById("addToWishlistButton");

        const message =
            document.getElementById("wishlistMessage");

        button.addEventListener("click", async function () {

            if (!isLoggedIn()) {

                showLoginRedirect();

                return;

            }

            button.disabled = true;

            button.innerHTML = `
                <span class="spinner-border spinner-border-sm"></span>
                Adding to Wishlist...
            `;

            message.innerHTML = "";

            try {

                const response = await CraftoraAuth.apiFetch(
                    "/cart/wishlist/add/",
                    {
                        method: "POST",

                        headers: {
                            "Content-Type": "application/json"
                        },

                        body: JSON.stringify({
                            product_id: currentProduct.id
                        })
                    }
                );

                const data = await getResponseData(response);

                if (!response.ok) {

                    throw new Error(
                        data.detail ||
                        data.message ||
                        JSON.stringify(data)
                    );

                }

                message.innerHTML = `
                    <div class="alert alert-success">

                        <i class="bi bi-heart-fill"></i>

                        Product added to your wishlist!

                        <a href="/cart/wishlist/page/" class="alert-link">
                            View Wishlist
                        </a>

                    </div>
                `;

                button.innerHTML = `
                    <i class="bi bi-heart-fill"></i>
                    Added to Wishlist
                `;

            } catch (error) {

                console.error("Wishlist error:", error);

                message.innerHTML = `
                    <div class="alert alert-danger">

                        ${escapeHTML(error.message || "Unable to add product to wishlist.")}

                    </div>
                `;

                button.innerHTML = `
                    <i class="bi bi-heart"></i>
                    Add to Wishlist
                `;

            } finally {

                button.disabled = false;

            }

        });

    }

    // ==========================================
    // LOAD PRODUCT REVIEWS
    // ==========================================

    async function loadReviews() {

        const reviewsContainer =
            document.getElementById("reviewsContainer");

        if (!reviewsContainer) return;

        try {

            const response = await fetch(REVIEW_API_URL);

            if (!response.ok) {

                throw new Error("Unable to load reviews.");

            }

            const data = await response.json();

            currentReviews = Array.isArray(data)
                ? data
                : (data.results || []);

            renderReviewSummary();

            renderReviews();

        } catch (error) {

            console.error("Review loading error:", error);

            reviewsContainer.innerHTML = `
                <div class="alert alert-warning">

                    Unable to load customer reviews.

                    Please try again later.

                </div>
            `;

        }

    }

    // ==========================================
    // RENDER STAR RATING
    // ==========================================

    function renderStars(rating) {

        const roundedRating = Math.round(Number(rating) || 0);

        let stars = "";

        for (let i = 1; i <= 5; i++) {

            stars += i <= roundedRating
                ? '<i class="bi bi-star-fill text-warning"></i>'
                : '<i class="bi bi-star text-warning"></i>';

        }

        return stars;

    }

    // ==========================================
    // REVIEW SUMMARY
    // ==========================================

    function renderReviewSummary() {

        const averageElement =
            document.getElementById("averageRating");

        const starsElement =
            document.getElementById("averageRatingStars");

        const totalElement =
            document.getElementById("totalReviews");

        if (!averageElement || !starsElement || !totalElement) {
            return;
        }

        const total = currentReviews.length;

        const average = total > 0
            ? currentReviews.reduce(
                (sum, review) => sum + Number(review.rating),
                0
            ) / total
            : 0;

        averageElement.textContent = average.toFixed(1);

        starsElement.innerHTML = renderStars(average);

        totalElement.textContent =
            `${total} ${total === 1 ? "Review" : "Reviews"}`;

    }

    // ==========================================
    // RENDER REVIEW LIST
    // ==========================================

    function renderReviews() {

        const reviewsContainer =
            document.getElementById("reviewsContainer");

        if (!reviewsContainer) return;

        if (currentReviews.length === 0) {

            reviewsContainer.innerHTML = `
                <div class="text-center py-5">

                    <i class="bi bi-chat-square-heart fs-1 text-muted"></i>

                    <h5 class="fw-bold mt-3">
                        No Reviews Yet
                    </h5>

                    <p class="text-muted mb-0">
                        Be the first customer to review this product!
                    </p>

                </div>
            `;

            return;

        }

        reviewsContainer.innerHTML = currentReviews.map(review => {

            const customerName =
                review.customer_name || "Craftora Customer";

            return `

                <div class="card border-0 shadow-sm rounded-4 mb-3">

                    <div class="card-body p-4">

                        <div class="d-flex justify-content-between align-items-start flex-wrap gap-2">

                            <div>

                                <h6 class="fw-bold mb-1">

                                    ${escapeHTML(customerName)}

                                </h6>

                                <div class="text-warning mb-2">

                                    ${renderStars(review.rating)}

                                </div>

                            </div>

                            <small class="text-muted">

                                ${formatDate(review.created_at)}

                            </small>

                        </div>

                        <h6 class="fw-bold mt-2">

                            ${escapeHTML(review.title)}

                        </h6>

                        <p class="text-muted mb-0"
                           style="white-space:pre-line;">

                            ${escapeHTML(review.comment)}

                        </p>

                    </div>

                </div>

            `;

        }).join("");

    }

    // ==========================================
    // WRITE REVIEW BUTTON
    // ==========================================

    function initializeWriteReviewButton() {

        const button =
            document.getElementById("writeReviewButton");

        const reviewsContainer =
            document.getElementById("reviewsContainer");

        if (!button || !reviewsContainer) return;

        button.addEventListener("click", function () {

            if (!isLoggedIn()) {

                showLoginRedirect();

                return;

            }

            showReviewForm();

        });

    }

    // ==========================================
    // SHOW REVIEW FORM
    // ==========================================

    function showReviewForm() {

        let formContainer =
            document.getElementById("reviewFormContainer");

        if (!formContainer) {

            formContainer = document.createElement("div");

            formContainer.id = "reviewFormContainer";

            document.getElementById("reviewsContainer")
                .before(formContainer);

        }

        formContainer.innerHTML = `

            <div class="card border-0 shadow-sm rounded-4 mb-4">

                <div class="card-body p-4">

                    <h5 class="fw-bold mb-3">

                        <i class="bi bi-pencil-square me-2"></i>

                        Write Your Review

                    </h5>

                    <div id="reviewFormMessage"></div>

                    <form id="customerReviewForm">

                        <!-- Rating -->

                        <div class="mb-3">

                            <label class="form-label fw-semibold">

                                Your Rating

                            </label>

                            <select
                                class="form-select"
                                id="reviewRating"
                                required>

                                <option value="">Select Rating</option>

                                <option value="5">★★★★★ - Excellent</option>

                                <option value="4">★★★★ - Very Good</option>

                                <option value="3">★★★ - Good</option>

                                <option value="2">★★ - Fair</option>

                                <option value="1">★ - Poor</option>

                            </select>

                        </div>

                        <!-- Review Title -->

                        <div class="mb-3">

                            <label class="form-label fw-semibold">

                                Review Title

                            </label>

                            <input
                                type="text"
                                class="form-control"
                                id="reviewTitle"
                                maxlength="150"
                                placeholder="Give your review a title"
                                required>

                        </div>

                        <!-- Review Comment -->

                        <div class="mb-3">

                            <label class="form-label fw-semibold">

                                Your Experience

                            </label>

                            <textarea
                                class="form-control"
                                id="reviewComment"
                                rows="4"
                                placeholder="Share your experience with this product..."
                                required></textarea>

                        </div>

                        <div class="d-flex gap-2 flex-wrap">

                            <button
                                type="submit"
                                class="btn btn-dark"
                                id="submitReviewButton">

                                <i class="bi bi-send me-2"></i>

                                Submit Review

                            </button>

                            <button
                                type="button"
                                class="btn btn-outline-secondary"
                                id="cancelReviewButton">

                                Cancel

                            </button>

                        </div>

                    </form>

                </div>

            </div>

        `;

        initializeReviewForm();

        formContainer.scrollIntoView({
            behavior: "smooth",
            block: "center"
        });

    }

    // ==========================================
    // SUBMIT REVIEW
    // ==========================================

    function initializeReviewForm() {

        const form =
            document.getElementById("customerReviewForm");

        const cancelButton =
            document.getElementById("cancelReviewButton");

        const submitButton =
            document.getElementById("submitReviewButton");

        const message =
            document.getElementById("reviewFormMessage");

        cancelButton.addEventListener("click", function () {

            document.getElementById("reviewFormContainer")
                .remove();

        });

        form.addEventListener("submit", async function (event) {

            event.preventDefault();

            if (!isLoggedIn()) {

                showLoginRedirect();

                return;

            }

            const rating =
                Number(document.getElementById("reviewRating").value);

            const title =
                document.getElementById("reviewTitle").value.trim();

            const comment =
                document.getElementById("reviewComment").value.trim();

            if (!rating || rating < 1 || rating > 5) {

                message.innerHTML = `
                    <div class="alert alert-danger">
                        Please select a rating between 1 and 5.
                    </div>
                `;

                return;

            }

            if (!title || !comment) {

                message.innerHTML = `
                    <div class="alert alert-danger">
                        Please enter your review title and comment.
                    </div>
                `;

                return;

            }

            submitButton.disabled = true;

            submitButton.innerHTML = `
                <span class="spinner-border spinner-border-sm me-2"></span>
                Submitting...
            `;

            message.innerHTML = "";

            try {

                const response = await CraftoraAuth.apiFetch(
                    "/reviews/",
                    {
                        method: "POST",

                        headers: {
                            "Content-Type": "application/json"
                        },

                        body: JSON.stringify({

                            product: currentProduct.id,

                            rating: rating,

                            title: title,

                            comment: comment

                        })
                    }
                );

                const data = await getResponseData(response);

                if (!response.ok) {

                    const errorMessage =
                        data.detail ||
                        data.product?.[0] ||
                        data.rating?.[0] ||
                        data.title?.[0] ||
                        data.comment?.[0] ||
                        JSON.stringify(data);

                    throw new Error(errorMessage);

                }

                message.innerHTML = `
                    <div class="alert alert-success">

                        <i class="bi bi-check-circle-fill me-2"></i>

                        Your review has been submitted successfully!

                    </div>
                `;

                form.reset();

                setTimeout(async function () {

                    document.getElementById("reviewFormContainer")
                        ?.remove();

                    await loadReviews();

                }, 1000);

            } catch (error) {

                console.error("Review submission error:", error);

                message.innerHTML = `
                    <div class="alert alert-danger">

                        ${escapeHTML(
                            error.message || "Unable to submit review."
                        )}

                    </div>
                `;

            } finally {

                submitButton.disabled = false;

                submitButton.innerHTML = `
                    <i class="bi bi-send me-2"></i>
                    Submit Review
                `;

            }

        });

    }

    // ==========================================
    // INITIALIZE REVIEWS
    // ==========================================

    initializeWriteReviewButton();

    // ==========================================
    // INITIAL LOAD
    // ==========================================

    loadProduct();

});
