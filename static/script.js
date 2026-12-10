document.addEventListener("DOMContentLoaded", function () {
    // 1. Confirm before deleting a student record
    const deleteForms = document.querySelectorAll(".delete-form");
    deleteForms.forEach(function (form) {
        form.addEventListener("submit", function (event) {
            const confirmed = confirm("Are you sure you want to delete this student record?");
            if (!confirmed) {
                event.preventDefault();
            }
        });
    });

    // 2. Check that Password and Confirm Password match on registration form
    const registerForm = document.getElementById("registerForm");
    if (registerForm) {
        registerForm.addEventListener("submit", function (event) {
            const password = document.getElementById("password").value;
            const confirmPassword = document.getElementById("confirm_password").value;
            const errorElement = document.getElementById("passwordMismatchError");

            if (password !== confirmPassword) {
                event.preventDefault();
                errorElement.textContent = "Passwords do not match. Please check and try again.";
            } else {
                errorElement.textContent = "";
            }
        });
    }

    // 3. Auto-hide flash alert messages after 4 seconds
    const alerts = document.querySelectorAll(".alert");
    alerts.forEach(function (alertBox) {
        setTimeout(function () {
            alertBox.style.opacity = "0";
            setTimeout(function () {
                alertBox.remove();
            }, 400);
        }, 4000);
    });
});
