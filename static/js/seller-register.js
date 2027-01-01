
document.addEventListener("DOMContentLoaded", function () {

    const form = document.getElementById("sellerRegistrationForm");
    const messageBox = document.getElementById("sellerMessage");
    const submitButton = document.getElementById("sellerSubmitButton");

    if (!form) return;

    function showMessage(message, type) {

        messageBox.textContent = message;
        messageBox.className = "seller-message " + type;

        messageBox.scrollIntoView({
            behavior: "smooth",
            block: "center"
        });
    }

    form.addEventListener("submit", async function (event) {

        event.preventDefault();

        if (!document.getElementById("sellerAgreement").checked) {
            showMessage("Please accept the seller agreement.", "error");
            return;
        }

        if (!window.CraftoraAuth ||
            !CraftoraAuth.isLoggedIn()) {

            showMessage(
                "Please login with your artist account before registering.",
                "error"
            );

            setTimeout(function () {
                window.location.href = "/accounts/login-page/";
            }, 1500);

            return;
        }

        const formData = new FormData(form);

        submitButton.disabled = true;
        submitButton.textContent = "Submitting Application...";

        try {

            const response = await CraftoraAuth.apiFetch(
                "/sellers/register/",
                {
                    method: "POST",
                    body: formData
                }
            );

            const data = await response.json();

            if (!response.ok) {

                const errorMessage =
                    Object.values(data)
                    .flat()
                    .join(" ");

                throw new Error(
                    errorMessage || "Registration failed."
                );
            }

            showMessage(
                "Congratulations! Your seller application has been submitted successfully. Your application is pending admin approval.",
                "success"
            );

            form.reset();

            submitButton.textContent = "Application Submitted";

        } catch (error) {

            console.error("Seller registration error:", error);

            showMessage(
                error.message || "Something went wrong. Please try again.",
                "error"
            );

            submitButton.disabled = false;
            submitButton.textContent = "Submit Seller Application";

        }

    });

});
