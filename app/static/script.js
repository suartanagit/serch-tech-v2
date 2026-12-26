document.addEventListener("DOMContentLoaded", () => {
    const searchInput = document.querySelector("#search-input");
    const searchForm = document.querySelector(".search-form");
    const searchWrap = document.querySelector(".search-box-wrap");
    const clearBtn = document.querySelector("#clear-search");
    const dropdown = document.querySelector("#suggest-dropdown");
    const modelRadios = document.querySelectorAll('input[name="model"]');
    const queryLinks = document.querySelectorAll("[data-query]");
    const themeToggle = document.querySelector("#theme-toggle");

    // Toggle Light / Dark Mode
    if (themeToggle) {
        themeToggle.addEventListener("click", () => {
            const isDark = document.documentElement.getAttribute("data-theme") === "dark";
            const nextTheme = isDark ? "light" : "dark";
            document.documentElement.setAttribute("data-theme", nextTheme);
            localStorage.setItem("techsearch-theme", nextTheme);
        });
    }

    const getSelectedModel = () => {
        const checked = document.querySelector('input[name="model"]:checked');
        if (checked) return checked.value;
        const hiddenModel = document.querySelector('input[type="hidden"][name="model"]');
        return hiddenModel ? hiddenModel.value : "bm25";
    };

    const syncQuickLinks = () => {
        const model = getSelectedModel();
        queryLinks.forEach((link) => {
            const q = link.getAttribute("data-query");
            if (q) {
                link.href = `/search?q=${encodeURIComponent(q)}&model=${encodeURIComponent(model)}`;
            }
        });
    };

    if (document.body.classList.contains("home-page") && searchInput) {
        searchInput.focus();
    }

    // Shortcut "/" atau Ctrl/Cmd+K untuk langsung fokus ke kolom pencarian
    document.addEventListener("keydown", (event) => {
        if (!searchInput) return;
        const isCmdK = (event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k";
        const isSlash = event.key === "/" && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName);
        if (isCmdK || isSlash) {
            event.preventDefault();
            searchInput.focus();
            searchInput.select();
        }
    });

    if (modelRadios.length > 0) {
        syncQuickLinks();
        modelRadios.forEach((radio) => radio.addEventListener("change", syncQuickLinks));
    }

    if (searchInput && searchForm) {
        searchForm.addEventListener("submit", (event) => {
            if (searchInput.value.trim() === "") {
                event.preventDefault();
                searchInput.focus();
            }
        });
    }

    // ================= Live Search Autocomplete Dropdown =================
    if (searchInput && dropdown && searchWrap) {
        let items = [];
        let activeIndex = -1;
        let debounceTimer = null;
        let lastController = null;

        const updateClearBtn = () => {
            if (!clearBtn) return;
            clearBtn.hidden = searchInput.value.length === 0;
        };

        const closeDropdown = () => {
            dropdown.hidden = true;
            dropdown.innerHTML = "";
            searchWrap.classList.remove("is-open");
            searchInput.setAttribute("aria-expanded", "false");
            items = [];
            activeIndex = -1;
        };

        const setActive = (idx) => {
            const buttons = dropdown.querySelectorAll(".suggest-item");
            buttons.forEach((btn, i) => {
                btn.classList.toggle("is-active", i === idx);
                btn.setAttribute("aria-selected", i === idx ? "true" : "false");
            });
            activeIndex = idx;
        };

        const chooseItem = (item) => {
            const q = item.text.replace(/\.\.\.$/, "").trim();
            searchInput.value = q;
            updateClearBtn();
            closeDropdown();
            const model = getSelectedModel();
            window.location.href = `/search?q=${encodeURIComponent(q)}&model=${encodeURIComponent(model)}`;
        };

        const renderSuggestions = (list) => {
            items = list || [];
            activeIndex = -1;
            if (!items.length) {
                closeDropdown();
                return;
            }

            dropdown.innerHTML = "";
            items.forEach((item, idx) => {
                const btn = document.createElement("button");
                btn.type = "button";
                btn.className = "suggest-item";
                btn.setAttribute("role", "option");
                btn.setAttribute("aria-selected", "false");
                btn.innerHTML = `
                    <svg class="suggest-icon" viewBox="0 0 24 24" aria-hidden="true">
                        <circle cx="11" cy="11" r="6.5"></circle>
                        <path d="M16 16l4.5 4.5"></path>
                    </svg>
                    <span class="suggest-text"></span>
                    <span class="suggest-badge kind-${item.kind}"></span>
                `;
                btn.querySelector(".suggest-text").textContent = item.text;
                btn.querySelector(".suggest-badge").textContent = item.type;

                btn.addEventListener("mouseenter", () => setActive(idx));
                btn.addEventListener("mousedown", (e) => {
                    e.preventDefault();
                    chooseItem(item);
                });
                dropdown.appendChild(btn);
            });

            dropdown.hidden = false;
            searchWrap.classList.add("is-open");
            searchInput.setAttribute("aria-expanded", "true");
        };

        const fetchSuggestions = (q) => {
            if (lastController) lastController.abort();
            lastController = new AbortController();

            fetch(`/api/suggest?q=${encodeURIComponent(q)}`, { signal: lastController.signal })
                .then((res) => (res.ok ? res.json() : { suggestions: [] }))
                .then((data) => renderSuggestions(data.suggestions))
                .catch((err) => {
                    if (err.name !== "AbortError") closeDropdown();
                });
        };

        updateClearBtn();

        searchInput.addEventListener("input", () => {
            updateClearBtn();
            const q = searchInput.value.trim();
            clearTimeout(debounceTimer);
            if (!q) {
                closeDropdown();
                return;
            }
            debounceTimer = setTimeout(() => fetchSuggestions(q), 90);
        });

        searchInput.addEventListener("keydown", (event) => {
            if (dropdown.hidden || !items.length) return;
            if (event.key === "ArrowDown") {
                event.preventDefault();
                setActive((activeIndex + 1) % items.length);
            } else if (event.key === "ArrowUp") {
                event.preventDefault();
                setActive((activeIndex - 1 + items.length) % items.length);
            } else if (event.key === "Enter" && activeIndex >= 0) {
                event.preventDefault();
                chooseItem(items[activeIndex]);
            } else if (event.key === "Escape") {
                closeDropdown();
            }
        });

        if (clearBtn) {
            clearBtn.addEventListener("click", () => {
                searchInput.value = "";
                updateClearBtn();
                closeDropdown();
                searchInput.focus();
            });
        }

        document.addEventListener("click", (event) => {
            if (!searchWrap.contains(event.target)) {
                closeDropdown();
            }
        });
    }
});
