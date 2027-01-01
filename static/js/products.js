
document.addEventListener("DOMContentLoaded", () => {
    const productContainer = document.getElementById("productsContainer");

    if (!productContainer) return;

    const API_URL = "/api/products/";
    const PLACEHOLDER = "/static/images/product-placeholder.png";

    // ==========================================
    // PREMIUM PRODUCT CARD STYLES
    // ==========================================

    function injectProductStyles() {
        if (document.getElementById("craftora-product-styles")) return;

        const style = document.createElement("style");
        style.id = "craftora-product-styles";

        style.textContent = `
            #productsContainer {
                perspective: 1200px;
                row-gap: 26px;
            }

            #productsContainer > .craftora-product-column {
                display: flex;
            }

            .craftora-product-card {
                position: relative;
                width: 100%;
                height: 100%;
                overflow: hidden;
                background: #fffdf9;
                border: 1px solid rgba(183, 121, 69, 0.13);
                border-radius: 20px;
                box-shadow: 0 8px 25px rgba(41, 40, 32, 0.06);
                transform-style: preserve-3d;
                transition:
                    transform 0.22s ease,
                    box-shadow 0.3s ease,
                    border-color 0.3s ease;
                will-change: transform;
            }

            .craftora-product-card:hover {
                box-shadow: 0 22px 45px rgba(41, 40, 32, 0.14);
                border-color: rgba(183, 121, 69, 0.38);
            }

            .craftora-product-image-wrap {
                position: relative;
                height: 260px;
                overflow: hidden;
                background: #f1e9df;
                isolation: isolate;
            }

            .craftora-product-image {
                width: 100%;
                height: 100%;
                display: block;
                object-fit: cover;
                transition: transform 0.65s cubic-bezier(.2,.8,.2,1);
            }

            .craftora-product-card:hover .craftora-product-image {
                transform: scale(1.09);
            }

            .craftora-image-overlay {
                position: absolute;
                inset: 0;
                background: linear-gradient(
                    to top,
                    rgba(35, 29, 22, 0.28),
                    transparent 55%
                );
                pointer-events: none;
            }

            .craftora-product-tag {
                position: absolute;
                top: 14px;
                left: 14px;
                z-index: 2;
                padding: 7px 12px;
                border-radius: 30px;
                color: #fff;
                background: #6b705c;
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 1px;
                text-transform: uppercase;
                box-shadow: 0 4px 12px rgba(0,0,0,.12);
            }

            .craftora-product-number {
                position: absolute;
                right: 14px;
                top: 14px;
                z-index: 2;
                width: 34px;
                height: 34px;
                display: grid;
                place-items: center;
                border-radius: 50%;
                color: #292820;
                background: rgba(255,255,255,.9);
                font-size: 12px;
                font-weight: 700;
                backdrop-filter: blur(8px);
            }

            .craftora-product-content {
                padding: 19px;
                transform: translateZ(22px);
            }

            .craftora-product-category {
                display: block;
                margin-bottom: 9px;
                color: #b77945;
                font-size: 10px;
                font-weight: 800;
                letter-spacing: 1.5px;
                text-transform: uppercase;
            }

            .craftora-product-name {
                min-height: 48px;
                margin: 0 0 13px;
                color: #292820;
                font-family: "Playfair Display", Georgia, serif;
                font-size: 18px;
                font-weight: 700;
                line-height: 1.4;
                display: -webkit-box;
                -webkit-line-clamp: 2;
                -webkit-box-orient: vertical;
                overflow: hidden;
            }

            .craftora-product-divider {
                height: 1px;
                margin: 14px 0;
                background: linear-gradient(
                    to right,
                    rgba(183,121,69,.4),
                    transparent
                );
            }

            .craftora-product-bottom {
                display: flex;
                justify-content: space-between;
                align-items: center;
                gap: 10px;
            }

            .craftora-product-price-label {
                display: block;
                margin-bottom: 3px;
                color: #8b887e;
                font-size: 10px;
                letter-spacing: 1px;
                text-transform: uppercase;
            }

            .craftora-product-price {
                color: #292820;
                font-size: 21px;
                font-weight: 800;
                white-space: nowrap;
            }

            .craftora-view-button {
                display: inline-flex;
                align-items: center;
                justify-content: center;
                gap: 7px;
                padding: 11px 15px;
                border: 1px solid #292820;
                border-radius: 30px;
                color: #fff;
                background: #292820;
                font-size: 11px;
                font-weight: 700;
                text-decoration: none;
                white-space: nowrap;
                transition: all .3s ease;
            }

            .craftora-view-button:hover {
                color: #fff;
                background: #b77945;
                border-color: #b77945;
                transform: translateY(-2px);
            }

            .craftora-product-card a:focus-visible {
                outline: 3px solid #b77945;
                outline-offset: 4px;
            }

            .craftora-product-loading,
            .craftora-product-empty,
            .craftora-product-error {
                padding: 65px 20px;
                text-align: center;
                color: #292820;
                background: #fffdf9;
                border: 1px solid rgba(183,121,69,.15);
                border-radius: 20px;
            }

            .craftora-loader {
                width: 45px;
                height: 45px;
                margin: 0 auto 17px;
                border: 3px solid #eadfd2;
                border-top-color: #b77945;
                border-radius: 50%;
                animation: craftoraSpin .8s linear infinite;
            }

            .craftora-state-icon {
                display: grid;
                place-items: center;
                width: 58px;
                height: 58px;
                margin: 0 auto 15px;
                border-radius: 50%;
                color: #b77945;
                background: #f7f1e8;
                font-size: 25px;
            }

            .craftora-product-empty h5,
            .craftora-product-error h5 {
                font-family: "Playfair Display", Georgia, serif;
                font-weight: 700;
            }

            .craftora-product-empty p,
            .craftora-product-error p {
                color: #827e74;
                font-size: 13px;
            }

            .craftora-retry-button {
                padding: 10px 22px;
                border: none;
                border-radius: 30px;
                color: white;
                background: #292820;
                font-size: 12px;
                font-weight: 700;
                cursor: pointer;
                transition: background .2s ease;
            }

            .craftora-retry-button:hover {
                background: #b77945;
            }

            @keyframes craftoraSpin {
                to { transform: rotate(360deg); }
            }

            @keyframes craftoraFadeUp {
                from {
                    opacity: 0;
                    transform: translateY(22px);
                }
                to {
                    opacity: 1;
                    transform: translateY(0);
                }
            }

            .craftora-product-column {
                animation: craftoraFadeUp .55s ease both;
            }

            @media (max-width: 575px) {
                #productsContainer {
                    row-gap: 15px;
                }

                .craftora-product-image-wrap {
                    height: 175px;
                }

                .craftora-product-content {
                    padding: 12px;
                }

                .craftora-product-name {
                    min-height: 42px;
                    font-size: 14px;
                    margin-bottom: 8px;
                }

                .craftora-product-category {
                    font-size: 9px;
                    letter-spacing: 1px;
                }

                .craftora-product-price {
                    font-size: 16px;
                }

                .craftora-product-price-label {
                    font-size: 8px;
                }

                .craftora-view-button {
                    padding: 9px 10px;
                    font-size: 9px;
                    gap: 4px;
                }

                .craftora-product-tag {
                    top: 9px;
                    left: 9px;
                    padding: 5px 8px;
                    font-size: 8px;
                }

                .craftora-product-number {
                    top: 9px;
                    right: 9px;
                    width: 27px;
                    height: 27px;
                    font-size: 10px;
                }

                .craftora-product-divider {
                    margin: 10px 0;
                }
            }

            @media (prefers-reduced-motion: reduce) {
                .craftora-product-card,
                .craftora-product-image,
                .craftora-view-button {
                    transition: none !important;
                    animation: none !important;
                }
            }
        `;

        document.head.appendChild(style);
    }

    // ==========================================
    // SAFE HTML HELPERS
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

    function getProductImage(image) {
        if (!image) return PLACEHOLDER;

        try {
            const url = new URL(image, window.location.origin);

            if (
                url.protocol === "https:" ||
                url.protocol === "http:"
            ) {
                return url.href;
            }
        } catch (error) {
            console.warn("Invalid product image URL:", error);
        }

        return PLACEHOLDER;
    }

    function getProductUrl(product) {
        const identifier = product.slug || product.id;

        if (identifier === undefined || identifier === null) {
            return "/products/";
        }

        return "/products/" + encodeURIComponent(String(identifier)) + "/";
    }

    function formatPrice(price) {
        const amount = Number(price);

        if (!Number.isFinite(amount)) return "Price unavailable";

        return "₹" + amount.toLocaleString("en-IN", {
            maximumFractionDigits: 2
        });
    }

    // ==========================================
    // LOADING STATE
    // ==========================================

    function showLoading() {
        productContainer.innerHTML = `
            <div class="col-12">
                <div class="craftora-product-loading">
                    <div class="craftora-loader"></div>
                    <h5>Discovering Beautiful Crafts</h5>
                    <p class="mb-0">Please wait while we prepare your collection...</p>
                </div>
            </div>
        `;
    }

    // ==========================================
    // EMPTY STATE
    // ==========================================

    function showEmptyState() {
        productContainer.innerHTML = `
            <div class="col-12">
                <div class="craftora-product-empty">
                    <div class="craftora-state-icon">
                        <i class="bi bi-bag-heart"></i>
                    </div>
                    <h5>Something Beautiful Is Coming</h5>
                    <p class="mb-0">
                        No handmade products are available right now.
                        Please check back soon.
                    </p>
                </div>
            </div>
        `;
    }

    // ==========================================
    // ERROR STATE
    // ==========================================

    function showError() {
        productContainer.innerHTML = `
            <div class="col-12">
                <div class="craftora-product-error">
                    <div class="craftora-state-icon">
                        <i class="bi bi-cloud-slash"></i>
                    </div>
                    <h5>Unable to Load Collection</h5>
                    <p>Please check your connection and try again.</p>
                    <button type="button" class="craftora-retry-button"
                        id="craftoraRetryProducts">
                        <i class="bi bi-arrow-clockwise me-1"></i>
                        Try Again
                    </button>
                </div>
            </div>
        `;

        document.getElementById("craftoraRetryProducts")
            ?.addEventListener("click", loadProducts);
    }

    // ==========================================
    // PRODUCT CARD
    // ==========================================

    function createProductCard(product, index) {
        const name = escapeHTML(product.name || "Handcrafted Product");
        const category = escapeHTML(product.category_name || "Handmade Collection");
        const price = formatPrice(product.price);
        const image = escapeHTML(getProductImage(product.main_image));
        const productUrl = escapeHTML(getProductUrl(product));

        return `
            <div class="col-6 col-lg-4 col-xl-3 craftora-product-column"
                 style="animation-delay:${Math.min(index * 60, 500)}ms">

                <article class="craftora-product-card">

                    <div class="craftora-product-image-wrap">

                        <span class="craftora-product-tag">
                            <i class="bi bi-flower1 me-1"></i>
                            Handmade
                        </span>

                        <span class="craftora-product-number">
                            ${String(index + 1).padStart(2, "0")}
                        </span>

                        <a href="${productUrl}" aria-label="View ${name}">
                            <img
                                src="${image}"
                                class="craftora-product-image"
                                alt="${name}"
                                loading="lazy"
                                decoding="async"
                                onerror="this.onerror=null;this.src='${PLACEHOLDER}'">
                        </a>

                        <div class="craftora-image-overlay"></div>

                    </div>

                    <div class="craftora-product-content">

                        <span class="craftora-product-category">
                            ${category}
                        </span>

                        <h3 class="craftora-product-name">
                            ${name}
                        </h3>

                        <div class="craftora-product-divider"></div>

                        <div class="craftora-product-bottom">

                            <div>
                                <span class="craftora-product-price-label">
                                    Price
                                </span>
                                <span class="craftora-product-price">
                                    ${escapeHTML(price)}
                                </span>
                            </div>

                            <a href="${productUrl}"
                               class="craftora-view-button">
                                Explore
                                <i class="bi bi-arrow-up-right"></i>
                            </a>

                        </div>

                    </div>

                </article>
            </div>
        `;
    }

    // ==========================================
    // 3D TILT INTERACTION
    // ==========================================

    function initialize3DEffect() {
        const cards = productContainer.querySelectorAll(
            ".craftora-product-card"
        );

        const isTouchDevice =
            window.matchMedia("(hover: none)").matches;

        const reducedMotion =
            window.matchMedia("(prefers-reduced-motion: reduce)").matches;

        if (isTouchDevice || reducedMotion) return;

        cards.forEach(card => {
            card.addEventListener("pointermove", event => {
                const rect = card.getBoundingClientRect();

                const x = event.clientX - rect.left;
                const y = event.clientY - rect.top;

                const centerX = rect.width / 2;
                const centerY = rect.height / 2;

                const rotateX = ((y - centerY) / centerY) * -5;
                const rotateY = ((x - centerX) / centerX) * 5;

                card.style.transition = "transform 0.08s ease-out";

                card.style.transform = `
                    perspective(1000px)
                    rotateX(${rotateX}deg)
                    rotateY(${rotateY}deg)
                    translateY(-5px)
                `;
            });

            card.addEventListener("pointerleave", () => {
                card.style.transition =
                    "transform 0.35s ease, box-shadow 0.3s ease";

                card.style.transform =
                    "perspective(1000px) rotateX(0) rotateY(0) translateY(0)";
            });
        });
    }

    // ==========================================
    // LOAD PRODUCTS FROM API
    // ==========================================

    async function loadProducts() {
        showLoading();

        try {
            const response = await fetch(API_URL, {
                method: "GET",
                headers: {
                    "Accept": "application/json"
                }
            });

            if (!response.ok) {
                throw new Error("Unable to fetch products.");
            }

            const data = await response.json();

            // Supports paginated and non-paginated responses.
            const products = Array.isArray(data)
                ? data
                : (Array.isArray(data.results) ? data.results : []);

            if (!products.length) {
                showEmptyState();
                return;
            }

            productContainer.innerHTML = products
                .map((product, index) => createProductCard(product, index))
                .join("");

            initialize3DEffect();

        } catch (error) {
            console.error("Craftora product loading error:", error);
            showError();
        }
    }

    // ==========================================
    // INITIALIZE
    // ==========================================

    injectProductStyles();
    loadProducts();

});
