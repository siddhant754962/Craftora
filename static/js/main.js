/* =================================
   CRAFTORA MAIN JAVASCRIPT
================================= */

document.addEventListener("DOMContentLoaded", function () {

    console.log("Craftora frontend initialized!");

    // Automatically close mobile navbar
    const navLinks = document.querySelectorAll(
        ".craftora-navbar .nav-link"
    );

    const navbarCollapse = document.getElementById(
        "craftoraNavbar"
    );

    if (navbarCollapse) {

        navLinks.forEach(function (link) {

            link.addEventListener("click", function () {

                if (
                    window.innerWidth < 992 &&
                    navbarCollapse.classList.contains("show")
                ) {

                    const collapse = bootstrap.Collapse.getOrCreateInstance(
                        navbarCollapse
                    );

                    collapse.hide();
                }

            });

        });

    }

});