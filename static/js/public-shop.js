
document.addEventListener("DOMContentLoaded", () => {

    // ==========================================
    // CONFIGURATION
    // ==========================================

    const slug = window.CRAFTORA_PUBLIC_SHOP_SLUG;

    const API_URL = `/sellers/shop-data/${encodeURIComponent(slug)}/`;

    const loading = document.getElementById("shopProductsLoading");
    const grid = document.getElementById("shopProductsGrid");
    const empty = document.getElementById("shopProductsEmpty");
    const errorBox = document.getElementById("shopProductsError");
    const searchInput = document.getElementById("shopProductSearch");

    let allProducts = [];

    // ==========================================
    // HELPERS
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
            style: "currency",
            currency: "INR",
            maximumFractionDigits: 2
        });

    }

    function getImageURL(image) {

        if (!image) return "";

        if (typeof image === "string") return image;

        return image.image || image.image_url || image.url || "";

    }

    function setImage(elementId, imageURL) {

        const image = document.getElementById(elementId);

        if (!image || !imageURL) return;

        image.src = imageURL;
        image.style.display = "block";

        image.onerror = () => {
            image.style.display = "none";
        };

    }

    function showError(message) {

        loading.classList.add("d-none");
        grid.classList.add("d-none");
        empty.classList.add("d-none");

        errorBox.textContent = message;
        errorBox.classList.remove("d-none");

    }

    // ==========================================
    // LOAD SHOP INFORMATION
    // ==========================================

    function renderShop(data) {

        document.getElementById("publicShopName").textContent =
            data.shop_name || "Artist Shop";

        document.getElementById("publicShopDescription").textContent =
            data.description || "Discover beautiful handmade creations.";

        document.getElementById("publicShopLocation").textContent =
            data.location || "Location not specified";

        const productCount = Number(data.product_count || 0);

        document.getElementById("publicShopProductCount").textContent =
            `${productCount} Products`;

        document.getElementById("shopTotalProducts").textContent =
            productCount.toLocaleString("en-IN");

        // Logo
        if (data.logo) {

            setImage("publicShopLogo", getImageURL(data.logo));

            document.getElementById(
                "publicShopLogoPlaceholder"
            ).style.display = "none";

        }

        // Banner
        if (data.banner) {
            setImage("publicShopBanner", getImageURL(data.banner));
        }

        // Website
        if (data.website) {

            const website = document.getElementById("publicShopWebsite");

            website.href = data.website;
            website.style.display = "inline-flex";

        }

        // Instagram
        if (data.instagram) {

            const instagram =
                document.getElementById("publicShopInstagram");

            instagram.href = data.instagram;
            instagram.style.display = "inline-flex";

        }

    }

    // ==========================================
    // RENDER PRODUCTS
    // ==========================================

    function renderProducts(products) {

        grid.innerHTML = "";

        loading.classList.add("d-none");
        errorBox.classList.add("d-none");

        if (!products.length) {

            grid.classList.add("d-none");
            empty.classList.remove("d-none");

            return;

        }

        empty.classList.add("d-none");
        grid.classList.remove("d-none");

        products.forEach(product => {

            const productName = escapeHTML(product.name);

            const productPrice = formatPrice(product.price);

            const imageURL = getImageURL(product.main_image);

            const productURL =
                `/products/${encodeURIComponent(product.slug)}/`;

            const card = document.createElement("article");

            card.className = "shop-product-card";

            const imageWrapper = document.createElement("div");
            imageWrapper.className = "shop-product-image-wrapper";

            if (imageURL) {

                const image = document.createElement("img");

                image.className = "shop-product-image";
                image.alt = productName;
                image.loading = "lazy";
                image.src = imageURL;

                image.onerror = () => {
                    imageWrapper.innerHTML = `
                        <div class="d-flex align-items-center justify-content-center h-100 text-muted">
                            <i class="bi bi-image fs-1"></i>
                        </div>
                    `;
                };

                imageWrapper.appendChild(image);

            } else {

                imageWrapper.innerHTML = `
                    <div class="d-flex align-items-center justify-content-center h-100 text-muted">
                        <i class="bi bi-image fs-1"></i>
                    </div>
                `;

            }

            const info = document.createElement("div");

            info.className = "shop-product-info";

            const title = document.createElement("h5");
            title.textContent = product.name || "Handmade Product";

            const price = document.createElement("div");
            price.className = "shop-product-price";
            price.textContent = productPrice;

            const link = document.createElement("a");

            link.href = productURL;
            link.className = "shop-view-product";
            link.textContent = "View Product";

            info.appendChild(title);
            info.appendChild(price);
            info.appendChild(link);

            card.appendChild(imageWrapper);
            card.appendChild(info);

            grid.appendChild(card);

        });

    }

    // ==========================================
    // SEARCH PRODUCTS
    // ==========================================

    function filterProducts() {

        const searchTerm = searchInput.value
            .trim()
            .toLowerCase();

        const filtered = allProducts.filter(product => {

            const name = String(product.name || "").toLowerCase();

            const description = String(
                product.description || ""
            ).toLowerCase();

            return (
                name.includes(searchTerm) ||
                description.includes(searchTerm)
            );

        });

        renderProducts(filtered);

    }

    searchInput.addEventListener("input", filterProducts);

    // ==========================================
    // FETCH PUBLIC SHOP
    // ==========================================

    async function loadPublicShop() {

        if (!slug) {

            showError("Invalid shop address.");

            return;

        }

        try {

            const response = await fetch(API_URL);

            if (!response.ok) {

                if (response.status === 404) {
                    throw new Error(
                        "Shop not found or this seller is not approved."
                    );
                }

                throw new Error("Unable to load shop information.");

            }

            const data = await response.json();

            renderShop(data);

            allProducts = Array.isArray(data.products)
                ? data.products
                : [];

            renderProducts(allProducts);

            console.log("Public Seller Shop Loaded:", data);

        } catch (error) {

            console.error("Public Shop Error:", error);

            showError(
                error.message || "Unable to load this shop."
            );

        }

    }

    // ==========================================
    // INITIALIZE
    // ==========================================

    loadPublicShop();

});
