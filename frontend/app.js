
/* =========================================================
   POWERBILL INDIA
   SHARED APPLICATION JAVASCRIPT

   File: frontend/js/app.js

   Responsibilities:
   1. Application initialization
   2. Mobile navigation
   3. Active navigation links
   4. Tab switching
   5. Toast notifications
   6. Loading indicators
   7. Modal management
   8. Form validation helpers
   9. Password visibility
   10. Copy-to-clipboard
   11. Smooth scrolling
   12. Accessibility helpers

   This file does not handle:
   - Electricity tariff calculations
   - BBPS bill fetching
   - Razorpay payment processing
   - Admin database operations
========================================================= */

(function () {
    "use strict";

    /* =====================================================
       1. APPLICATION CONFIGURATION
    ===================================================== */

    const APP_CONFIG = {
        name: "PowerBill India",
        version: "1.0.0",
        currency: "INR",
        currencySymbol: "₹"
    };


    /* =====================================================
       2. DOM HELPERS
    ===================================================== */

    const $ = (selector, parent = document) => {
        return parent.querySelector(selector);
    };

    const $$ = (selector, parent = document) => {
        return Array.from(parent.querySelectorAll(selector));
    };


    /* =====================================================
       3. APPLICATION INITIALIZATION
    ===================================================== */

    function initializeApp() {
        console.log(
            `${APP_CONFIG.name} v${APP_CONFIG.version} initialized.`
        );

        initializeNavigation();
        initializeActiveLinks();
        initializeTabs();
        initializeModals();
        initializeForms();
        initializePasswordToggle();
        initializeCopyButtons();
        initializeSmoothScrolling();
        initializeAccordions();
        initializeScrollToTop();
        initializeCurrentYear();
        initializeTooltips();
    }


    /* =====================================================
       4. MOBILE NAVIGATION
    ===================================================== */

    function initializeNavigation() {

        const menuButton = $("[data-menu-toggle]");
        const navigation = $("[data-mobile-nav]");

        if (!menuButton || !navigation) return;

        function closeMenu() {
            navigation.classList.remove("active");

            menuButton.setAttribute("aria-expanded", "false");

            document.body.classList.remove("menu-open");
        }

        menuButton.addEventListener("click", function () {

            const isOpen = navigation.classList.toggle("active");

            menuButton.setAttribute(
                "aria-expanded",
                String(isOpen)
            );

            document.body.classList.toggle("menu-open", isOpen);
        });

        // Close menu when a navigation link is selected.
        $$("a", navigation).forEach(link => {
            link.addEventListener("click", closeMenu);
        });

        // Close menu when clicking outside.
        document.addEventListener("click", function (event) {

            if (
                navigation.classList.contains("active") &&
                !navigation.contains(event.target) &&
                !menuButton.contains(event.target)
            ) {
                closeMenu();
            }

        });

        // Close menu with Escape.
        document.addEventListener("keydown", function (event) {

            if (event.key === "Escape") {
                closeMenu();
            }

        });

    }


    /* =====================================================
       5. ACTIVE NAVIGATION LINKS
    ===================================================== */

    function initializeActiveLinks() {

        const currentPage = window.location.pathname
            .split("/")
            .pop()
            .toLowerCase();

        const links = $$("[data-page-link]");

        links.forEach(link => {

            const targetPage = (
                link.getAttribute("href") || ""
            )
                .split("/")
                .pop()
                .toLowerCase();

            const isHome =
                currentPage === "" ||
                currentPage === "index.html";

            const isTargetHome =
                targetPage === "" ||
                targetPage === "index.html";

            if (
                targetPage === currentPage ||
                (isHome && isTargetHome)
            ) {
                link.classList.add("active");
                link.setAttribute("aria-current", "page");
            } else {
                link.classList.remove("active");
                link.removeAttribute("aria-current");
            }

        });

    }


    /* =====================================================
       6. TAB SWITCHING
       
       HTML usage:

       <button data-tab="calculator">Calculator</button>
       <button data-tab="payment">Fetch & Pay</button>

       <section data-tab-panel="calculator">...</section>
       <section data-tab-panel="payment" hidden>...</section>
    ===================================================== */

    function initializeTabs() {

        const tabButtons = $$("[data-tab]");

        if (!tabButtons.length) return;

        tabButtons.forEach(button => {

            button.addEventListener("click", function () {

                const target = button.dataset.tab;

                if (!target) return;

                const container =
                    button.closest("[data-tabs-container]") ||
                    document;

                const buttons = $$(
                    "[data-tab]",
                    container
                );

                const panels = $$(
                    "[data-tab-panel]",
                    container
                );

                buttons.forEach(tab => {

                    const isActive = tab === button;

                    tab.classList.toggle("active", isActive);

                    tab.setAttribute(
                        "aria-selected",
                        String(isActive)
                    );

                });

                panels.forEach(panel => {

                    const isActive =
                        panel.dataset.tabPanel === target;

                    panel.hidden = !isActive;

                    panel.classList.toggle("active", isActive);

                });

            });

        });

    }


    /* =====================================================
       7. TOAST NOTIFICATIONS

       Usage:

       PowerBill.toast("Bill calculated successfully", "success");

       Available types:
       success, error, warning, info
    ===================================================== */

    function showToast(message, type = "info", duration = 3500) {

        const validTypes = [
            "success",
            "error",
            "warning",
            "info"
        ];

        if (!validTypes.includes(type)) {
            type = "info";
        }

        let container = $("#toastContainer");

        if (!container) {

            container = document.createElement("div");

            container.id = "toastContainer";

            container.setAttribute("aria-live", "polite");
            container.setAttribute("aria-atomic", "true");

            Object.assign(container.style, {
                position: "fixed",
                top: "20px",
                right: "20px",
                zIndex: "99999",
                display: "flex",
                flexDirection: "column",
                gap: "10px",
                maxWidth: "min(360px, calc(100vw - 32px))"
            });

            document.body.appendChild(container);
        }

        const toast = document.createElement("div");

        toast.className = `toast toast-${type}`;

        const colors = {
            success: "#00c98d",
            error: "#ff6578",
            warning: "#ffc857",
            info: "#00d9ff"
        };

        Object.assign(toast.style, {
            padding: "14px 18px",
            borderRadius: "10px",
            background: "#13243a",
            color: "#ffffff",
            borderLeft: `4px solid ${colors[type]}`,
            boxShadow: "0 8px 25px rgba(0,0,0,.3)",
            fontSize: "14px",
            lineHeight: "1.5",
            overflowWrap: "anywhere"
        });

        // Treat message as text, not HTML.
        toast.textContent = String(message);

        container.appendChild(toast);

        const removeToast = () => {

            if (!toast.isConnected) return;

            toast.classList.add("hide");

            window.setTimeout(() => {
                toast.remove();
            }, 300);

        };

        const timeout = window.setTimeout(
            removeToast,
            duration
        );

        toast.addEventListener("click", function () {
            window.clearTimeout(timeout);
            removeToast();
        });

    }


    /* =====================================================
       8. LOADING BUTTONS

       Usage:

       const restore = PowerBill.setLoading(button, "Calculating...");
       // After operation:
       restore();
    ===================================================== */

    function setLoading(button, loadingText = "Please wait...") {

        if (!button) return () => {};

        if (button.dataset.loading === "true") {
            return () => {};
        }

        const originalText = button.innerHTML;
        const originalDisabled = button.disabled;

        button.dataset.loading = "true";
        button.disabled = true;

        button.setAttribute("aria-busy", "true");

        button.innerHTML = `
            <span class="loading-dots" aria-hidden="true">
                <span></span>
                <span></span>
                <span></span>
            </span>
            <span>${escapeHTML(loadingText)}</span>
        `;

        return function restoreButton() {

            button.innerHTML = originalText;
            button.disabled = originalDisabled;

            button.removeAttribute("aria-busy");
            delete button.dataset.loading;

        };

    }


    /* =====================================================
       9. HTML ESCAPE HELPER
    ===================================================== */

    function escapeHTML(value) {

        return String(value).replace(/[&<>"']/g, character => {

            const entities = {
                "&": "&amp;",
                "<": "&lt;",
                ">": "&gt;",
                '"': "&quot;",
                "'": "&#39;"
            };

            return entities[character];

        });

    }


    /* =====================================================
       10. MODAL MANAGEMENT

       HTML usage:

       <button data-modal-open="exampleModal">Open</button>

       <div id="exampleModal" class="modal-overlay" hidden>
           <div class="modal-content">
               <button data-modal-close>Close</button>
           </div>
       </div>
    ===================================================== */

    function initializeModals() {

        $$("[data-modal-open]").forEach(button => {

            button.addEventListener("click", function () {

                const modalId = button.dataset.modalOpen;
                const modal = document.getElementById(modalId);

                if (!modal) return;

                modal.hidden = false;
                modal.classList.add("active");

                document.body.classList.add("modal-open");

                const focusable = $(
                    "button, input, select, textarea, a[href]",
                    modal
                );

                if (focusable) {
                    focusable.focus();
                }

            });

        });

        $$("[data-modal-close]").forEach(button => {

            button.addEventListener("click", function () {

                const modal = button.closest(".modal-overlay");

                if (modal) {
                    closeModal(modal);
                }

            });

        });

        $$(".modal-overlay").forEach(modal => {

            modal.addEventListener("click", function (event) {

                if (event.target === modal) {
                    closeModal(modal);
                }

            });

        });

        document.addEventListener("keydown", function (event) {

            if (event.key !== "Escape") return;

            const activeModal = $(".modal-overlay.active");

            if (activeModal) {
                closeModal(activeModal);
            }

        });

    }


    function closeModal(modal) {

        modal.classList.remove("active");
        modal.hidden = true;

        if (!$(".modal-overlay.active")) {
            document.body.classList.remove("modal-open");
        }

    }


    /* =====================================================
       11. FORM VALIDATION

       Only forms marked data-validate are processed.

       HTML usage:

       <form data-validate>
           <input type="email" required>
           <button type="submit">Submit</button>
       </form>

       This checks browser validation. It does not submit
       information to a server.
    ===================================================== */

    function initializeForms() {

        $$("form[data-validate]").forEach(form => {

            form.addEventListener("submit", function (event) {

                if (!form.checkValidity()) {

                    event.preventDefault();
                    event.stopPropagation();

                    const invalidField = $(
                        ":invalid",
                        form
                    );

                    if (invalidField) {
                        invalidField.focus();
                    }

                    showToast(
                        "Please check the required fields.",
                        "warning"
                    );

                }

                form.classList.add("was-validated");

            });

        });

    }


    /* =====================================================
       12. PASSWORD VISIBILITY TOGGLE

       HTML usage:

       <input id="userPassword" type="password">

       <button type="button"
               data-password-toggle="userPassword">
           Show
       </button>
    ===================================================== */

    function initializePasswordToggle() {

        $$("[data-password-toggle]").forEach(button => {

            button.addEventListener("click", function () {

                const inputId = button.dataset.passwordToggle;

                const input = document.getElementById(inputId);

                if (!input) return;

                const isPassword = input.type === "password";

                input.type = isPassword ? "text" : "password";

                button.textContent = isPassword ? "Hide" : "Show";

                button.setAttribute(
                    "aria-label",
                    isPassword ? "Hide password" : "Show password"
                );

            });

        });

    }


    /* =====================================================
       13. COPY TO CLIPBOARD

       HTML usage:

       <button data-copy-text="consumer-number">
           Copy Consumer Number
       </button>

       <input id="consumer-number" value="123456789">
    ===================================================== */

    function initializeCopyButtons() {

        $$("[data-copy-text]").forEach(button => {

            button.addEventListener("click", async function () {

                const targetId = button.dataset.copyText;

                const target = document.getElementById(targetId);

                if (!target) {
                    showToast("Text to copy was not found.", "error");
                    return;
                }

                const text = (
                    target.value !== undefined
                        ? target.value
                        : target.textContent
                ).trim();

                if (!text) {
                    showToast("There is nothing to copy.", "warning");
                    return;
                }

                try {

                    if (navigator.clipboard && window.isSecureContext) {

                        await navigator.clipboard.writeText(text);

                    } else {

                        const temporary = document.createElement("textarea");

                        temporary.value = text;
                        temporary.style.position = "fixed";
                        temporary.style.opacity = "0";

                        document.body.appendChild(temporary);

                        temporary.select();

                        const copied = document.execCommand("copy");

                        temporary.remove();

                        if (!copied) {
                            throw new Error("Copy failed");
                        }

                    }

                    showToast("Copied successfully.", "success");

                } catch (error) {

                    showToast(
                        "Unable to copy. Please copy manually.",
                        "error"
                    );

                }

            });

        });

    }


    /* =====================================================
       14. SMOOTH SCROLLING
    ===================================================== */

    function initializeSmoothScrolling() {

        $$('a[href^="#"]').forEach(link => {

            link.addEventListener("click", function (event) {

                const targetId = link.getAttribute("href");

                if (!targetId || targetId === "#") return;

                const target = $(targetId);

                if (!target) return;

                event.preventDefault();

                target.scrollIntoView({
                    behavior: "smooth",
                    block: "start"
                });

            });

        });

    }


    /* =====================================================
       15. ACCORDION

       HTML usage:

       <button data-accordion="faq1">Question</button>
       <div id="faq1" hidden>Answer</div>
    ===================================================== */

    function initializeAccordions() {

        $$("[data-accordion]").forEach(button => {

            button.addEventListener("click", function () {

                const targetId = button.dataset.accordion;

                const panel = document.getElementById(targetId);

                if (!panel) return;

                const isOpen = !panel.hidden;

                panel.hidden = isOpen;

                button.setAttribute(
                    "aria-expanded",
                    String(!isOpen)
                );

                button.classList.toggle("active", !isOpen);

            });

        });

    }


    /* =====================================================
       16. SCROLL TO TOP
    ===================================================== */

    function initializeScrollToTop() {

        const button = $("[data-scroll-top]");

        if (!button) return;

        button.addEventListener("click", function () {

            window.scrollTo({
                top: 0,
                behavior: "smooth"
            });

        });

        function updateVisibility() {

            button.classList.toggle(
                "visible",
                window.scrollY > 350
            );

        }

        window.addEventListener(
            "scroll",
            updateVisibility,
            { passive: true }
        );

        updateVisibility();

    }


    /* =====================================================
       17. CURRENT YEAR
    ===================================================== */

    function initializeCurrentYear() {

        $$("[data-current-year]").forEach(element => {
            element.textContent = new Date().getFullYear();
        });

    }


    /* =====================================================
       18. TOOLTIP INITIALIZATION
       
       Uses the native title attribute as a fallback.
    ===================================================== */

    function initializeTooltips() {

        $$("[data-tooltip]").forEach(element => {

            if (!element.hasAttribute("title")) {

                element.setAttribute(
                    "title",
                    element.dataset.tooltip
                );

            }

        });

    }


    /* =====================================================
       19. CURRENCY FORMATTER
       
       Usage:
       PowerBill.formatCurrency(1250);
       Output: ₹1,250.00
    ===================================================== */

    function formatCurrency(amount) {

        const value = Number(amount);

        if (!Number.isFinite(value)) {
            return "—";
        }

        return new Intl.NumberFormat("en-IN", {
            style: "currency",
            currency: APP_CONFIG.currency,
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        }).format(value);

    }


    /* =====================================================
       20. NUMBER FORMATTER
    ===================================================== */

    function formatNumber(number, decimals = 2) {

        const value = Number(number);

        if (!Number.isFinite(value)) {
            return "—";
        }

        return new Intl.NumberFormat("en-IN", {
            minimumFractionDigits: 0,
            maximumFractionDigits: decimals
        }).format(value);

    }


    /* =====================================================
       21. SAFE INPUT HELPERS
    ===================================================== */

    function getInputValue(id) {

        const element = document.getElementById(id);

        if (!element) return "";

        return element.value.trim();

    }


    function getNumericValue(id) {

        const value = Number(getInputValue(id));

        return Number.isFinite(value) ? value : 0;

    }


    /* =====================================================
       22. DATE FORMATTER
    ===================================================== */

    function formatDate(dateValue) {

        const date = new Date(dateValue);

        if (Number.isNaN(date.getTime())) {
            return "Invalid date";
        }

        return new Intl.DateTimeFormat("en-IN", {
            day: "2-digit",
            month: "short",
            year: "numeric"
        }).format(date);

    }


    /* =====================================================
       23. ACCESSIBILITY HELPERS
    ===================================================== */

    function announce(message) {

        let region = $("#appAnnouncement");

        if (!region) {

            region = document.createElement("div");

            region.id = "appAnnouncement";
            region.setAttribute("role", "status");
            region.setAttribute("aria-live", "polite");

            Object.assign(region.style, {
                position: "absolute",
                width: "1px",
                height: "1px",
                padding: "0",
                margin: "-1px",
                overflow: "hidden",
                clip: "rect(0, 0, 0, 0)",
                whiteSpace: "nowrap",
                border: "0"
            });

            document.body.appendChild(region);
        }

        region.textContent = "";

        window.requestAnimationFrame(() => {
            region.textContent = String(message);
        });

    }


    /* =====================================================
       24. EXPOSE PUBLIC FUNCTIONS

       Other JavaScript files can use:

       PowerBill.toast()
       PowerBill.setLoading()
       PowerBill.formatCurrency()
       PowerBill.formatDate()
       PowerBill.getInputValue()
       PowerBill.getNumericValue()
       PowerBill.announce()
    ===================================================== */

    window.PowerBill = {

        config: APP_CONFIG,

        toast: showToast,

        setLoading: setLoading,

        formatCurrency: formatCurrency,

        formatNumber: formatNumber,

        formatDate: formatDate,

        getInputValue: getInputValue,

        getNumericValue: getNumericValue,

        escapeHTML: escapeHTML,

        announce: announce,

        closeModal: closeModal

    };


    /* =====================================================
       25. START APPLICATION
    ===================================================== */

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initializeApp,
            { once: true }
        );

    } else {

        initializeApp();

    }

})();
