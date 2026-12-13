document.addEventListener("DOMContentLoaded", () => {
    const searchInput = document.querySelector("#search-input");
    const searchForm = document.querySelector(".search-form");
    const searchButton = document.querySelector(".search-button");

    if (document.body.classList.contains("home-page") && searchInput) {
        searchInput.focus();
    }

    if (searchInput && searchForm) {
        const updateButton = () => {
            if (!searchButton) return;
            searchButton.disabled = searchInput.value.trim() === "";
        };

        updateButton();
        searchInput.addEventListener("input", updateButton);

        searchForm.addEventListener("submit", (event) => {
            if (searchInput.value.trim() === "") {
                event.preventDefault();
            }
        });
    }

    const modelSelect = document.querySelector(".model-select");
    if (modelSelect) {
        modelSelect.addEventListener("change", () => {
            modelSelect.form.submit();
        });
    }
});
