
document.addEventListener("DOMContentLoaded", function () {

    const container = document.getElementById("shopProductsContainer");

    // Run only on Shop page
    if (!container) return;

    const API_URL = "/api/products/";
    const CATEGORY_URL = "/api/products/categories/";

    const searchForm = document.getElementById("shopSearchForm");
    const searchInput = document.getElementById("shopSearch");
    const categoryFilter = document.getElementById("categoryFilter");
    const sortFilter = document.getElementById("sortFilter");

    const productCount = document.getElementById("productCount");
    const pageInfo = document.getElementById("pageInfo");

    const previousButton = document.getElementById("previousPage");
    const nextButton = document.getElementById("nextPage");
    const clearButton = document.getElementById("clearFilters");

    let currentPage = 1;
    let nextUrl = null;
    let previousUrl = null;

    // HTML escaping
    function escapeHTML(value) {
        return String(value ?? "").replace(/[&<>"']/g, char => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        })[char]);
    }

    // Format price
    function formatPrice(price) {
        return Number(price || 0).toLocaleString("en-IN", {
            maximumFractionDigits: 2
        });
    }

    // Get correct product image
    function getProductImage(product) {

        const images = Array.isArray(product.images)
            ? product.images
            : [];

        const primaryImage = images.find(img => img.is_primary);

        return (
            product.main_image ||
            primaryImage?.image ||
            images[0]?.image ||
            null
        );
    }

    // Render image
    function renderProductImage(product) {

        const image = getProductImage(product);

        if (!image) {
            return `
                <div class="product-image-placeholder d-flex
                    align-items-center justify-content-center bg-light"
                    style="height:230px;">
                    <i class="bi bi-image fs-1 text-muted"></i>
                </div>
            `;
        }

        return `
            <img
                src="${escapeHTML(image)}"
                alt="${escapeHTML(product.name)}"
                class="card-img-top"
                loading="lazy"
                style="height:230px; object-fit:cover;"
                onerror="this.outerHTML='<div class=&quot;product-image-placeholder d-flex align-items-center justify-content-center bg-light&quot; style=&quot;height:230px;&quot;><i class=&quot;bi bi-image fs-1 text-muted&quot;></i></div>';"
            >
        `;
    }

    // Load categories
    async function loadCategories() {

        try {

            const response = await fetch(CATEGORY_URL);

            if (!response.ok) {
                throw new Error("Could not load categories.");
            }

            const data = await response.json();

            const categories = Array.isArray(data)
                ? data
                : (data.results || []);

            categoryFilter.innerHTML =
                '<option value="">All Categories</option>';

            categories.forEach(category => {

                const option = document.createElement("option");

                option.value = category.id;
                option.textContent = category.name;

                categoryFilter.appendChild(option);

            });

        } catch (error) {
            console.error("Category error:", error);
        }
    }

    // Build API URL
    function buildAPIUrl() {

        const params = new URLSearchParams();

        const search = searchInput.value.trim();
        const category = categoryFilter.value;
        const ordering = sortFilter.value;

        if (search) params.set("search", search);
        if (category) params.set("category", category);
        if (ordering) params.set("ordering", ordering);

        params.set("page", currentPage);

        return `${API_URL}?${params.toString()}`;
    }

    // Render products
    function renderProducts(products) {

        if (!products.length) {

            container.innerHTML = `
                <div class="col-12 text-center py-5">
                    <i class="bi bi-search fs-1 text-muted"></i>
                    <h5 class="mt-3">No products found</h5>
                    <p class="text-muted">
                        Try another search or category.
                    </p>
                </div>
            `;

            return;
        }

        container.innerHTML = products.map(product => {

            // IMPORTANT: Slug-based URL
            const productUrl = `/products/${encodeURIComponent(product.slug)}/`;

            const isAvailable = Number(product.stock) > 0;
            const image = renderProductImage(product);

            return `
                <div class="col-12 col-sm-6 col-lg-4 col-xl-3">

                    <div class="card h-100 border-0 shadow-sm product-card">

                        <!-- Product Image -->
                        <a href="${productUrl}"
                           class="text-decoration-none">

                            ${image}

                        </a>

                        <div class="card-body d-flex flex-column">

                            <!-- Category -->
                            <p class="small text-muted mb-2">
                                ${escapeHTML(
                                    product.category_name || "Handmade"
                                )}
                            </p>

                            <!-- Product Name -->
                            <h5 class="card-title">

                                <a href="${productUrl}"
                                   class="text-dark text-decoration-none">

                                    ${escapeHTML(product.name)}

                                </a>

                            </h5>

                            <!-- Artist -->
                            <p class="text-muted small mb-3">
                                By ${escapeHTML(
                                    product.artist_name || "Craftora Artist"
                                )}
                            </p>

                            <div class="mt-auto">

                                <!-- Price and Stock -->
                                <div class="d-flex justify-content-between
                                    align-items-center mb-3">

                                    <strong class="fs-5">
                                        ₹${formatPrice(product.price)}
                                    </strong>

                                    <span class="badge ${
                                        isAvailable
                                            ? "bg-success"
                                            : "bg-danger"
                                    }">

                                        ${
                                            isAvailable
                                                ? "In Stock"
                                                : "Out of Stock"
                                        }

                                    </span>

                                </div>

                                <!-- View Details -->
                                <a href="${productUrl}"
                                   class="btn btn-outline-dark w-100">

                                    <i class="bi bi-eye me-2"></i>
                                    View Details

                                </a>



                                <button
    type="button"
    class="btn btn-outline-danger w-100 mt-2 wishlist-btn"
    data-product-id="${product.id}">

    <i class="bi bi-heart"></i>
    Add to Wishlist

</button>

<div class="wishlist-message mt-2"></div>

                            </div>

                        </div>

                    </div>

                </div>
            `;

        }).join("");
    }

    // Fetch products
    async function loadProducts(url = null) {

        container.innerHTML = `
            <div class="col-12 text-center py-5">
                <div class="spinner-border text-warning"></div>
                <p class="mt-3 text-muted">Loading products...</p>
            </div>
        `;

        try {

            const response = await fetch(url || buildAPIUrl());

            if (!response.ok) {
                throw new Error("Unable to fetch products.");
            }

            const data = await response.json();

            const products = Array.isArray(data)
                ? data
                : (data.results || []);

            renderProducts(products);

            if (Array.isArray(data)) {

                nextUrl = null;
                previousUrl = null;

                productCount.textContent =
                    `${products.length} products`;

            } else {

                nextUrl = data.next;
                previousUrl = data.previous;

                productCount.textContent =
                    `${data.count ?? products.length} products found`;
            }

            previousButton.disabled = !previousUrl;
            nextButton.disabled = !nextUrl;

            pageInfo.textContent = `Page ${currentPage}`;

        } catch (error) {

            console.error("Product loading error:", error);

            container.innerHTML = `
                <div class="col-12 text-center py-5">

                    <i class="bi bi-exclamation-circle
                        fs-1 text-danger"></i>

                    <h5 class="mt-3">Something went wrong</h5>

                    <p class="text-muted">
                        Unable to load products. Please try again.
                    </p>

                    <button class="btn btn-outline-dark"
                            id="retryProducts">

                        Try Again

                    </button>

                </div>
            `;

            document.getElementById("retryProducts")
                .addEventListener("click", () => loadProducts());

            productCount.textContent = "Products unavailable";

            nextUrl = null;
            previousUrl = null;

            previousButton.disabled = true;
            nextButton.disabled = true;
        }
    }

    // Search
    searchForm.addEventListener("submit", function (event) {

        event.preventDefault();

        currentPage = 1;
        loadProducts();

    });

    // Category filter
    categoryFilter.addEventListener("change", function () {

        currentPage = 1;
        loadProducts();

    });

    // Sorting
    sortFilter.addEventListener("change", function () {

        currentPage = 1;
        loadProducts();

    });

    // Previous page
    previousButton.addEventListener("click", function () {

        if (!previousUrl) return;

        currentPage--;
        loadProducts(previousUrl);

    });

    // Next page
    nextButton.addEventListener("click", function () {

        if (!nextUrl) return;

        currentPage++;
        loadProducts(nextUrl);

    });

    // Clear filters
    clearButton.addEventListener("click", function () {

        searchInput.value = "";
        categoryFilter.value = "";
        sortFilter.value = "-created_at";

        currentPage = 1;

        loadProducts();

    });


// Add to Wishlist - Event Delegation
container.addEventListener("click", async function (event) {

    const button = event.target.closest(".wishlist-btn");

    if (!button) return;

    if (!window.CraftoraAuth ||
        !CraftoraAuth.isLoggedIn()) {

        window.location.href =
            "/accounts/login-page/?next=" +
            encodeURIComponent(window.location.pathname);

        return;
    }

    const productId = button.dataset.productId;
    const message = button.nextElementSibling;

    button.disabled = true;

    button.innerHTML = `
        <span class="spinner-border spinner-border-sm"></span>
        Adding...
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
                    product_id: Number(productId)
                })
            }
        );

        let data = {};

        try {
            data = await response.json();
        } catch (error) {
            data = {};
        }

        if (!response.ok) {
            throw new Error(
                data.detail ||
                data.message ||
                JSON.stringify(data)
            );
        }

        message.innerHTML = `
            <div class="alert alert-success py-2 small mb-0">
                <i class="bi bi-heart-fill"></i>
                Added to Wishlist!
                <a href="/cart/wishlist/page/"
                   class="alert-link">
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

        message.textContent =
            error.message || "Unable to add to wishlist.";

        message.className = "wishlist-message mt-2 text-danger small";

        button.innerHTML = `
            <i class="bi bi-heart"></i>
            Add to Wishlist
        `;

    } finally {

        button.disabled = false;

    }

});






    // Initial loading
    async function initializeShop() {

        await loadCategories();
        await loadProducts();

    }

    initializeShop();

});
