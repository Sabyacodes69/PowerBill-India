
/* =========================================================
   POWERBILL INDIA
   ELECTRICITY BILL CALCULATOR ENGINE

   File: frontend/js/calculator.js

   Version: 1.0.0

   FEATURES
   1. Indian States and UTs
   2. DISCOM selection
   3. Consumer category selection
   4. LT / HT / EHT connection
   5. Meter reading validation
   6. Monthly / Bi-monthly billing
   7. Progressive energy tariff calculation
   8. Time-of-Day adjustment
   9. Power factor input
   10. Custom charges
   11. Electricity duty
   12. Fuel adjustment
   13. Rebate and subsidy
   14. Bill summary
   15. CSV download
   16. Print bill
   17. Reset calculator

   IMPORTANT:
   The included Odisha tariff is illustrative only.
   Do not use it as an official tariff schedule.
========================================================= */

(function () {
    "use strict";

    /* =====================================================
       1. CONFIGURATION
    ===================================================== */

    const CONFIG = {
        currency: "INR",
        currencySymbol: "₹",

        defaultMeterRent: 20,
        defaultAdditionalCharge: 100,
        defaultCustomFixedChargePercent: 5,

        tariffStatus: "DEMO_UNVERIFIED",

        tariffNotice:
            "Demonstration tariff only. Verify the latest official DISCOM tariff before relying on this estimate."
    };


    /* =====================================================
       2. INDIAN STATES AND UNION TERRITORIES
    ===================================================== */

    const LOCATIONS = [
        {
            name: "Andhra Pradesh",
            code: "AP",
            type: "state",
            discoms: [
                "APSPDCL",
                "APEPDCL",
                "APCPDCL"
            ]
        },
        {
            name: "Arunachal Pradesh",
            code: "AR",
            type: "state",
            discoms: ["Department of Power Arunachal Pradesh"]
        },
        {
            name: "Assam",
            code: "AS",
            type: "state",
            discoms: ["APDCL"]
        },
        {
            name: "Bihar",
            code: "BR",
            type: "state",
            discoms: ["NBPDCL", "SBPDCL"]
        },
        {
            name: "Chhattisgarh",
            code: "CG",
            type: "state",
            discoms: ["CSPDCL"]
        },
        {
            name: "Goa",
            code: "GA",
            type: "state",
            discoms: ["Goa Electricity Department"]
        },
        {
            name: "Gujarat",
            code: "GJ",
            type: "state",
            discoms: [
                "UGVCL",
                "DGVCL",
                "MGVCL",
                "PGVCL",
                "Torrent Power"
            ]
        },
        {
            name: "Haryana",
            code: "HR",
            type: "state",
            discoms: ["DHBVN", "UHBVN"]
        },
        {
            name: "Himachal Pradesh",
            code: "HP",
            type: "state",
            discoms: ["HPSEBL"]
        },
        {
            name: "Jharkhand",
            code: "JH",
            type: "state",
            discoms: ["JBVNL"]
        },
        {
            name: "Karnataka",
            code: "KA",
            type: "state",
            discoms: [
                "BESCOM",
                "MESCOM",
                "HESCOM",
                "GESCOM",
                "CESC Mysore"
            ]
        },
        {
            name: "Kerala",
            code: "KL",
            type: "state",
            discoms: ["KSEB"]
        },
        {
            name: "Madhya Pradesh",
            code: "MP",
            type: "state",
            discoms: [
                "MPCZ",
                "MPMKVVCL",
                "MPPKVVCL"
            ]
        },
        {
            name: "Maharashtra",
            code: "MH",
            type: "state",
            discoms: [
                "MSEDCL",
                "BEST",
                "Adani Electricity",
                "Tata Power"
            ]
        },
        {
            name: "Manipur",
            code: "MN",
            type: "state",
            discoms: ["MSPDCL"]
        },
        {
            name: "Meghalaya",
            code: "ML",
            type: "state",
            discoms: ["MePDCL"]
        },
        {
            name: "Mizoram",
            code: "MZ",
            type: "state",
            discoms: ["Power & Electricity Department Mizoram"]
        },
        {
            name: "Nagaland",
            code: "NL",
            type: "state",
            discoms: ["Department of Power Nagaland"]
        },
        {
            name: "Odisha",
            code: "OD",
            type: "state",
            discoms: [
                "TPCODL",
                "TPNODL",
                "TPWODL",
                "TPSODL"
            ]
        },
        {
            name: "Punjab",
            code: "PB",
            type: "state",
            discoms: ["PSPCL"]
        },
        {
            name: "Rajasthan",
            code: "RJ",
            type: "state",
            discoms: [
                "JVVNL",
                "AVVNL",
                "JDVVNL"
            ]
        },
        {
            name: "Sikkim",
            code: "SK",
            type: "state",
            discoms: ["Power Department Sikkim"]
        },
        {
            name: "Tamil Nadu",
            code: "TN",
            type: "state",
            discoms: ["TNPDCL"]
        },
        {
            name: "Telangana",
            code: "TS",
            type: "state",
            discoms: [
                "TGSPDCL",
                "TGNPDCL"
            ]
        },
        {
            name: "Tripura",
            code: "TR",
            type: "state",
            discoms: ["TSECL"]
        },
        {
            name: "Uttar Pradesh",
            code: "UP",
            type: "state",
            discoms: [
                "PVVNL",
                "MVVNL",
                "DVVNL",
                "PUVVNL",
                "KESCO"
            ]
        },
        {
            name: "Uttarakhand",
            code: "UK",
            type: "state",
            discoms: ["UPCL"]
        },
        {
            name: "West Bengal",
            code: "WB",
            type: "state",
            discoms: [
                "WBSEDCL",
                "CESC"
            ]
        },

        // UNION TERRITORIES

        {
            name: "Andaman & Nicobar Islands",
            code: "AN",
            type: "ut",
            discoms: ["Electricity Department Andaman & Nicobar"]
        },
        {
            name: "Chandigarh",
            code: "CH",
            type: "ut",
            discoms: ["Chandigarh Electricity Department"]
        },
        {
            name: "Dadra & Nagar Haveli and Daman & Diu",
            code: "DH",
            type: "ut",
            discoms: ["DNHDD Power Distribution Corporation"]
        },
        {
            name: "Delhi",
            code: "DL",
            type: "ut",
            discoms: [
                "BSES Rajdhani",
                "BSES Yamuna",
                "Tata Power Delhi Distribution"
            ]
        },
        {
            name: "Jammu & Kashmir",
            code: "JK",
            type: "ut",
            discoms: [
                "JPDCL",
                "KPDCL"
            ]
        },
        {
            name: "Ladakh",
            code: "LA",
            type: "ut",
            discoms: ["Power Development Department Ladakh"]
        },
        {
            name: "Lakshadweep",
            code: "LD",
            type: "ut",
            discoms: ["Electricity Department Lakshadweep"]
        },
        {
            name: "Puducherry",
            code: "PY",
            type: "ut",
            discoms: ["Electricity Department Puducherry"]
        }
    ];


    /* =====================================================
       3. CONSUMER CATEGORIES
    ===================================================== */

    const CONSUMER_CATEGORIES = [
        ["DOMESTIC", "Domestic / Residential"],
        ["KUTIR_JYOTI", "Kutir Jyoti / Lifeline"],
        ["COMMERCIAL", "Commercial / General Purpose"],
        ["SMALL_INDUSTRY", "Small Industry"],
        ["MEDIUM_INDUSTRY", "Medium Industry"],
        ["LARGE_INDUSTRY", "Large Industry"],
        ["AGRICULTURE", "Agriculture / Irrigation Pumping"],
        ["ALLIED_AGRICULTURE", "Allied Agriculture / Agro-industrial"],
        ["EV_CHARGING", "EV Charging"],
        ["PUBLIC_LIGHTING", "Public Lighting"],
        ["PUBLIC_WATER", "Public Water Works"],
        ["INSTITUTIONAL", "Institutional / Educational"],
        ["GOVERNMENT", "Government"],
        ["TEMPORARY", "Temporary Supply"],
        ["OTHER", "Other Special Tariff"]
    ];


    /* =====================================================
       4. DEMONSTRATION TARIFF DATA

       NOT OFFICIAL / NOT VERIFIED.

       These figures are sample values previously used
       for the Odisha domestic demonstration.

       Production should retrieve approved tariff data
       from the backend/database, including:
       - DISCOM
       - Consumer category
       - Supply type
       - Billing cycle
       - Effective date
       - Official source
       - Approval status
    ===================================================== */

    const DEMO_TARIFFS = {

        "ODISHA|TPCODL|DOMESTIC|LT|MONTHLY": {
            name: "Odisha Domestic LT - Demonstration",

            currency: "INR",

            effectiveFrom: "2026-04-01",

            verified: false,

            fixedCharge: 0,

            slabs: [
                {
                    from: 0,
                    to: 50,
                    rate: 2.90
                },
                {
                    from: 50,
                    to: 200,
                    rate: 4.70
                },
                {
                    from: 200,
                    to: 400,
                    rate: 5.70
                },
                {
                    from: 400,
                    to: Infinity,
                    rate: 6.10
                }
            ]
        }

    };


    /* =====================================================
       5. DOM ELEMENT HELPERS
    ===================================================== */

    const $ = (selector, parent = document) =>
        parent.querySelector(selector);

    const getElement = id =>
        document.getElementById(id);

    const getValue = id => {
        const element = getElement(id);
        return element ? element.value.trim() : "";
    };

    const getNumber = id => {
        const value = Number(getValue(id));
        return Number.isFinite(value) ? value : 0;
    };

    const setText = (id, value) => {
        const element = getElement(id);

        if (element) {
            element.textContent = value;
        }
    };

    const showElement = (element, show = true) => {
        if (element) {
            element.hidden = !show;
        }
    };


    /* =====================================================
       6. CURRENCY FORMATTER
    ===================================================== */

    function formatCurrency(value) {

        const amount = Number(value);

        if (!Number.isFinite(amount)) {
            return "₹0.00";
        }

        return new Intl.NumberFormat("en-IN", {
            style: "currency",
            currency: "INR",
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        }).format(amount);

    }


    /* =====================================================
       7. NOTIFICATION SYSTEM
    ===================================================== */

    function notify(message, type = "info") {

        if (window.PowerBill?.toast) {
            window.PowerBill.toast(message, type);
            return;
        }

        let container = getElement("calculatorNotifications");

        if (!container) {

            container = document.createElement("div");

            container.id = "calculatorNotifications";

            Object.assign(container.style, {
                position: "fixed",
                top: "20px",
                right: "20px",
                zIndex: "99999",
                maxWidth: "350px"
            });

            document.body.appendChild(container);

        }

        const notification = document.createElement("div");

        notification.textContent = message;

        Object.assign(notification.style, {
            padding: "14px",
            marginBottom: "10px",
            borderRadius: "8px",
            color: "#fff",
            background: "#17283e",
            borderLeft: "4px solid #00d9ff"
        });

        container.appendChild(notification);

        window.setTimeout(() => notification.remove(), 3500);

    }


    /* =====================================================
       8. POPULATE STATE DROPDOWN
    ===================================================== */

    function populateStates() {

        const stateSelect = getElement("state");

        if (!stateSelect) return;

        const currentValue = stateSelect.value;

        stateSelect.innerHTML =
            '<option value="">Select State / UT</option>';

        LOCATIONS.forEach(location => {

            const option = document.createElement("option");

            option.value = location.name.toUpperCase();
            option.textContent = location.name;

            option.dataset.code = location.code;
            option.dataset.type = location.type;

            stateSelect.appendChild(option);

        });

        if (currentValue) {
            stateSelect.value = currentValue;
        }

    }


    /* =====================================================
       9. POPULATE DISCOM DROPDOWN
    ===================================================== */

    function populateDiscoms() {

        const stateSelect = getElement("state");
        const discomSelect = getElement("discom");

        if (!stateSelect || !discomSelect) return;

        const selectedState = stateSelect.value;

        const location = LOCATIONS.find(item =>
            item.name.toUpperCase() === selectedState.toUpperCase()
        );

        const previousValue = discomSelect.value;

        discomSelect.innerHTML =
            '<option value="">Select Electricity Provider</option>';

        if (!location) return;

        location.discoms.forEach(discom => {

            const option = document.createElement("option");

            option.value = discom.toUpperCase();
            option.textContent = discom;

            discomSelect.appendChild(option);

        });

        // These are provider examples, not a verified
        // complete national DISCOM directory.
        if (
            location.discoms.some(item =>
                item.toUpperCase() === previousValue
            )
        ) {
            discomSelect.value = previousValue;
        }

    }


    /* =====================================================
       10. POPULATE CONSUMER CATEGORIES
    ===================================================== */

    function populateConsumerCategories() {

        const select = getElement("consumerCategory");

        if (!select) return;

        const previousValue = select.value;

        select.innerHTML =
            '<option value="">Select Consumer Category</option>';

        CONSUMER_CATEGORIES.forEach(([value, label]) => {

            const option = document.createElement("option");

            option.value = value;
            option.textContent = label;

            select.appendChild(option);

        });

        if (previousValue) {
            select.value = previousValue;
        }

    }


    /* =====================================================
       11. CALCULATE CONSUMPTION
    ===================================================== */

    function calculateConsumption() {

        const previous = getNumber("previousReading");
        const current = getNumber("currentReading");

        const consumptionElement = getElement("consumption");

        if (current < previous) {

            if (consumptionElement) {
                consumptionElement.value = "";
            }

            return null;
        }

        const consumption = current - previous;

        if (consumptionElement) {
            consumptionElement.value = consumption.toFixed(2);
        }

        return consumption;

    }


    /* =====================================================
       12. VALIDATE METER READINGS
    ===================================================== */

    function validateMeterReadings() {

        const previousElement = getElement("previousReading");
        const currentElement = getElement("currentReading");

        if (!previousElement || !currentElement) {
            return {
                valid: false,
                message: "Meter reading fields are missing."
            };
        }

        const previous = Number(previousElement.value);
        const current = Number(currentElement.value);

        if (
            previousElement.value.trim() === "" ||
            currentElement.value.trim() === ""
        ) {
            return {
                valid: false,
                message: "Please enter both meter readings."
            };
        }

        if (
            !Number.isFinite(previous) ||
            !Number.isFinite(current)
        ) {
            return {
                valid: false,
                message: "Please enter valid meter readings."
            };
        }

        if (previous < 0 || current < 0) {
            return {
                valid: false,
                message: "Meter readings cannot be negative."
            };
        }

        if (current < previous) {
            return {
                valid: false,
                message: "Current reading cannot be less than previous reading."
            };
        }

        return {
            valid: true,
            consumption: current - previous
        };

    }


    /* =====================================================
       13. GET SELECTED TARIFF
    ===================================================== */

    function getSelectedTariff() {

        const state = getValue("state").toUpperCase();

        const discom = getValue("discom").toUpperCase();

        const category = getValue("consumerCategory").toUpperCase();

        const connection = getValue("connectionType").toUpperCase();

        const billingCycle =
            (getValue("billingCycle") || "MONTHLY").toUpperCase();

        const key = [
            state,
            discom,
            category,
            connection,
            billingCycle
        ].join("|");

        return DEMO_TARIFFS[key] || null;

    }


    /* =====================================================
       14. PROGRESSIVE SLAB CALCULATION
    ===================================================== */

    function calculateSlabCharge(units, slabs) {

        let energyCharge = 0;
        let remainingUnits = units;
        let previousLimit = 0;

        const breakdown = [];

        for (const slab of slabs) {

            if (remainingUnits <= 0) break;

            const slabWidth = slab.to - slab.from;

            const unitsInSlab = Math.min(
                remainingUnits,
                slabWidth
            );

            if (unitsInSlab <= 0) continue;

            const charge = unitsInSlab * slab.rate;

            energyCharge += charge;

            breakdown.push({
                from: slab.from,
                to: slab.to,
                units: unitsInSlab,
                rate: slab.rate,
                charge: charge
            });

            remainingUnits -= unitsInSlab;

            previousLimit = slab.to;

        }

        return {
            energyCharge,
            breakdown,
            remainingUnits,
            complete: remainingUnits <= 0
        };

    }


    /* =====================================================
       15. READ OPTIONAL CHARGES
    ===================================================== */

    function getOptionalCharges() {

        const customEnabled =
            getElement("enableCustomCharges")?.checked || false;

        const todEnabled =
            getElement("enableTod")?.checked || false;

        const meterRent = customEnabled
            ? getNumber("meterRent")
            : CONFIG.defaultMeterRent;

        const additionalCharge = customEnabled
            ? getNumber("additionalCharge")
            : CONFIG.defaultAdditionalCharge;

        const customFixedPercent = customEnabled
            ? getNumber("customFixedCharge")
            : CONFIG.defaultCustomFixedChargePercent;

        const dutyPercent = getNumber("electricityDuty");

        const fuelPercent = getNumber("fuelAdjustment");

        const rebate = getNumber("rebate");

        const subsidy = getNumber("subsidy");

        const otherCharges = getNumber("otherCharges");

        let todAdjustmentPercent = 0;

        if (todEnabled) {

            todAdjustmentPercent =
                getNumber("todAdjustment");

        }

        return {
            meterRent,
            additionalCharge,
            customFixedPercent,
            dutyPercent,
            fuelPercent,
            rebate,
            subsidy,
            otherCharges,
            todAdjustmentPercent
        };

    }


    /* =====================================================
       16. VALIDATE OPTIONAL CHARGES
    ===================================================== */

    function validateOptionalCharges(charges) {

        const percentageFields = [
            ["Custom fixed charge", charges.customFixedPercent],
            ["Electricity duty", charges.dutyPercent],
            ["Fuel adjustment", charges.fuelPercent]
        ];

        for (const [label, value] of percentageFields) {

            if (value < 0 || value > 100) {
                return `${label} must be between 0% and 100%.`;
            }

        }

        if (
            charges.todAdjustmentPercent < -100 ||
            charges.todAdjustmentPercent > 100
        ) {
            return "Time-of-Day adjustment must be between -100% and 100%.";
        }

        const monetaryFields = [
            ["Meter rent", charges.meterRent],
            ["Additional charge", charges.additionalCharge],
            ["Rebate", charges.rebate],
            ["Subsidy", charges.subsidy],
            ["Other charges", charges.otherCharges]
        ];

        for (const [label, value] of monetaryFields) {

            if (!Number.isFinite(value) || value < 0) {
                return `${label} cannot be negative or invalid.`;
            }

        }

        return null;

    }


    /* =====================================================
       17. CALCULATE COMPLETE BILL
    ===================================================== */

    function calculateBill() {

        const validation = validateMeterReadings();

        if (!validation.valid) {
            notify(validation.message, "warning");
            return null;
        }

        const tariff = getSelectedTariff();

        if (!tariff) {

            notify(
                "No verified tariff is available for this selected combination. Please select a supported demonstration tariff or connect the official tariff database.",
                "warning"
            );

            showTariffNotice(
                "No verified tariff is available for this state, DISCOM, category, connection and billing cycle. No estimated bill has been generated."
            );

            return null;

        }

        if (!tariff.verified) {

            // The demo tariff can be calculated, but must
            // always remain clearly labelled as unverified.
            showTariffNotice(CONFIG.tariffNotice);

        }

        const units = validation.consumption;

        const slabResult = calculateSlabCharge(
            units,
            tariff.slabs
        );

        if (!slabResult.complete) {

            notify(
                "The selected tariff does not cover the complete consumption range.",
                "error"
            );

            return null;

        }

        const charges = getOptionalCharges();

        const chargeError = validateOptionalCharges(charges);

        if (chargeError) {
            notify(chargeError, "warning");
            return null;
        }

        const energyCharge = slabResult.energyCharge;

        const officialFixedCharge = tariff.fixedCharge || 0;

        // User-configurable custom charge:
        // This percentage is applied to energy charge only.
        // It is NOT an official tariff charge.
        const customFixedCharge =
            energyCharge * charges.customFixedPercent / 100;

        // Positive ToD adjustment adds to the energy charge.
        // Negative ToD adjustment reduces it.
        const todAdjustment =
            energyCharge * charges.todAdjustmentPercent / 100;

        const fuelAdjustment =
            energyCharge * charges.fuelPercent / 100;

        const taxableBase =
            energyCharge +
            officialFixedCharge +
            customFixedCharge +
            todAdjustment +
            fuelAdjustment;

        const electricityDuty =
            taxableBase * charges.dutyPercent / 100;

        const grossCharges =
            taxableBase +
            electricityDuty +
            charges.meterRent +
            charges.additionalCharge +
            charges.otherCharges;

        const totalReductions =
            charges.rebate + charges.subsidy;

        const finalAmount = Math.max(
            0,
            grossCharges - totalReductions
        );

        const result = {
            location: getValue("state"),
            discom: getValue("discom"),
            category: getValue("consumerCategory"),
            connection: getValue("connectionType"),
            billingCycle:
                getValue("billingCycle") || "MONTHLY",

            previousReading: getNumber("previousReading"),
            currentReading: getNumber("currentReading"),

            consumption: units,

            tariffName: tariff.name,
            tariffVerified: tariff.verified,
            tariffEffectiveFrom: tariff.effectiveFrom,

            energyCharge,
            slabBreakdown: slabResult.breakdown,

            officialFixedCharge,
            customFixedCharge,

            todAdjustment,
            fuelAdjustment,
            electricityDuty,

            meterRent: charges.meterRent,
            additionalCharge: charges.additionalCharge,
            otherCharges: charges.otherCharges,

            rebate: charges.rebate,
            subsidy: charges.subsidy,

            grossCharges,
            totalReductions,
            finalAmount,

            calculatedAt: new Date().toISOString()
        };

        displayBill(result);

        return result;

    }


    /* =====================================================
       18. DISPLAY TARIFF NOTICE
    ===================================================== */

    function showTariffNotice(message) {

        let notice = getElement("tariffNotice");

        if (!notice) {

            notice = document.createElement("div");

            notice.id = "tariffNotice";
            notice.className = "alert alert-warning";

            const resultContainer = getElement("billResult");

            if (resultContainer?.parentNode) {
                resultContainer.parentNode.insertBefore(
                    notice,
                    resultContainer
                );
            } else {
                document.body.appendChild(notice);
            }

        }

        notice.textContent = message;

        showElement(notice, true);

    }


    /* =====================================================
       19. DISPLAY BILL RESULT
    ===================================================== */

    function displayBill(result) {

        const resultContainer = getElement("billResult");

        if (!resultContainer) {
            notify("Bill result container was not found.", "error");
            return;
        }

        showElement(resultContainer, true);

        resultContainer.classList.remove("active");

        // Reflow restarts the entrance animation.
        void resultContainer.offsetWidth;

        resultContainer.classList.add("active");

        const outputMap = {
            consumption: result.consumption.toFixed(2) + " units",
            energyCharge: formatCurrency(result.energyCharge),
            fixedCharge: formatCurrency(result.officialFixedCharge),
            customFixedCharge: formatCurrency(result.customFixedCharge),
            todAdjustment: formatCurrency(result.todAdjustment),
            fuelAdjustment: formatCurrency(result.fuelAdjustment),
            electricityDuty: formatCurrency(result.electricityDuty),
            meterRent: formatCurrency(result.meterRent),
            additionalCharge: formatCurrency(result.additionalCharge),
            otherCharges: formatCurrency(result.otherCharges),
            rebate: formatCurrency(result.rebate),
            subsidy: formatCurrency(result.subsidy),
            totalAmount: formatCurrency(result.finalAmount),
            finalAmount: formatCurrency(result.finalAmount)
        };

        Object.entries(outputMap).forEach(([id, value]) => {

            const element = getElement(id);

            if (element) {
                element.textContent = value;
            }

        });

        // Optional alternative IDs for existing HTML layouts.
        setText("billConsumption", result.consumption.toFixed(2) + " units");
        setText("billEnergyCharge", formatCurrency(result.energyCharge));
        setText("billTotal", formatCurrency(result.finalAmount));
        setText("estimatedBillAmount", formatCurrency(result.finalAmount));

        setText("resultState", result.location);
        setText("resultDiscom", result.discom);
        setText("resultCategory", result.category);

        setText(
            "tariffStatus",
            result.tariffVerified
                ? "Verified tariff"
                : "Illustrative / Unverified tariff"
        );

        displaySlabBreakdown(result.slabBreakdown);

        displayDetailedBreakdown(result);

        const notice = getElement("tariffNotice");

        if (notice) {
            showElement(notice, true);
        }

        resultContainer.scrollIntoView({
            behavior: "smooth",
            block: "nearest"
        });

        window.PowerBill?.announce?.(
            "Estimated electricity bill calculated: " +
            formatCurrency(result.finalAmount)
        );

        notify(
            "Electricity bill calculated successfully.",
            "success"
        );

    }


    /* =====================================================
       20. DISPLAY SLAB BREAKDOWN
    ===================================================== */

    function displaySlabBreakdown(slabs) {

        const container = getElement("slabBreakdown");

        if (!container) return;

        container.replaceChildren();

        const table = document.createElement("table");

        table.className = "slab-breakdown-table";

        const headers = [
            "Slab",
            "Units",
            "Rate",
            "Charge"
        ];

        const thead = document.createElement("thead");
        const headerRow = document.createElement("tr");

        headers.forEach(header => {

            const th = document.createElement("th");
            th.textContent = header;

            headerRow.appendChild(th);

        });

        thead.appendChild(headerRow);

        const tbody = document.createElement("tbody");

        slabs.forEach(slab => {

            const row = document.createElement("tr");

            const range =
                `${slab.from} - ${slab.to === Infinity ? "Above" : slab.to}`;

            const values = [
                range,
                slab.units.toFixed(2),
                formatCurrency(slab.rate),
                formatCurrency(slab.charge)
            ];

            values.forEach(value => {

                const cell = document.createElement("td");
                cell.textContent = value;

                row.appendChild(cell);

            });

            tbody.appendChild(row);

        });

        table.append(thead, tbody);

        container.appendChild(table);

    }


    /* =====================================================
       21. DISPLAY DETAILED BREAKDOWN
    ===================================================== */

    function displayDetailedBreakdown(result) {

        const container = getElement("detailedBreakdown");

        if (!container) return;

        const rows = [
            ["Energy charges", result.energyCharge],
            ["Official fixed charges", result.officialFixedCharge],
            ["Custom fixed charge (user-defined)", result.customFixedCharge],
            ["ToD adjustment", result.todAdjustment],
            ["Fuel adjustment", result.fuelAdjustment],
            ["Electricity duty", result.electricityDuty],
            ["Meter rent", result.meterRent],
            ["Additional charge", result.additionalCharge],
            ["Other charges", result.otherCharges],
            ["Rebate", -result.rebate],
            ["Subsidy", -result.subsidy],
            ["Estimated total", result.finalAmount]
        ];

        const table = document.createElement("table");

        table.className = "bill-breakdown-table";

        const tbody = document.createElement("tbody");

        rows.forEach(([label, amount]) => {

            const row = document.createElement("tr");

            const labelCell = document.createElement("td");
            const amountCell = document.createElement("td");

            labelCell.textContent = label;
            amountCell.textContent = formatCurrency(amount);

            if (label === "Estimated total") {
                row.classList.add("total-row");
            }

            row.append(labelCell, amountCell);
            tbody.appendChild(row);

        });

        table.appendChild(tbody);

        container.replaceChildren(table);

    }


    /* =====================================================
       22. DOWNLOAD CSV
    ===================================================== */

    function downloadCSV() {

        if (!window.lastPowerBillCalculation) {

            notify(
                "Please calculate the bill before downloading.",
                "warning"
            );

            return;

        }

        const result = window.lastPowerBillCalculation;

        const rows = [
            ["POWERBILL INDIA - ESTIMATED ELECTRICITY BILL"],
            ["Tariff status", result.tariffVerified ? "Verified" : "Illustrative / Unverified"],
            ["State / UT", result.location],
            ["DISCOM", result.discom],
            ["Consumer category", result.category],
            ["Connection type", result.connection],
            ["Billing cycle", result.billingCycle],
            ["Previous reading", result.previousReading],
            ["Current reading", result.currentReading],
            ["Consumption (units)", result.consumption],
            ["Energy charges", result.energyCharge],
            ["Official fixed charge", result.officialFixedCharge],
            ["Custom fixed charge", result.customFixedCharge],
            ["ToD adjustment", result.todAdjustment],
            ["Fuel adjustment", result.fuelAdjustment],
            ["Electricity duty", result.electricityDuty],
            ["Meter rent", result.meterRent],
            ["Additional charge", result.additionalCharge],
            ["Other charges", result.otherCharges],
            ["Rebate", result.rebate],
            ["Subsidy", result.subsidy],
            ["Estimated bill amount", result.finalAmount],
            ["Calculation date", result.calculatedAt],
            ["Notice", CONFIG.tariffNotice]
        ];

        const csv = rows.map(row =>
            row.map(value => {

                const safeValue = String(value ?? "")
                    .replace(/"/g, '""');

                return `"${safeValue}"`;

            }).join(",")
        ).join("\r\n");

        const blob = new Blob(
            ["\uFEFF" + csv],
            { type: "text/csv;charset=utf-8;" }
        );

        const url = URL.createObjectURL(blob);

        const link = document.createElement("a");

        link.href = url;
        link.download = "powerbill-india-estimate.csv";

        document.body.appendChild(link);

        link.click();

        link.remove();

        URL.revokeObjectURL(url);

        notify("Bill report downloaded.", "success");

    }


    /* =====================================================
       23. PRINT BILL
    ===================================================== */

    function printBill() {

        if (!window.lastPowerBillCalculation) {

            notify(
                "Calculate your bill before printing.",
                "warning"
            );

            return;

        }

        window.print();

    }


    /* =====================================================
       24. RESET CALCULATOR
    ===================================================== */

    function resetCalculator() {

        const form = getElement("calculatorForm");

        if (form) {
            form.reset();
        } else {
            const fields = $$(
                "#calculator input, #calculator select, #calculator textarea, " +
                "#calculatorForm input, #calculatorForm select, #calculatorForm textarea"
            );

            fields.forEach(field => {

                if (field.type === "checkbox") {
                    field.checked = false;
                } else {
                    field.value = "";
                }

            });
        }

        populateDiscoms();

        showElement(getElement("billResult"), false);

        const notice = getElement("tariffNotice");

        if (notice) {
            showElement(notice, false);
        }

        const slabBreakdown = getElement("slabBreakdown");
        const detailedBreakdown = getElement("detailedBreakdown");

        slabBreakdown?.replaceChildren();
        detailedBreakdown?.replaceChildren();

        window.lastPowerBillCalculation = null;

        calculateConsumption();

        notify("Calculator has been reset.", "info");

    }


    /* =====================================================
       25. CUSTOM CHARGES TOGGLE
    ===================================================== */

    function initializeCustomCharges() {

        const checkbox = getElement("enableCustomCharges");

        const fields = getElement("customChargeFields");

        if (!checkbox || !fields) return;

        function update() {

            showElement(fields, checkbox.checked);

        }

        checkbox.addEventListener("change", update);

        update();

    }


    /* =====================================================
       26. TIME-OF-DAY TOGGLE
    ===================================================== */

    function initializeTod() {

        const checkbox = getElement("enableTod");

        const fields = getElement("todFields");

        if (!checkbox || !fields) return;

        function update() {

            showElement(fields, checkbox.checked);

        }

        checkbox.addEventListener("change", update);

        update();

    }


    /* =====================================================
       27. LIVE CONSUMPTION PREVIEW
    ===================================================== */

    function initializeMeterReadingEvents() {

        const previous = getElement("previousReading");
        const current = getElement("currentReading");

        if (!previous || !current) return;

        function updateConsumption() {

            const result = validateMeterReadings();

            if (!result.valid) {

                const consumption = getElement("consumption");

                if (consumption) {
                    consumption.value = "";
                }

                return;
            }

            calculateConsumption();

        }

        previous.addEventListener("input", updateConsumption);
        current.addEventListener("input", updateConsumption);

    }


    /* =====================================================
       28. STATE AND DISCOM EVENTS
    ===================================================== */

    function initializeLocationEvents() {

        const stateSelect = getElement("state");

        if (!stateSelect) return;

        stateSelect.addEventListener("change", function () {

            populateDiscoms();

            showElement(getElement("billResult"), false);

        });

        const discomSelect = getElement("discom");

        discomSelect?.addEventListener("change", function () {
            showElement(getElement("billResult"), false);
        });

    }


    /* =====================================================
       29. CONNECTION AND CATEGORY EVENTS
    ===================================================== */

    function initializeTariffSelectionEvents() {

        [
            "consumerCategory",
            "connectionType",
            "billingCycle"
        ].forEach(id => {

            const element = getElement(id);

            element?.addEventListener("change", function () {
                showElement(getElement("billResult"), false);
            });

        });

    }


    /* =====================================================
       30. CALCULATOR BUTTON EVENTS
    ===================================================== */

    function initializeCalculatorButtons() {

        const calculateButton = getElement("calculateBill");

        const resetButton = getElement("resetCalculator");

        const downloadButton = getElement("downloadCSV");

        const printButton = getElement("printBill");

        calculateButton?.addEventListener("click", function (event) {

            event.preventDefault();

            const result = calculateBill();

            if (result) {
                window.lastPowerBillCalculation = result;
            }

        });

        resetButton?.addEventListener("click", function (event) {

            event.preventDefault();

            resetCalculator();

        });

        downloadButton?.addEventListener("click", function (event) {

            event.preventDefault();

            downloadCSV();

        });

        printButton?.addEventListener("click", function (event) {

            event.preventDefault();

            printBill();

        });

    }


    /* =====================================================
       31. OPTIONAL FORM SUBMISSION
    ===================================================== */

    function initializeCalculatorForm() {

        const form = getElement("calculatorForm");

        if (!form) return;

        form.addEventListener("submit", function (event) {

            event.preventDefault();

            const calculateButton = getElement("calculateBill");

            if (calculateButton) {
                calculateButton.click();
            } else {
                const result = calculateBill();

                if (result) {
                    window.lastPowerBillCalculation = result;
                }
            }

        });

    }


    /* =====================================================
       32. INITIALIZE CALCULATOR
    ===================================================== */

    function initializeCalculator() {

        const calculatorExists =
            getElement("state") ||
            getElement("previousReading") ||
            getElement("calculateBill");

        if (!calculatorExists) return;

        populateStates();

        populateDiscoms();

        populateConsumerCategories();

        initializeCustomCharges();

        initializeTod();

        initializeMeterReadingEvents();

        initializeLocationEvents();

        initializeTariffSelectionEvents();

        initializeCalculatorButtons();

        initializeCalculatorForm();

        // Hide results until a calculation is completed.
        showElement(getElement("billResult"), false);

        // Hide any existing tariff warning initially.
        showElement(getElement("tariffNotice"), false);

        console.log("PowerBill India calculator initialized.");

    }


    /* =====================================================
       33. PUBLIC CALCULATOR API
    ===================================================== */

    window.PowerBillCalculator = {

        calculate: calculateBill,

        reset: resetCalculator,

        downloadCSV: downloadCSV,

        print: printBill,

        calculateConsumption: calculateConsumption,

        getSelectedTariff: getSelectedTariff,

        formatCurrency: formatCurrency,

        locations: LOCATIONS,

        categories: CONSUMER_CATEGORIES,

        demoTariffs: DEMO_TARIFFS

    };


    /* =====================================================
       34. START
    ===================================================== */

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initializeCalculator,
            { once: true }
        );

    } else {

        initializeCalculator();

    }

})();
