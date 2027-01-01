
const CraftoraAuth = {

    // =====================================
    // TOKEN MANAGEMENT
    // =====================================

    getAccessToken() {
        return sessionStorage.getItem("craftora_access");
    },

    getRefreshToken() {
        return sessionStorage.getItem("craftora_refresh");
    },

    isLoggedIn() {
        return Boolean(this.getAccessToken());
    },

    saveTokens(access, refresh = null) {

        sessionStorage.setItem(
            "craftora_access",
            access
        );

        if (refresh) {
            sessionStorage.setItem(
                "craftora_refresh",
                refresh
            );
        }
    },

    clearTokens() {

        sessionStorage.removeItem("craftora_access");
        sessionStorage.removeItem("craftora_refresh");

    },


    // =====================================
    // REFRESH ACCESS TOKEN
    // =====================================

    async refreshAccessToken() {

        const refresh = this.getRefreshToken();

        if (!refresh) {
            this.clearTokens();
            return false;
        }

        try {

            const response = await fetch(
                "/accounts/token/refresh/",
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        refresh: refresh
                    })
                }
            );

            if (!response.ok) {
                this.clearTokens();
                return false;
            }

            const data = await response.json();

            this.saveTokens(
                data.access,
                data.refresh || refresh
            );

            return true;

        } catch (error) {

            console.error(
                "Token refresh failed:",
                error
            );

            return false;

        }
    },


    // =====================================
    // AUTHENTICATED API REQUEST
    // =====================================

    async apiFetch(url, options = {}) {

        let access = this.getAccessToken();

        if (!access) {
            throw new Error("Please login first.");
        }

        const makeRequest = (token) => {

            const headers = new Headers(
                options.headers || {}
            );

            headers.set(
                "Authorization",
                `Bearer ${token}`
            );

            return fetch(url, {
                ...options,
                headers
            });

        };

        let response = await makeRequest(access);

        // Refresh token when access token expires.
        if (response.status === 401) {

            const refreshed = await this.refreshAccessToken();

            if (!refreshed) {

                this.clearTokens();

                window.location.href =
                    "/accounts/login-page/";

                throw new Error(
                    "Session expired. Please login again."
                );

            }

            access = this.getAccessToken();

            response = await makeRequest(access);

        }

        return response;

    },


    // =====================================
    // LOGOUT
    // =====================================

    async logout() {

        const refresh = this.getRefreshToken();

        try {

            if (this.getAccessToken() && refresh) {

                await this.apiFetch(
                    "/accounts/logout/",
                    {
                        method: "POST",

                        headers: {
                            "Content-Type": "application/json"
                        },

                        body: JSON.stringify({
                            refresh: refresh
                        })
                    }
                );

            }

        } catch (error) {

            console.warn(
                "Logout API could not complete:",
                error
            );

        } finally {

            this.clearTokens();

            window.location.href =
                "/accounts/login-page/";

        }

    }

};


// =====================================
// GLOBAL AUTH OBJECT
// =====================================

window.CraftoraAuth = CraftoraAuth;


// =====================================
// LOGOUT BUTTON EVENT
// =====================================

document.addEventListener(
    "DOMContentLoaded",
    function () {

        const logoutButton =
            document.getElementById("logoutButton");

        if (logoutButton) {

            logoutButton.addEventListener(
                "click",
                function () {

                    CraftoraAuth.logout();

                }
            );

        }

    }
);
