
document.addEventListener("DOMContentLoaded", async function () {

    // ==========================================
    // CONFIGURATION
    // ==========================================

    const API_URL = "/sellers/products-data/";
    const CATEGORY_URL = "/api/products/categories/";

    const tableBody = document.getElementById("sellerProductsTable");
    const loading = document.getElementById("productsLoading");
    const tableWrapper = document.getElementById("productsTableWrapper");
    const emptyState = document.getElementById("productsEmpty");
    const errorBox = document.getElementById("productsError");

    const searchInput = document.getElementById("productSearch");
    const statusFilter = document.getElementById("productStatusFilter");
    const sortSelect = document.getElementById("productSort");

    const addProductBtn = document.getElementById("addProductBtn");
    const addProductModalElement = document.getElementById("addProductModal");

    const addProductForm = document.getElementById("addProductForm");
    const saveProductBtn = document.getElementById("saveProductBtn");

    const productFormMessage = document.getElementById(
        "productFormMessage"
    );

    const productImageInput = document.getElementById(
        "newProductImage"
    );

    const productImagePreview = document.getElementById(
        "productImagePreview"
    );

    const productImagePreviewWrapper = document.getElementById(
        "productImagePreviewWrapper"
    );

    let allProducts = [];
    let addProductModal = null;
    let editingProductId = null;
    let currentImageURL = null;

    // ==========================================
    // HELPERS
    // ==========================================

    function setText(id, value) {

        const element = document.getElementById(id);

        if (element) {
            element.textContent = value;
        }
    }

    function showError(message) {

        if (errorBox) {
            errorBox.textContent = message;
            errorBox.style.display = "block";
        }

        if (loading) {
            loading.style.display = "none";
        }
    }

    function escapeHTML(value) {

        return String(value ?? "").replace(
            /[&<>"']/g,
            character => ({
                "&": "&amp;",
                "<": "&lt;",
                ">": "&gt;",
                '"': "&quot;",
                "'": "&#039;"
            })[character]
        );
    }

    function getImageURL(product) {

        let image = product.main_image;

        if (!image && product.images?.length) {
            image = product.images[0].image;
        }

        if (image && typeof image === "object") {
            image = image.image || image.url;
        }

        return image || "";
    }

    function formatPrice(price) {

        return Number(price || 0).toLocaleString("en-IN", {
            style: "currency",
            currency: "INR",
            maximumFractionDigits: 2
        });
    }

    function showProductFormMessage(message, type = "danger") {

        if (!productFormMessage) return;

        productFormMessage.className = `alert alert-${type}`;
        productFormMessage.textContent = message;
        productFormMessage.style.display = "block";
    }

    function hideProductFormMessage() {

        if (productFormMessage) {
            productFormMessage.style.display = "none";
        }
    }

    function clearImagePreview() {

        if (currentImageURL) {

            URL.revokeObjectURL(currentImageURL);
            currentImageURL = null;
        }

        if (productImageInput) {
            productImageInput.value = "";
        }

        if (productImagePreview) {
            productImagePreview.src = "";
        }

        if (productImagePreviewWrapper) {
            productImagePreviewWrapper.style.display = "none";
        }
    }

    function setImagePreview(imageURL) {

        if (!productImagePreview || !productImagePreviewWrapper) {
            return;
        }

        if (currentImageURL) {
            URL.revokeObjectURL(currentImageURL);
            currentImageURL = null;
        }

        if (imageURL) {

            productImagePreview.src = imageURL;

            productImagePreviewWrapper.style.display = "block";

        } else {

            productImagePreview.src = "";

            productImagePreviewWrapper.style.display = "none";
        }
    }

    // ==========================================
    // STEP 1: AUTHENTICATION
    // ==========================================

    if (
        !window.CraftoraAuth ||
        !CraftoraAuth.isLoggedIn()
    ) {

        window.location.replace(
            "/accounts/login-page/"
        );

        return;
    }

    try {

        const profileResponse = await CraftoraAuth.apiFetch(
            "/accounts/profile/"
        );

        if (!profileResponse.ok) {

            throw new Error(
                "Unable to verify your account."
            );
        }

        const profile = await profileResponse.json();

        if (
            String(profile.role || "").toUpperCase() !== "ARTIST"
        ) {

            window.location.replace("/");
            return;
        }

        await loadProducts();
        await loadCategories();

    } catch (error) {

        console.error(
            "Seller Products Error:",
            error
        );

        showError(
            error.message ||
            "Unable to load seller products."
        );
    }

    // ==========================================
    // STEP 2: LOAD PRODUCTS
    // ==========================================

    async function loadProducts() {

        if (loading) {
            loading.style.display = "block";
        }

        if (tableWrapper) {
            tableWrapper.style.display = "none";
        }

        if (emptyState) {
            emptyState.style.display = "none";
        }

        if (errorBox) {
            errorBox.style.display = "none";
        }

        const response = await CraftoraAuth.apiFetch(
            API_URL
        );

        if (response.status === 401) {

            CraftoraAuth.clearTokens();

            window.location.replace(
                "/accounts/login-page/"
            );

            return;
        }

        const data = await response.json();

        if (!response.ok) {

            throw new Error(
                data.detail ||
                "Could not fetch products."
            );
        }

        allProducts = Array.isArray(data)
            ? data
            : (data.results || []);

        console.log(
            "Seller Products Loaded:",
            allProducts
        );

        updateStatistics();
        applyFilters();
    }

    // ==========================================
    // STEP 3: LOAD PRODUCT CATEGORIES
    // ==========================================

    async function loadCategories() {

        const categorySelect = document.getElementById(
            "newProductCategory"
        );

        if (!categorySelect) return;

        try {

            categorySelect.disabled = true;

            const response = await CraftoraAuth.apiFetch(
                CATEGORY_URL
            );

            if (!response.ok) {

                throw new Error(
                    "Unable to load categories."
                );
            }

            const data = await response.json();

            const categories = Array.isArray(data)
                ? data
                : (data.results || []);

            categorySelect.innerHTML = `
                <option value="">Select Category</option>
            `;

            categories.forEach(category => {

                const option = document.createElement("option");

                option.value = category.id;
                option.textContent = category.name;

                categorySelect.appendChild(option);

            });

        } catch (error) {

            console.error(
                "Category Loading Error:",
                error
            );

            showProductFormMessage(
                "Unable to load categories. Please refresh the page."
            );

        } finally {

            categorySelect.disabled = false;
        }
    }

    // ==========================================
    // STEP 4: UPDATE STATISTICS
    // ==========================================

    function updateStatistics() {

        const total = allProducts.length;

        const published = allProducts.filter(
            product => product.status === "PUBLISHED"
        ).length;

        const drafts = allProducts.filter(
            product => product.status === "DRAFT"
        ).length;

        const stock = allProducts.reduce(
            (sum, product) => {

                return sum + Number(product.stock || 0);

            },
            0
        );

        setText("totalProducts", total);
        setText("publishedProducts", published);
        setText("draftProducts", drafts);
        setText("totalStock", stock);

        setText(
            "productCount",
            `${total} Products`
        );
    }

    // ==========================================
    // STEP 5: FILTER AND SORT
    // ==========================================

    function applyFilters() {

        const search = (
            searchInput?.value || ""
        ).trim().toLowerCase();

        const selectedStatus = (
            statusFilter?.value || ""
        );

        const ordering = (
            sortSelect?.value || "-created_at"
        );

        let products = [...allProducts];

        // Search

        if (search) {

            products = products.filter(product => {

                const name = String(
                    product.name || ""
                ).toLowerCase();

                const category = String(
                    product.category_name || ""
                ).toLowerCase();

                return (
                    name.includes(search) ||
                    category.includes(search)
                );
            });
        }

        // Status filter

        if (selectedStatus) {

            products = products.filter(
                product => product.status === selectedStatus
            );
        }

        // Sorting

        products.sort((a, b) => {

            if (ordering === "price") {
                return Number(a.price) - Number(b.price);
            }

            if (ordering === "-price") {
                return Number(b.price) - Number(a.price);
            }

            if (ordering === "name") {

                return String(a.name || "").localeCompare(
                    String(b.name || "")
                );
            }

            const dateA = new Date(
                a.created_at || 0
            ).getTime();

            const dateB = new Date(
                b.created_at || 0
            ).getTime();

            return ordering === "created_at"
                ? dateA - dateB
                : dateB - dateA;
        });

        renderProducts(products);
    }

    // ==========================================
    // STEP 6: RENDER PRODUCTS
    // ==========================================

    function renderProducts(products) {

        if (loading) {
            loading.style.display = "none";
        }

        if (tableBody) {
            tableBody.innerHTML = "";
        }

        if (!products.length) {

            if (tableWrapper) {
                tableWrapper.style.display = "none";
            }

            if (emptyState) {
                emptyState.style.display = "block";
            }

            return;
        }

        if (emptyState) {
            emptyState.style.display = "none";
        }

        if (tableWrapper) {
            tableWrapper.style.display = "block";
        }

        products.forEach(product => {

            const row = document.createElement("tr");

            const name = escapeHTML(
                product.name || "Unnamed Product"
            );

            const category = escapeHTML(
                product.category_name || "Uncategorized"
            );

            const status = String(
                product.status || "UNKNOWN"
            ).toUpperCase();

            const stock = Number(
                product.stock || 0
            );

            const imageURL = getImageURL(product);

            let statusClass = "status-other";

            if (status === "PUBLISHED") {
                statusClass = "status-published";
            } else if (status === "DRAFT") {
                statusClass = "status-draft";
            }

            const image = imageURL
                ? `<img src="${escapeHTML(imageURL)}"
                        class="product-image"
                        alt="${name}"
                        onerror="this.style.display='none'">`
                : `<div class="product-image d-flex
                              align-items-center justify-content-center">
                       <i class="bi bi-image"></i>
                   </div>`;

            row.innerHTML = `

                <td>
                    <div class="product-info">

                        ${image}

                        <div>

                            <div class="product-name">
                                ${name}
                            </div>

                            <div class="product-category">
                                ${category}
                            </div>

                        </div>

                    </div>
                </td>

                <td class="fw-semibold">
                    ${formatPrice(product.price)}
                </td>

                <td>
                    ${stock}
                </td>

                <td>
                    <span class="product-status ${statusClass}">
                        ${escapeHTML(status)}
                    </span>
                </td>

                <td>
                    ${
                        product.is_featured
                            ? '<span class="text-success"><i class="bi bi-star-fill"></i> Yes</span>'
                            : '<span class="text-muted">No</span>'
                    }
                </td>

                <td>

                    <button
                        type="button"
                        class="product-action-btn"
                        data-action="edit"
                        data-id="${Number(product.id)}"
                        title="Edit Product">

                        <i class="bi bi-pencil"></i>

                    </button>

                    <button
                        type="button"
                        class="product-action-btn"
                        data-action="delete"
                        data-id="${Number(product.id)}"
                        title="Delete Product">

                        <i class="bi bi-trash"></i>

                    </button>

                </td>

            `;

            tableBody.appendChild(row);

        });
    }

    // ==========================================
    // STEP 7: SEARCH EVENTS
    // ==========================================

    if (searchInput) {

        searchInput.addEventListener(
            "input",
            applyFilters
        );
    }

    if (statusFilter) {

        statusFilter.addEventListener(
            "change",
            applyFilters
        );
    }

    if (sortSelect) {

        sortSelect.addEventListener(
            "change",
            applyFilters
        );
    }

    // ==========================================
    // STEP 8: IMAGE PREVIEW
    // ==========================================

    if (productImageInput) {

        productImageInput.addEventListener(
            "change",
            function () {

                const file = this.files[0];

                if (currentImageURL) {

                    URL.revokeObjectURL(currentImageURL);
                    currentImageURL = null;
                }

                if (!file) {
                    return;
                }

                if (!file.type.startsWith("image/")) {

                    alert("Please select a valid image.");

                    this.value = "";

                    return;
                }

                if (file.size > 5 * 1024 * 1024) {

                    alert("Image size must be less than 5 MB.");

                    this.value = "";

                    return;
                }

                if (
                    productImagePreview &&
                    productImagePreviewWrapper
                ) {

                    currentImageURL = URL.createObjectURL(file);

                    productImagePreview.src = currentImageURL;

                    productImagePreviewWrapper.style.display = "block";
                }

            }
        );
    }

    // ==========================================
    // STEP 9: INITIALIZE PRODUCT MODAL
    // ==========================================

    if (
        addProductModalElement &&
        window.bootstrap
    ) {

        addProductModal = new bootstrap.Modal(
            addProductModalElement
        );
    }

    // ==========================================
    // RESET PRODUCT FORM
    // ==========================================

    function resetProductForm() {

        editingProductId = null;

        if (addProductForm) {
            addProductForm.reset();
        }

        clearImagePreview();

        hideProductFormMessage();

        const modalTitle = document.getElementById(
            "addProductModalLabel"
        );

        if (modalTitle) {
            modalTitle.textContent = "Add New Product";
        }

        if (saveProductBtn) {

            saveProductBtn.disabled = false;

            saveProductBtn.innerHTML = `
                <i class="bi bi-plus-lg me-1"></i>
                Save Product
            `;
        }
    }

// ==========================================
// STEP 10: EDIT & DELETE PRODUCT
// ==========================================

if (tableBody) {

    tableBody.addEventListener(
        "click",
        async function (event) {

            const button = event.target.closest(
                "button[data-action]"
            );

            if (!button) return;

            const action = button.dataset.action;
            const productId = button.dataset.id;

            // ==================================
            // EDIT PRODUCT
            // ==================================

            if (action === "edit") {

                await openEditProduct(productId);

                return;
            }


            // ==================================
            // DELETE PRODUCT
            // ==================================

           
// ==================================
// DELETE PRODUCT
// ==================================

if (action === "delete") {

    const product = allProducts.find(
        item => String(item.id) === String(productId)
    );

    if (!product) {
        alert("Product not found.");
        return;
    }

    const confirmed = window.confirm(
        `Are you sure you want to delete "${product.name}"?`
    );

    if (!confirmed) return;

    button.disabled = true;

    const originalHTML = button.innerHTML;

    button.innerHTML = `
        <span class="spinner-border spinner-border-sm"></span>
    `;

    try {

        const response = await CraftoraAuth.apiFetch(
            `/sellers/products/${productId}/`,
            {
                method: "DELETE"
            }
        );

        if (!response.ok) {

            let errorMessage = "Unable to delete product.";

            try {
                const data = await response.json();
                errorMessage = data.detail || errorMessage;
            } catch (error) {}

            // Product is linked to existing customer orders
            if (
                errorMessage.toLowerCase().includes("existing customer orders") ||
                errorMessage.toLowerCase().includes("permanently deleted")
            ) {

                const markOutOfStock = window.confirm(
                    `"${product.name}" is linked to existing customer orders.\n\n` +
                    "It cannot be permanently deleted.\n\n" +
                    "Do you want to mark this product as OUT OF STOCK instead?"
                );

                if (!markOutOfStock) {
                    button.disabled = false;
                    button.innerHTML = originalHTML;
                    return;
                }

                // Mark product as OUT_OF_STOCK
                const updateResponse = await CraftoraAuth.apiFetch(
                    `/sellers/products/${productId}/`,
                    {
                        method: "PATCH",
                        headers: {
                            "Content-Type": "application/json"
                        },
                        body: JSON.stringify({
                            stock: 0,
                            status: "OUT_OF_STOCK"
                        })
                    }
                );

                if (!updateResponse.ok) {

                    let updateError = "Unable to mark product as OUT OF STOCK.";

                    try {
                        const data = await updateResponse.json();
                        updateError = data.detail || updateError;
                    } catch (error) {}

                    throw new Error(updateError);
                }

                const updatedProduct = await updateResponse.json();

                // Update local product data
                allProducts = allProducts.map(item => {
                    if (String(item.id) === String(productId)) {
                        return {
                            ...item,
                            ...updatedProduct,
                            stock: 0,
                            status: "OUT_OF_STOCK"
                        };
                    }

                    return item;
                });

                updateStatistics();
                applyFilters();

                alert(
                    "Product successfully marked as OUT OF STOCK. Existing customer orders are safe."
                );

                console.log(
                    "Product marked OUT_OF_STOCK:",
                    productId
                );

                return;
            }

            throw new Error(errorMessage);
        }

        // Successfully deleted product
        allProducts = allProducts.filter(
            item => String(item.id) !== String(productId)
        );

        updateStatistics();
        applyFilters();

        console.log(
            "Product deleted successfully:",
            productId
        );

    } catch (error) {

        console.error("Delete Product Error:", error);

        alert(
            error.message ||
            "Something went wrong while deleting product."
        );

    } finally {

        button.disabled = false;
        button.innerHTML = originalHTML;

    }
}


        }
    );

}


    // ==========================================
    // STEP 11: OPEN EDIT PRODUCT
    // ==========================================

    async function openEditProduct(productId) {

        const product = allProducts.find(
            item => String(item.id) === String(productId)
        );

        if (!product) {

            alert("Product not found.");

            return;
        }

        try {

            // Load latest category options

            await loadCategories();

            editingProductId = product.id;

            if (addProductForm) {
                addProductForm.reset();
            }

            clearImagePreview();

            hideProductFormMessage();

            // Change modal title

            const modalTitle = document.getElementById(
                "addProductModalLabel"
            );

            if (modalTitle) {
                modalTitle.textContent = "Edit Product";
            }

            // Product name

            const nameInput = document.getElementById(
                "newProductName"
            );

            if (nameInput) {
                nameInput.value = product.name || "";
            }

            // Category

            const categorySelect = document.getElementById(
                "newProductCategory"
            );

            if (categorySelect) {

                const categoryId =
                    product.category_id ??
                    (
                        typeof product.category === "object"
                            ? product.category?.id
                            : product.category
                    ) ??
                    "";

                categorySelect.value = String(categoryId);
            }

            // Price

            const priceInput = document.getElementById(
                "newProductPrice"
            );

            if (priceInput) {
                priceInput.value = product.price ?? "";
            }

            // Stock

            const stockInput = document.getElementById(
                "newProductStock"
            );

            if (stockInput) {
                stockInput.value = product.stock ?? 0;
            }

            // Status

            const statusInput = document.getElementById(
                "newProductStatus"
            );

            if (statusInput) {
                statusInput.value = product.status || "DRAFT";
            }

            // Description

            const descriptionInput = document.getElementById(
                "newProductDescription"
            );

            if (descriptionInput) {
                descriptionInput.value = product.description || "";
            }

            // Existing image preview

            const imageURL = getImageURL(product);

            if (imageURL) {
                setImagePreview(imageURL);
            } else {
                setImagePreview("");
            }

            // Update button

            if (saveProductBtn) {

                saveProductBtn.disabled = false;

                saveProductBtn.innerHTML = `
                    <i class="bi bi-check-lg me-1"></i>
                    Update Product
                `;
            }

            if (addProductModal) {
                addProductModal.show();
            }

        } catch (error) {

            console.error(
                "Open Edit Product Error:",
                error
            );

            alert(
                error.message || "Unable to open product editor."
            );
        }
    }

    // ==========================================
    // STEP 12: PRODUCT ACTIONS
    // ==========================================

    if (tableBody) {

        tableBody.addEventListener(
            "click",
            async function (event) {

                const button = event.target.closest(
                    "button[data-action]"
                );

                if (!button) return;

                const action = button.dataset.action;
                const productId = button.dataset.id;

                if (action === "edit") {

                    await openEditProduct(productId);

                }

                if (action === "delete") {

                    alert(
                        "Delete functionality will be implemented in the next step."
                    );
                }

            }
        );
    }

    // ==========================================
    // STEP 13: ADD / UPDATE PRODUCT SUBMISSION
    // ==========================================

    if (addProductForm) {

        addProductForm.addEventListener(
            "submit",
            async function (event) {

                event.preventDefault();

                if (!CraftoraAuth.isLoggedIn()) {

                    window.location.replace(
                        "/accounts/login-page/"
                    );

                    return;
                }

                const formData = new FormData(
                    addProductForm
                );

                const price = Number(
                    formData.get("price")
                );

                const stock = Number(
                    formData.get("stock")
                );

                const category = formData.get("category");

                // Validation

                if (!category) {

                    showProductFormMessage(
                        "Please select a product category."
                    );

                    return;
                }

                if (
                    !Number.isFinite(price) ||
                    price <= 0
                ) {

                    showProductFormMessage(
                        "Please enter a valid product price."
                    );

                    return;
                }

                if (
                    !Number.isInteger(stock) ||
                    stock < 0
                ) {

                    showProductFormMessage(
                        "Please enter a valid stock quantity."
                    );

                    return;
                }

                const isEditing = Boolean(editingProductId);

                const apiURL = isEditing
                    ? `/sellers/products/${editingProductId}/`
                    : API_URL;

                const method = isEditing
                    ? "PATCH"
                    : "POST";

                // Button loading state

                if (saveProductBtn) {

                    saveProductBtn.disabled = true;

                    saveProductBtn.innerHTML = `
                        <span class="spinner-border spinner-border-sm me-2"></span>
                        ${isEditing ? "Updating Product..." : "Saving Product..."}
                    `;
                }

                hideProductFormMessage();

                try {

                    const response = await CraftoraAuth.apiFetch(
                        apiURL,
                        {
                            method: method,
                            body: formData
                        }
                    );

                    const data = await response.json();

                    if (!response.ok) {

                        let errorMessage = (
                            data.detail ||
                            "Unable to save product."
                        );

                        if (!data.detail && typeof data === "object") {

                            errorMessage = Object.entries(data)
                                .map(([field, errors]) => {

                                    const message = Array.isArray(errors)
                                        ? errors.join(", ")
                                        : String(errors);

                                    return `${field}: ${message}`;

                                })
                                .join(" | ") || errorMessage;
                        }

                        throw new Error(errorMessage);
                    }

                    // Success message

                    showProductFormMessage(
                        isEditing
                            ? "Product updated successfully!"
                            : "Product added successfully!",
                        "success"
                    );

                    console.log(
                        isEditing
                            ? "Product Updated:"
                            : "Product Created:",
                        data
                    );

                    // Refresh inventory table

                    await loadProducts();

                    // Close modal and reset form

                    setTimeout(function () {

                        if (addProductModal) {
                            addProductModal.hide();
                        }

                        resetProductForm();

                    }, 1000);

                } catch (error) {

                    console.error(
                        "Product Save Error:",
                        error
                    );

                    showProductFormMessage(
                        error.message ||
                        "Something went wrong while saving product."
                    );

                } finally {

                    if (saveProductBtn) {

                        saveProductBtn.disabled = false;

                        saveProductBtn.innerHTML = editingProductId
                            ? `
                                <i class="bi bi-check-lg me-1"></i>
                                Update Product
                              `
                            : `
                                <i class="bi bi-plus-lg me-1"></i>
                                Save Product
                              `;
                    }
                }

            }
        );
    }

    // ==========================================
    // STEP 14: MODAL CLEANUP
    // ==========================================

    if (addProductModalElement) {

        addProductModalElement.addEventListener(
            "hidden.bs.modal",
            function () {

                // Reset only after modal has closed

                resetProductForm();

            }
        );
    }

    console.log(
        "Craftora Seller Products Initialized Successfully!"
    );

});
