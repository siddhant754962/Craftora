
document.addEventListener("DOMContentLoaded", () => {
    const cartContainer = document.getElementById("cartContainer");

    if (!cartContainer) return;

    const API_URL = "/cart/";

    // -------------------------------
    // HELPERS
    // -------------------------------

    function escapeHTML(value) {
        return String(value ?? "").replace(/[&<>"']/g, char => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        })[char]);
    }

    function formatPrice(value) {
        return Number(value || 0).toLocaleString("en-IN", {
            style: "currency",
            currency: "INR",
            maximumFractionDigits: 2
        });
    }

    function showMessage(message, type = "danger") {
        cartContainer.innerHTML = `
            <div class="alert alert-${type} text-center">
                ${escapeHTML(message)}
            </div>
        `;
    }

    function getImage(product) {
        return product?.main_image || "";
    }

    // -------------------------------
    // LOAD CART
    // -------------------------------

    async function loadCart() {
        cartContainer.innerHTML = `
            <div class="text-center py-5">
                <div class="spinner-border text-warning"></div>
                <p class="mt-3">Loading your cart...</p>
            </div>
        `;

        try {
            if (
                !window.CraftoraAuth ||
                !CraftoraAuth.isLoggedIn()
            ) {
                showMessage(
                    "Please login to view your cart.",
                    "warning"
                );
                return;
            }

            // Prevent an indefinitely stuck loading screen.
            const request = CraftoraAuth.apiFetch(API_URL);

            const response = await Promise.race([
                request,
                new Promise((_, reject) =>
                    setTimeout(
                        () => reject(new Error("Cart request timed out. Please reload and try again.")),
                        15000
                    )
                )
            ]);

            const rawData = await response.text();

            let data;

            try {
                data = JSON.parse(rawData);
            } catch {
                throw new Error(
                    "Server returned an invalid response. Please check Django server."
                );
            }

            if (!response.ok) {
                throw new Error(
                    data.detail ||
                    data.error ||
                    `Request failed (${response.status})`
                );
            }

            renderCart(data);

        } catch (error) {
            console.error("Cart loading error:", error);

            showMessage(
                error.message || "Unable to load your cart."
            );
        }
    }

    // -------------------------------
    // RENDER CART
    // -------------------------------

    function renderCart(cart) {
        const items = cart.items || [];

        if (items.length === 0) {
            cartContainer.innerHTML = `
                <div class="text-center py-5">
                    <h3>Your cart is empty</h3>
                    <p>Discover beautiful handmade products.</p>
                    <a href="/products/" class="btn btn-dark">
                        Explore Products
                    </a>
                </div>
            `;
            return;
        }

        const cartHTML = items.map(item => {
            const product = item.product_details || {};
            const image = getImage(product);

            return `
                <div class="card mb-3 shadow-sm">
                    <div class="card-body">
                        <div class="row align-items-center g-3">

                            <div class="col-3 col-md-2">
                                ${
                                    image
                                    ? `<img
                                        src="${escapeHTML(image)}"
                                        class="img-fluid rounded"
                                        alt="${escapeHTML(product.name)}"
                                        style="width:100%;height:110px;object-fit:cover;"
                                        onerror="this.style.display='none';"
                                    >`
                                    : `<div class="bg-light rounded text-center p-4">
                                        <span>No Image</span>
                                    </div>`
                                }
                            </div>

                            <div class="col-9 col-md-4">
                                <h5>${escapeHTML(product.name || "Product")}</h5>
                                <p class="text-muted mb-1">
                                    ${escapeHTML(product.artist_name || "")}
                                </p>
                                <strong>${formatPrice(product.price)}</strong>
                            </div>

                            <div class="col-6 col-md-3">
                                <label class="form-label">Quantity</label>
                                <input
                                    type="number"
                                    class="form-control cart-quantity"
                                    min="1"
                                    max="${Number(product.stock || 1)}"
                                    value="${Number(item.quantity || 1)}"
                                    data-id="${Number(item.id)}"
                                >
                            </div>

                            <div class="col-6 col-md-3 text-md-end">
                                <p class="mb-2">
                                    <strong>${formatPrice(item.line_total)}</strong>
                                </p>

                                <button
                                    class="btn btn-sm btn-outline-danger remove-cart-item"
                                    data-id="${Number(item.id)}"
                                >
                                    Remove
                                </button>
                            </div>

                        </div>
                    </div>
                </div>
            `;
        }).join("");

        cartContainer.innerHTML = `
            <div class="row">

                <div class="col-lg-8">
                    ${cartHTML}
                </div>

                <div class="col-lg-4">
                    <div class="card shadow-sm">
                        <div class="card-body">
                            <h4>Order Summary</h4>

                            <hr>

                            <div class="d-flex justify-content-between mb-2">
                                <span>Total Items</span>
                                <strong>${Number(cart.total_items || 0)}</strong>
                            </div>

                            <div class="d-flex justify-content-between mb-3">
                                <span>Subtotal</span>
                                <strong>${formatPrice(cart.subtotal)}</strong>
                            </div>

                            <hr>

                            <a
                                href="/orders/checkout-page/"
                                class="btn btn-dark w-100"
                            >
                                Proceed to Checkout
                            </a>
                        </div>
                    </div>
                </div>

            </div>
        `;
    }

    // -------------------------------
    // UPDATE QUANTITY
    // -------------------------------

    cartContainer.addEventListener("change", async event => {
        const input = event.target.closest(".cart-quantity");

        if (!input) return;

        const itemId = input.dataset.id;
        const quantity = Number(input.value);

        if (!Number.isInteger(quantity) || quantity < 1) {
            alert("Please enter a valid quantity.");
            await loadCart();
            return;
        }

        try {
            const response = await CraftoraAuth.apiFetch(
                `/cart/items/${itemId}/update/`,
                {
                    method: "PATCH",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({ quantity })
                }
            );

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.error || data.detail || "Quantity update failed."
                );
            }

            await loadCart();

        } catch (error) {
            console.error(error);
            alert(error.message);
            await loadCart();
        }
    });

    // -------------------------------
    // REMOVE CART ITEM
    // -------------------------------

    cartContainer.addEventListener("click", async event => {
        const button = event.target.closest(".remove-cart-item");

        if (!button) return;

        const itemId = button.dataset.id;

        if (!confirm("Remove this product from your cart?")) {
            return;
        }

        button.disabled = true;

        try {
            const response = await CraftoraAuth.apiFetch(
                `/cart/items/${itemId}/remove/`,
                {
                    method: "DELETE"
                }
            );

            if (!response.ok) {
                const data = await response.json();
                throw new Error(
                    data.error || data.detail || "Unable to remove product."
                );
            }

            await loadCart();

        } catch (error) {
            console.error(error);
            alert(error.message);
            button.disabled = false;
        }
    });

    // Initial cart loading
    loadCart();
});
