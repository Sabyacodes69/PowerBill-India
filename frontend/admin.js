
/* =========================================================
   POWERBILL INDIA - ADMIN DASHBOARD
   File: frontend/js/admin.js

   MODULES
   1. Admin dashboard navigation
   2. Dashboard statistics
   3. State and DISCOM management
   4. Tariff management
   5. Consumer category management
   6. BBPS and Razorpay integration settings
   7. System configuration
   8. Search and filtering
   9. Demo data management
  10. Admin logout

   IMPORTANT:
   This is a frontend demo controller.
   Production authentication, database persistence,
   RBAC and secret management must be implemented
   on the backend.
========================================================= */

(function () {
    "use strict";

    /* =====================================================
       1. CONFIGURATION
    ===================================================== */

    const CONFIG = {
        apiBaseUrl: "http://localhost:8000",

        endpoints: {
            dashboard: "/api/admin/dashboard",
            discoms: "/api/admin/discoms",
            tariffs: "/api/admin/tariffs",
            categories: "/api/admin/categories",
            paymentSettings: "/api/admin/payment-settings",
            systemSettings: "/api/admin/system-settings",
            logout: "/api/auth/logout"
        },

        demoMode: true
    };


    /* =====================================================
       2. DOM HELPERS
    ===================================================== */

    const $ = id => document.getElementById(id);

    const setText = (id, value) => {
        const element = $(id);

        if (element) {
            element.textContent = value ?? "";
        }
    };

    const getValue = id => {
        const element = $(id);

        return element ? element.value.trim() : "";
    };

    const show = (id, visible = true) => {
        const element = $(id);

        if (element) {
            element.hidden = !visible;
        }
    };


    /* =====================================================
       3. DEMO DATABASE

       Replace this section with API calls when
       connecting the FastAPI backend.

       These records are illustrative, not a complete
       or verified national DISCOM/tariff database.
    ===================================================== */

    const demoDatabase = {

        discoms: [
            {
                id: 1,
                state: "ODISHA",
                name: "TPCODL",
                type: "Distribution",
                status: "Active"
            },
            {
                id: 2,
                state: "ODISHA",
                name: "TPNODL",
                type: "Distribution",
                status: "Active"
            },
            {
                id: 3,
                state: "ODISHA",
                name: "TPWODL",
                type: "Distribution",
                status: "Active"
            },
            {
                id: 4,
                state: "ODISHA",
                name: "TPSODL",
                type: "Distribution",
                status: "Active"
            }
        ],

        tariffs: [
            {
                id: 1,
                state: "ODISHA",
                discom: "TPCODL",
                category: "DOMESTIC",
                connection: "LT",
                billingCycle: "Monthly",
                effectiveFrom: "2026-04-01",
                effectiveTo: "",
                source: "Unverified demo seed",
                approval: "Draft",
                fixedCharge: 0,
                duty: 0,
                slabs: "0-50:2.90,51-200:4.70,201-400:5.70,401+:6.10"
            }
        ],

        categories: [
            "Domestic / Residential",
            "Kutir Jyoti / Lifeline",
            "Commercial / General Purpose",
            "Small Industry",
            "Medium Industry",
            "Large Industry",
            "Agriculture / Irrigation",
            "Allied Agriculture",
            "EV Charging",
            "Public Lighting",
            "Public Water Works",
            "Institutional / Educational",
            "Government",
            "Temporary Supply",
            "Other Special Tariff"
        ],

        paymentSettings: {
            gateway: "Razorpay",
            environment: "Test"
        },

        systemSettings: {
            meterRent: 20,
            additionalCharge: 100,
            customFixedPercentage: 5,
            defaultCurrency: "INR",
            defaultLanguage: "English"
        }

    };


    /* =====================================================
       4. APPLICATION STATE
    ===================================================== */

    const state = {

        currentSection: "dashboard",

        discomSearch: "",

        tariffSearch: "",

        nextDiscomId: 5,

        nextTariffId: 2

    };


    /* =====================================================
       5. NOTIFICATION SYSTEM
    ===================================================== */

    function showMessage(message, type = "success") {

        const container = $("adminMessage");

        if (!container) {
            alert(message);
            return;
        }

        container.textContent = message;

        container.className = `admin-message ${type}`;

        container.hidden = false;

        window.setTimeout(() => {
            container.hidden = true;
        }, 4000);

    }


    /* =====================================================
       6. API HELPER
    ===================================================== */

    async function apiRequest(endpoint, method = "GET", data = null) {

        const response = await fetch(
            CONFIG.apiBaseUrl + endpoint,
            {
                method,

                headers: {
                    "Content-Type": "application/json",
                    "Accept": "application/json"
                },

                credentials: "include",

                body: data ? JSON.stringify(data) : undefined
            }
        );

        const result = await response.json().catch(() => ({}));

        if (!response.ok) {

            throw new Error(
                result.detail ||
                result.message ||
                "Server request failed."
            );

        }

        return result;

    }


    /* =====================================================
       7. NAVIGATION CONFIGURATION
    ===================================================== */

    const sections = [
        "dashboard",
        "discoms",
        "tariffs",
        "categories",
        "integrations",
        "payment-settings",
        "system-settings"
    ];


    function navigateToSection(sectionName) {

        if (!sections.includes(sectionName)) {
            return;
        }

        state.currentSection = sectionName;

        sections.forEach(section => {

            const panel = $(`${section}Section`);

            const nav = $(`${section}Nav`);

            if (panel) {
                panel.hidden = section !== sectionName;
            }

            if (nav) {

                nav.classList.toggle(
                    "active",
                    section === sectionName
                );

                if (section === sectionName) {
                    nav.setAttribute("aria-current", "page");
                } else {
                    nav.removeAttribute("aria-current");
                }

            }

        });

        const title = sectionName
            .split("-")
            .map(word => word.charAt(0).toUpperCase() + word.slice(1))
            .join(" ");

        setText("adminPageTitle", title);

    }


    function initializeNavigation() {

        sections.forEach(section => {

            const button = $(`${section}Nav`);

            button?.addEventListener("click", function () {
                navigateToSection(section);
            });

        });

        navigateToSection("dashboard");

    }


    /* =====================================================
       8. DASHBOARD STATISTICS
    ===================================================== */

    function updateDashboardStats() {

        setText(
            "totalDiscoms",
            demoDatabase.discoms.length
        );

        setText(
            "totalTariffs",
            demoDatabase.tariffs.length
        );

        setText(
            "totalCategories",
            demoDatabase.categories.length
        );

        setText(
            "activeDiscoms",
            demoDatabase.discoms.filter(
                item => item.status === "Active"
            ).length
        );

        setText(
            "pendingTariffs",
            demoDatabase.tariffs.filter(
                item => item.approval === "Draft" ||
                        item.approval === "Pending"
            ).length
        );

    }


    /* =====================================================
       9. DISCOM MANAGEMENT
    ===================================================== */

    function renderDiscomTable() {

        const tbody = $("discomTableBody");

        if (!tbody) return;

        tbody.innerHTML = "";

        const filtered = demoDatabase.discoms.filter(item => {

            const search = state.discomSearch.toLowerCase();

            return (
                item.name.toLowerCase().includes(search) ||
                item.state.toLowerCase().includes(search)
            );

        });

        if (!filtered.length) {

            const row = tbody.insertRow();

            const cell = row.insertCell();

            cell.colSpan = 5;

            cell.textContent = "No DISCOM records found.";

            return;

        }

        filtered.forEach(discom => {

            const row = tbody.insertRow();

            const values = [
                discom.id,
                discom.state,
                discom.name,
                discom.type,
                discom.status
            ];

            values.forEach(value => {

                const cell = row.insertCell();

                cell.textContent = value;

            });

            const actionCell = row.insertCell();

            const editButton = document.createElement("button");

            editButton.type = "button";

            editButton.textContent = "Edit";

            editButton.className = "btn btn-secondary";

            editButton.addEventListener("click", () => {
                editDiscom(discom.id);
            });

            actionCell.appendChild(editButton);

        });

        updateDashboardStats();

    }


    function saveDiscom(event) {

        event.preventDefault();

        const stateName = getValue("newDiscomState");

        const name = getValue("newDiscomName");

        const type = getValue("newDiscomType");

        const status = getValue("newDiscomStatus") || "Active";

        if (!stateName || !name || !type) {

            showMessage(
                "Please complete all required DISCOM fields.",
                "error"
            );

            return;

        }

        const duplicate = demoDatabase.discoms.some(item =>
            item.state === stateName.toUpperCase() &&
            item.name.toLowerCase() === name.toLowerCase()
        );

        if (duplicate) {

            showMessage(
                "This DISCOM already exists for the selected state.",
                "error"
            );

            return;

        }

        const record = {

            id: state.nextDiscomId++,

            state: stateName.toUpperCase(),

            name: name.toUpperCase(),

            type,

            status

        };

        demoDatabase.discoms.push(record);

        $("discomForm")?.reset();

        show("discomFormCard", false);

        renderDiscomTable();

        updateTariffDiscomOptions();

        showMessage("DISCOM added successfully in demo mode.");

    }


    function editDiscom(id) {

        const discom = demoDatabase.discoms.find(
            item => item.id === id
        );

        if (!discom) return;

        const newName = prompt(
            "Update DISCOM name:",
            discom.name
        );

        if (newName === null) return;

        if (!newName.trim()) {

            showMessage(
                "DISCOM name cannot be empty.",
                "error"
            );

            return;

        }

        discom.name = newName.trim().toUpperCase();

        renderDiscomTable();

        updateTariffDiscomOptions();

        showMessage("DISCOM updated in demo mode.");

    }


    /* =====================================================
       10. TARIFF MANAGEMENT
    ===================================================== */

    function updateTariffDiscomOptions() {

        const select = $("tariffDiscom");

        if (!select) return;

        const previous = select.value;

        select.innerHTML =
            '<option value="">Select DISCOM</option>';

        demoDatabase.discoms.forEach(discom => {

            const option = document.createElement("option");

            option.value = discom.name;

            option.textContent =
                `${discom.name} (${discom.state})`;

            select.appendChild(option);

        });

        if (previous) {
            select.value = previous;
        }

    }


    function parseTariffSlabs(value) {

        if (!value.trim()) {
            return [];
        }

        const parts = value.split(",");

        const slabs = [];

        for (const part of parts) {

            const [range, rateText] = part.split(":");

            if (!range || rateText === undefined) {
                throw new Error(
                    "Invalid slab format. Use 0-50:2.90,51-200:4.70"
                );
            }

            const rate = Number(rateText);

            if (!Number.isFinite(rate) || rate < 0) {
                throw new Error("Invalid tariff rate.");
            }

            let min;

            let max;

            if (range.includes("+")) {

                min = Number(range.replace("+", ""));

                max = null;

            } else {

                const values = range.split("-");

                if (values.length !== 2) {
                    throw new Error("Invalid slab range.");
                }

                min = Number(values[0]);

                max = Number(values[1]);

            }

            if (
                !Number.isFinite(min) ||
                min < 0 ||
                (max !== null &&
                    (!Number.isFinite(max) || max < min))
            ) {
                throw new Error("Invalid slab boundaries.");
            }

            slabs.push({
                min,
                max,
                rate
            });

        }

        slabs.sort((a, b) => a.min - b.min);

        for (let i = 0; i < slabs.length - 1; i++) {

            if (
                slabs[i].max === null ||
                slabs[i].max >= slabs[i + 1].min
            ) {
                throw new Error(
                    "Tariff slabs must not overlap."
                );
            }

            if (
                slabs[i].max + 1 !== slabs[i + 1].min
            ) {
                throw new Error(
                    "Tariff slabs must cover consecutive units without gaps."
                );
            }

        }

        return slabs;

    }


    function renderTariffTable() {

        const tbody = $("tariffTableBody");

        if (!tbody) return;

        tbody.innerHTML = "";

        demoDatabase.tariffs.forEach(tariff => {

            const row = tbody.insertRow();

            const values = [
                tariff.state,
                tariff.discom,
                tariff.category,
                tariff.connection,
                tariff.effectiveFrom,
                tariff.approval,
                tariff.source
            ];

            values.forEach(value => {

                const cell = row.insertCell();

                cell.textContent = value || "—";

            });

        });

        updateDashboardStats();

    }


    function saveTariff(event) {

        event.preventDefault();

        try {

            const tariff = {

                id: state.nextTariffId++,

                state: getValue("tariffState").toUpperCase(),

                discom: getValue("tariffDiscom").toUpperCase(),

                category: getValue("tariffCategory").toUpperCase(),

                connection: getValue("tariffConnection").toUpperCase(),

                billingCycle: getValue("tariffBillingCycle"),

                effectiveFrom: getValue("tariffEffectiveFrom"),

                effectiveTo: getValue("tariffEffectiveTo"),

                source: getValue("tariffSource"),

                approval: getValue("tariffApproval") || "Draft",

                fixedCharge: Number(
                    getValue("tariffFixedCharge") || 0
                ),

                duty: Number(
                    getValue("tariffDuty") || 0
                ),

                slabs: getValue("tariffSlabs")

            };

            if (
                !tariff.state ||
                !tariff.discom ||
                !tariff.category ||
                !tariff.connection ||
                !tariff.effectiveFrom ||
                !tariff.source ||
                !tariff.slabs
            ) {

                showMessage(
                    "Please complete all required tariff fields.",
                    "error"
                );

                return;

            }

            if (
                !Number.isFinite(tariff.fixedCharge) ||
                tariff.fixedCharge < 0 ||
                !Number.isFinite(tariff.duty) ||
                tariff.duty < 0
            ) {

                showMessage(
                    "Fixed charge and duty must be valid non-negative numbers.",
                    "error"
                );

                return;

            }

            if (
                tariff.effectiveTo &&
                tariff.effectiveTo < tariff.effectiveFrom
            ) {

                showMessage(
                    "Tariff expiry date cannot be earlier than its effective date.",
                    "error"
                );

                return;

            }

            parseTariffSlabs(tariff.slabs);

            if (tariff.approval === "Approved") {

                showMessage(
                    "Demo tariff cannot be approved for production. Approval must be performed by an authorised administrator after official source verification.",
                    "warning"
                );

                tariff.approval = "Pending";

            }

            demoDatabase.tariffs.push(tariff);

            $("tariffForm")?.reset();

            show("tariffFormCard", false);

            renderTariffTable();

            showMessage(
                "Tariff saved as a demo record. It is not an official verified tariff."
            );

        } catch (error) {

            showMessage(error.message, "error");

        }

    }


    /* =====================================================
       11. CONSUMER CATEGORY MANAGEMENT
    ===================================================== */

    function renderCategories() {

        const tbody = $("categoryTableBody");

        if (!tbody) return;

        tbody.innerHTML = "";

        demoDatabase.categories.forEach((category, index) => {

            const row = tbody.insertRow();

            const numberCell = row.insertCell();

            numberCell.textContent = index + 1;

            const nameCell = row.insertCell();

            nameCell.textContent = category;

            const statusCell = row.insertCell();

            statusCell.textContent = "Enabled";

        });

        updateDashboardStats();

    }


    /* =====================================================
       12. PAYMENT GATEWAY SETTINGS
    ===================================================== */

    function loadPaymentSettings() {

        const gateway = $("paymentGateway");

        const environment = $("paymentEnvironment");

        if (gateway) {
            gateway.value =
                demoDatabase.paymentSettings.gateway;
        }

        if (environment) {
            environment.value =
                demoDatabase.paymentSettings.environment;
        }

    }


    function savePaymentSettings() {

        const gateway = getValue("paymentGateway");

        const environment = getValue("paymentEnvironment");

        if (!gateway || !environment) {

            showMessage(
                "Please select a payment gateway and environment.",
                "error"
            );

            return;

        }

        demoDatabase.paymentSettings = {
            gateway,
            environment
        };

        showMessage(
            "Payment settings updated in demo mode. Backend configuration is still required.",
            "warning"
        );

    }


    /* =====================================================
       13. SYSTEM SETTINGS
    ===================================================== */

    function loadSystemSettings() {

        const settings = demoDatabase.systemSettings;

        if ($("meterRent")) {
            $("meterRent").value = settings.meterRent;
        }

        if ($("additionalCharge")) {
            $("additionalCharge").value =
                settings.additionalCharge;
        }

        if ($("customFixedPercentage")) {
            $("customFixedPercentage").value =
                settings.customFixedPercentage;
        }

        if ($("defaultCurrency")) {
            $("defaultCurrency").value =
                settings.defaultCurrency;
        }

        if ($("defaultLanguage")) {
            $("defaultLanguage").value =
                settings.defaultLanguage;
        }

    }


    function saveSystemSettings() {

        const meterRent = Number(getValue("meterRent"));

        const additionalCharge =
            Number(getValue("additionalCharge"));

        const customFixedPercentage =
            Number(getValue("customFixedPercentage"));

        const currency = getValue("defaultCurrency");

        const language = getValue("defaultLanguage");

        if (
            !Number.isFinite(meterRent) ||
            meterRent < 0 ||
            !Number.isFinite(additionalCharge) ||
            additionalCharge < 0 ||
            !Number.isFinite(customFixedPercentage) ||
            customFixedPercentage < 0 ||
            customFixedPercentage > 100
        ) {

            showMessage(
                "Please enter valid charge values. Custom percentage must be between 0 and 100.",
                "error"
            );

            return;

        }

        demoDatabase.systemSettings = {

            meterRent,

            additionalCharge,

            customFixedPercentage,

            defaultCurrency: currency || "INR",

            defaultLanguage: language || "English"

        };

        showMessage(
            "System settings saved in demo mode. These are configurable application defaults, not official DISCOM charges."
        );

    }


    /* =====================================================
       14. INTEGRATION STATUS
    ===================================================== */

    function renderIntegrationStatus() {

        const integrations = [
            {
                id: "bbpsStatus",
                name: "BBPS",
                message: "Requires authorised BBPS provider integration."
            },
            {
                id: "razorpayStatus",
                name: "Razorpay",
                message: "Requires backend API credentials and webhook setup."
            }
        ];

        integrations.forEach(item => {

            const element = $(item.id);

            if (!element) return;

            element.textContent = "Not configured";

            element.title = item.message;

            element.classList.remove("connected", "success");

            element.classList.add("disconnected");

        });

    }


    /* =====================================================
       15. FORM VISIBILITY
    ===================================================== */

    function toggleForm(formId, visible) {

        const form = $(formId);

        if (form) {
            form.hidden = !visible;
        }

    }


    /* =====================================================
       16. EVENT LISTENERS
    ===================================================== */

    function initializeDiscomEvents() {

        $("discomForm")?.addEventListener(
            "submit",
            saveDiscom
        );

        $("showDiscomForm")?.addEventListener(
            "click",
            () => toggleForm("discomFormCard", true)
        );

        $("cancelDiscomForm")?.addEventListener(
            "click",
            () => toggleForm("discomFormCard", false)
        );

        $("discomSearch")?.addEventListener(
            "input",
            function () {

                state.discomSearch = this.value;

                renderDiscomTable();

            }
        );

    }


    function initializeTariffEvents() {

        $("tariffForm")?.addEventListener(
            "submit",
            saveTariff
        );

        $("showTariffForm")?.addEventListener(
            "click",
            () => toggleForm("tariffFormCard", true)
        );

        $("cancelTariffForm")?.addEventListener(
            "click",
            () => toggleForm("tariffFormCard", false)
        );

    }


    function initializeSettingsEvents() {

        $("savePaymentSettings")?.addEventListener(
            "click",
            savePaymentSettings
        );

        $("saveSystemSettings")?.addEventListener(
            "click",
            saveSystemSettings
        );

    }


    /* =====================================================
       17. LOGOUT
    ===================================================== */

    async function logoutAdmin() {

        const confirmed = window.confirm(
            "Are you sure you want to log out?"
        );

        if (!confirmed) return;

        try {

            if (!CONFIG.demoMode) {

                await apiRequest(
                    CONFIG.endpoints.logout,
                    "POST"
                );

            }

            // Do not treat client-side navigation or clearing
            // browser storage as a substitute for server logout.
            window.location.href = "login.html";

        } catch (error) {

            showMessage(
                error.message || "Unable to log out.",
                "error"
            );

        }

    }


    /* =====================================================
       18. INITIALIZE ADMIN DASHBOARD
    ===================================================== */

    function initializeAdminDashboard() {

        if (!$("adminPageTitle") && !$("discomTableBody")) {
            return;
        }

        initializeNavigation();

        initializeDiscomEvents();

        initializeTariffEvents();

        initializeSettingsEvents();

        renderDiscomTable();

        renderTariffTable();

        renderCategories();

        loadPaymentSettings();

        loadSystemSettings();

        renderIntegrationStatus();

        updateDashboardStats();

        updateTariffDiscomOptions();

        $("adminLogoutButton")?.addEventListener(
            "click",
            logoutAdmin
        );

        console.log(
            "PowerBill India Admin Dashboard initialized in demo mode."
        );

    }


    /* =====================================================
       19. PUBLIC ADMIN API
    ===================================================== */

    window.PowerBillAdmin = {

        navigate: navigateToSection,

        refreshDiscoms: renderDiscomTable,

        refreshTariffs: renderTariffTable,

        refreshCategories: renderCategories,

        refreshDashboard: updateDashboardStats,

        getDemoData: () => structuredClone(demoDatabase),

        saveDiscom,

        saveTariff,

        saveSystemSettings,

        savePaymentSettings

    };


    /* =====================================================
       20. START
    ===================================================== */

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initializeAdminDashboard,
            { once: true }
        );

    } else {

        initializeAdminDashboard();

    }

})();
