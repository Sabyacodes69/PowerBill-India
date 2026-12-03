
/* =========================================================
   POWERBILL INDIA
   FETCH & PAY JAVASCRIPT

   File: frontend/js/fetch-pay.js

   FEATURES
   1. State and DISCOM selection
   2. Consumer number validation
   3. Mobile and email validation
   4. BBPS bill-fetch API integration
   5. Current outstanding bill display
   6. Due date and bill status
   7. Razorpay Checkout integration
   8. Backend payment verification
   9. Payment receipt display
   10. Receipt printing
   11. Error handling
   12. Loading states

   BACKEND ENDPOINTS EXPECTED

   POST /api/bills/fetch
   POST /api/payments/create-order
   POST /api/payments/verify

   SECURITY:
   - Never expose Razorpay secret keys in frontend.
   - Never trust frontend payment success callbacks alone.
   - Backend must verify payment signatures.
   - Backend must reconcile biller payment status.
========================================================= */

(function () {
    "use strict";

    /* =====================================================
       1. CONFIGURATION
    ===================================================== */

    const CONFIG = {

        apiBaseUrl: "http://localhost:8000",

        endpoints: {
            fetchBill: "/api/bills/fetch",
            createOrder: "/api/payments/create-order",
            verifyPayment: "/api/payments/verify"
        },

        razorpayCheckoutUrl:
            "https://checkout.razorpay.com/v1/checkout.js",

        requestTimeout: 30000,

        minimumConsumerNumberLength: 4,

        maximumConsumerNumberLength: 30,

        currency: "INR"

    };


    /* =====================================================
       2. DOM HELPERS
    ===================================================== */

    const $ = (id) => document.getElementById(id);

    const getValue = (id) => {
        const element = $(id);
        return element ? element.value.trim() : "";
    };

    const setText = (id, value) => {
        const element = $(id);

        if (element) {
            element.textContent = value ?? "";
        }
    };

    const show = (id, visible = true) => {
        const element = $(id);

        if (element) {
            element.hidden = !visible;
        }
    };


    /* =====================================================
       3. STATE MANAGEMENT
    ===================================================== */

    const state = {

        isFetching: false,

        isPaying: false,

        razorpayLoaded: false,

        currentBill: null,

        currentOrder: null,

        lastReceipt: null,

        requestController: null

    };


    /* =====================================================
       4. NOTIFICATIONS
    ===================================================== */

    function notify(message, type = "info") {

        if (window.PowerBill?.toast) {
            window.PowerBill.toast(message, type);
            return;
        }

        alert(message);

    }


    /* =====================================================
       5. CURRENCY FORMATTER
    ===================================================== */

    function formatCurrency(amount) {

        const value = Number(amount);

        if (!Number.isFinite(value)) {
            return "—";
        }

        return new Intl.NumberFormat("en-IN", {
            style: "currency",
            currency: CONFIG.currency,
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        }).format(value);

    }


    /* =====================================================
       6. DATE FORMATTER
    ===================================================== */

    function formatDate(value) {

        if (!value) return "Not available";

        const date = new Date(value);

        if (Number.isNaN(date.getTime())) {
            return String(value);
        }

        return new Intl.DateTimeFormat("en-IN", {
            day: "2-digit",
            month: "short",
            year: "numeric"
        }).format(date);

    }


    /* =====================================================
       7. API REQUEST HELPER
    ===================================================== */

    async function apiRequest(
        endpoint,
        payload,
        options = {}
    ) {

        const controller = new AbortController();

        const timeout = window.setTimeout(
            () => controller.abort(),
            options.timeout || CONFIG.requestTimeout
        );

        try {

            const response = await fetch(
                CONFIG.apiBaseUrl + endpoint,
                {
                    method: options.method || "POST",

                    headers: {
                        "Content-Type": "application/json",
                        "Accept": "application/json"
                    },

                    body: payload
                        ? JSON.stringify(payload)
                        : undefined,

                    signal: controller.signal,

                    credentials: "include"
                }
            );

            const data = await response.json().catch(() => ({}));

            if (!response.ok) {

                const message =
                    data.detail ||
                    data.message ||
                    data.error ||
                    `Server error (${response.status})`;

                throw new Error(message);

            }

            return data;

        } catch (error) {

            if (error.name === "AbortError") {
                throw new Error("Request timed out. Please try again.");
            }

            if (error instanceof TypeError) {
                throw new Error(
                    "Unable to connect to PowerBill India server. Please check your backend connection."
                );
            }

            throw error;

        } finally {

            window.clearTimeout(timeout);

        }

    }


    /* =====================================================
       8. LOAD STATE AND DISCOM OPTIONS

       Reuses the location list from calculator.js if loaded.
    ===================================================== */

    function populateLocations() {

        const stateSelect = $("paymentState");

        const discomSelect = $("paymentDiscom");

        if (!stateSelect || !discomSelect) return;

        const locations =
            window.PowerBillCalculator?.locations || [];

        if (!locations.length) return;

        const previousState = stateSelect.value;

        stateSelect.innerHTML =
            '<option value="">Select State / UT</option>';

        locations.forEach(location => {

            const option = document.createElement("option");

            option.value = location.name.toUpperCase();

            option.textContent = location.name;

            stateSelect.appendChild(option);

        });

        if (previousState) {
            stateSelect.value = previousState;
        }

        populatePaymentDiscoms();

    }


    function populatePaymentDiscoms() {

        const stateSelect = $("paymentState");

        const discomSelect = $("paymentDiscom");

        if (!stateSelect || !discomSelect) return;

        const selectedState = stateSelect.value;

        const locations =
            window.PowerBillCalculator?.locations || [];

        const location = locations.find(item =>
            item.name.toUpperCase() === selectedState.toUpperCase()
        );

        discomSelect.innerHTML =
            '<option value="">Select Electricity Provider</option>';

        if (!location) return;

        location.discoms.forEach(discom => {

            const option = document.createElement("option");

            option.value = discom.toUpperCase();

            option.textContent = discom;

            discomSelect.appendChild(option);

        });

    }


    /* =====================================================
       9. VALIDATE CONSUMER DETAILS
    ===================================================== */

    function validateConsumerDetails() {

        const stateName = getValue("paymentState");

        const discom = getValue("paymentDiscom");

        const consumerNumber = getValue("consumerNumber");

        const mobile = getValue("consumerMobile");

        const email = getValue("consumerEmail");

        if (!stateName) {
            return {
                valid: false,
                message: "Please select your state or Union Territory."
            };
        }

        if (!discom) {
            return {
                valid: false,
                message: "Please select your electricity provider."
            };
        }

        if (
            consumerNumber.length <
            CONFIG.minimumConsumerNumberLength ||
            consumerNumber.length >
            CONFIG.maximumConsumerNumberLength
        ) {
            return {
                valid: false,
                message: "Please enter a valid consumer number."
            };
        }

        // Allow provider-specific alphanumeric identifiers.
        if (!/^[a-zA-Z0-9/-]+$/.test(consumerNumber)) {
            return {
                valid: false,
                message: "Consumer number contains invalid characters."
            };
        }

        if (!/^[6-9]\d{9}$/.test(mobile)) {
            return {
                valid: false,
                message: "Please enter a valid 10-digit Indian mobile number."
            };
        }

        if (
            email &&
            !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)
        ) {
            return {
                valid: false,
                message: "Please enter a valid email address."
            };
        }

        return {
            valid: true,

            details: {
                state: stateName,
                discom: discom,
                consumer_number: consumerNumber,
                mobile: mobile,
                email: email || null
            }
        };

    }


    /* =====================================================
       10. BUTTON LOADING STATE
    ===================================================== */

    function setButtonLoading(button, loading, text) {

        if (!button) return;

        if (loading) {

            if (!button.dataset.originalText) {
                button.dataset.originalText = button.textContent;
            }

            button.disabled = true;

            button.textContent = text || "Please wait...";

            button.setAttribute("aria-busy", "true");

        } else {

            button.disabled = false;

            button.textContent =
                button.dataset.originalText ||
                button.textContent;

            button.removeAttribute("aria-busy");

            delete button.dataset.originalText;

        }

    }


    /* =====================================================
       11. FETCH ELECTRICITY BILL

       Backend must:
       1. Validate the DISCOM and consumer identifier.
       2. Call the authorised BBPS biller integration.
       3. Validate and normalise the bill response.
       4. Return only the current outstanding bill.
       5. Avoid returning historical bill information.
    ===================================================== */

    async function fetchElectricityBill(event) {

        if (event) {
            event.preventDefault();
        }

        if (state.isFetching) return;

        const validation = validateConsumerDetails();

        if (!validation.valid) {

            notify(validation.message, "warning");

            return;

        }

        const button = $("fetchBillButton");

        state.isFetching = true;

        setButtonLoading(
            button,
            true,
            "Fetching current bill..."
        );

        show("fetchStatus", true);

        setText(
            "fetchStatus",
            "Connecting to electricity biller..."
        );

        show("billDetails", false);

        show("billPlaceholder", false);

        try {

            const response = await apiRequest(
                CONFIG.endpoints.fetchBill,
                validation.details
            );

            if (
                response.status !== "success" ||
                !response.bill
            ) {
                throw new Error(
                    response.message ||
                    "No current bill was returned by the electricity provider."
                );
            }

            const bill = normalizeBill(response.bill);

            state.currentBill = bill;

            displayBillDetails(bill);

            show("billDetails", true);

            show("billPlaceholder", false);

            setText(
                "fetchStatus",
                "Current bill details received."
            );

            notify(
                "Current electricity bill fetched successfully.",
                "success"
            );

        } catch (error) {

            state.currentBill = null;

            show("billDetails", false);

            show("billPlaceholder", true);

            setText(
                "fetchStatus",
                error.message || "Unable to fetch current bill."
            );

            notify(
                error.message || "Unable to fetch electricity bill.",
                "error"
            );

        } finally {

            state.isFetching = false;

            setButtonLoading(button, false);

        }

    }


    /* =====================================================
       12. NORMALIZE BILL RESPONSE

       Expected backend response example:

       {
         "status": "success",
         "bill": {
           "consumer_name": "Customer",
           "consumer_number": "123456789",
           "provider": "TPCODL",
           "bill_period": "Current billing period",
           "bill_date": "2026-12-01",
           "due_date": "2026-12-15",
           "bill_status": "UNPAID",
           "amount": 1250.00,
           "currency": "INR",
           "bill_reference": "REFERENCE_ID"
         }
       }
    ===================================================== */

    function normalizeBill(raw) {

        const amount = Number(raw.amount);

        if (!Number.isFinite(amount) || amount < 0) {
            throw new Error("The biller returned an invalid bill amount.");
        }

        const status = String(
            raw.bill_status || raw.status || "UNPAID"
        ).toUpperCase();

        if (status === "PAID") {
            throw new Error(
                "The biller reports that this current bill is already paid."
            );
        }

        return {

            consumerName: raw.consumer_name || "Not provided",

            consumerNumber:
                raw.consumer_number ||
                getValue("consumerNumber"),

            provider:
                raw.provider ||
                getValue("paymentDiscom"),

            billPeriod: raw.bill_period || "Current bill",

            billDate: raw.bill_date || null,

            dueDate: raw.due_date || null,

            status: status,

            amount: amount,

            currency: raw.currency || "INR",

            billReference: raw.bill_reference || null,

            billerTransactionId:
                raw.biller_transaction_id || null,

            fetchedAt: new Date().toISOString()

        };

    }


    /* =====================================================
       13. DISPLAY CURRENT BILL DETAILS
    ===================================================== */

    function displayBillDetails(bill) {

        setText("billConsumerName", bill.consumerName);

        setText("billConsumerNumber", bill.consumerNumber);

        setText("billProvider", bill.provider);

        setText("billPeriod", bill.billPeriod);

        setText("billDate", formatDate(bill.billDate));

        setText("billDueDate", formatDate(bill.dueDate));

        setText("billStatus", bill.status);

        setText("billAmount", formatCurrency(bill.amount));

        const statusElement = $("billStatus");

        if (statusElement) {

            statusElement.classList.remove(
                "paid",
                "unpaid",
                "overdue"
            );

            if (bill.status === "UNPAID") {
                statusElement.classList.add("unpaid");
            }

            if (bill.status === "OVERDUE") {
                statusElement.classList.add("overdue");
            }

        }

        const payButton = $("payBillButton");

        if (payButton) {

            const canPay =
                bill.amount > 0 &&
                ["UNPAID", "OVERDUE"].includes(bill.status);

            payButton.disabled = !canPay;

        }

    }


    /* =====================================================
       14. LOAD RAZORPAY CHECKOUT SCRIPT
    ===================================================== */

    function loadRazorpay() {

        if (window.Razorpay) {
            state.razorpayLoaded = true;
            return Promise.resolve(true);
        }

        if (state.razorpayPromise) {
            return state.razorpayPromise;
        }

        state.razorpayPromise = new Promise((resolve, reject) => {

            const script = document.createElement("script");

            script.src = CONFIG.razorpayCheckoutUrl;

            script.async = true;

            script.onload = function () {

                if (window.Razorpay) {

                    state.razorpayLoaded = true;

                    resolve(true);

                } else {

                    reject(
                        new Error("Razorpay Checkout could not be initialized.")
                    );

                }

            };

            script.onerror = function () {

                reject(
                    new Error("Unable to load Razorpay Checkout.")
                );

            };

            document.head.appendChild(script);

        });

        return state.razorpayPromise;

    }


    /* =====================================================
       15. CREATE PAYMENT ORDER

       Backend must:
       1. Retrieve the bill reference.
       2. Validate the amount against the biller response.
       3. Create a Razorpay order using the secret key.
       4. Return order_id, key_id, amount and currency.
    ===================================================== */

    async function createPaymentOrder(bill) {

        const payload = {

            bill_reference: bill.billReference,

            consumer_number: bill.consumerNumber,

            provider: bill.provider,

            amount: bill.amount,

            currency: bill.currency

        };

        const response = await apiRequest(
            CONFIG.endpoints.createOrder,
            payload
        );

        if (
            !response.order_id ||
            !response.key_id ||
            !Number.isInteger(Number(response.amount))
        ) {
            throw new Error(
                "The payment server returned an invalid order."
            );
        }

        if (response.currency !== "INR") {
            throw new Error("Unsupported payment currency.");
        }

        state.currentOrder = response;

        return response;

    }


    /* =====================================================
       16. START RAZORPAY PAYMENT
    ===================================================== */

    async function initiatePayment(event) {

        if (event) {
            event.preventDefault();
        }

        if (state.isPaying) return;

        if (!state.currentBill) {

            notify(
                "Please fetch your current electricity bill first.",
                "warning"
            );

            return;

        }

        if (
            !["UNPAID", "OVERDUE"].includes(
                state.currentBill.status
            ) ||
            state.currentBill.amount <= 0
        ) {

            notify(
                "This bill is not eligible for payment.",
                "warning"
            );

            return;

        }

        state.isPaying = true;

        const button = $("payBillButton");

        setButtonLoading(
            button,
            true,
            "Preparing secure payment..."
        );

        try {

            await loadRazorpay();

            const order = await createPaymentOrder(
                state.currentBill
            );

            openRazorpayCheckout(order);

        } catch (error) {

            notify(
                error.message || "Unable to initiate payment.",
                "error"
            );

            state.isPaying = false;

            setButtonLoading(button, false);

        }

    }


    /* =====================================================
       17. OPEN RAZORPAY CHECKOUT

       The handler sends the payment response to the
       backend. It does not display success until the
       backend verifies the signature and payment status.
    ===================================================== */

    function openRazorpayCheckout(order) {

        const bill = state.currentBill;

        const options = {

            key: order.key_id,

            amount: Number(order.amount),

            currency: order.currency,

            name: "PowerBill India",

            description: "Electricity bill payment",

            order_id: order.order_id,

            prefill: {
                name: bill.consumerName,
                contact: getValue("consumerMobile"),
                email: getValue("consumerEmail")
            },

            notes: {
                consumer_number: bill.consumerNumber,
                provider: bill.provider
            },

            theme: {
                color: "#00d9ff"
            },

            handler: async function (paymentResponse) {

                await verifyPayment(paymentResponse);

            },

            modal: {

                ondismiss: function () {

                    state.isPaying = false;

                    setButtonLoading(
                        $("payBillButton"),
                        false
                    );

                    notify(
                        "Payment window closed. Payment status has not been confirmed.",
                        "warning"
                    );

                }

            }

        };

        const checkout = new window.Razorpay(options);

        checkout.on("payment.failed", function (response) {

            state.isPaying = false;

            setButtonLoading($("payBillButton"), false);

            const message =
                response.error?.description ||
                "Payment failed. Please check your payment status.";

            notify(message, "error");

        });

        checkout.open();

    }


    /* =====================================================
       18. VERIFY PAYMENT WITH BACKEND

       Required backend responsibilities:
       1. Validate order ID.
       2. Verify Razorpay signature using secret key.
       3. Confirm the payment amount and currency.
       4. Confirm the order belongs to this bill.
       5. Check payment status with Razorpay if needed.
       6. Submit payment to the authorised BBPS biller.
       7. Reconcile the biller's transaction response.
       8. Return the final payment status.

       A successful Razorpay callback alone does not
       prove that the electricity bill has been paid.
    ===================================================== */

    async function verifyPayment(paymentResponse) {

        try {

            const verificationPayload = {

                razorpay_order_id:
                    paymentResponse.razorpay_order_id,

                razorpay_payment_id:
                    paymentResponse.razorpay_payment_id,

                razorpay_signature:
                    paymentResponse.razorpay_signature

            };

            const response = await apiRequest(
                CONFIG.endpoints.verifyPayment,
                verificationPayload
            );

            if (
                response.payment_status !== "SUCCESS" ||
                response.bill_payment_status !== "SUCCESS"
            ) {

                throw new Error(
                    response.message ||
                    "Payment received but bill payment has not been confirmed. Please check the transaction status."
                );

            }

            state.lastReceipt = response.receipt || response;

            displayReceipt(state.lastReceipt);

            // Prevent accidentally paying the same bill again
            // using the already completed bill response.
            state.currentBill.status = "PAID";

            displayBillDetails(state.currentBill);

            show("billDetails", true);

            notify(
                "Electricity bill payment has been verified successfully.",
                "success"
            );

        } catch (error) {

            notify(
                error.message ||
                "Unable to verify payment. Please contact support with your transaction reference.",
                "error"
            );

        } finally {

            state.isPaying = false;

            setButtonLoading(
                $("payBillButton"),
                false
            );

        }

    }


    /* =====================================================
       19. DISPLAY PAYMENT RECEIPT

       Expected receipt fields:
       receipt_number
       transaction_id
       payment_id
       consumer_name
       consumer_number
       provider
       amount
       payment_date
       payment_status
       bill_payment_status
    ===================================================== */

    function displayReceipt(receipt) {

        if (!receipt) return;

        show("paymentReceipt", true);

        show("receiptPanel", true);

        setText(
            "receiptNumber",
            receipt.receipt_number || "Not available"
        );

        setText(
            "receiptTransactionId",
            receipt.transaction_id ||
            receipt.payment_id ||
            "Not available"
        );

        setText(
            "receiptConsumerName",
            receipt.consumer_name ||
            state.currentBill?.consumerName ||
            "Not available"
        );

        setText(
            "receiptConsumerNumber",
            receipt.consumer_number ||
            state.currentBill?.consumerNumber ||
            "Not available"
        );

        setText(
            "receiptProvider",
            receipt.provider ||
            state.currentBill?.provider ||
            "Not available"
        );

        setText(
            "receiptAmount",
            formatCurrency(
                receipt.amount ??
                state.currentBill?.amount
            )
        );

        setText(
            "receiptDate",
            formatDate(
                receipt.payment_date ||
                receipt.created_at ||
                new Date()
            )
        );

        setText(
            "receiptStatus",
            receipt.bill_payment_status ||
            receipt.payment_status ||
            "SUCCESS"
        );

        const receiptPanel =
            $("paymentReceipt") || $("receiptPanel");

        receiptPanel?.scrollIntoView({
            behavior: "smooth",
            block: "center"
        });

    }


    /* =====================================================
       20. PRINT RECEIPT
    ===================================================== */

    function printReceipt() {

        const receipt = $("paymentReceipt") || $("receiptPanel");

        if (!receipt || receipt.hidden) {

            notify(
                "No verified payment receipt is available.",
                "warning"
            );

            return;

        }

        window.print();

    }


    /* =====================================================
       21. REFRESH BILL DETAILS
    ===================================================== */

    function resetBillDisplay() {

        state.currentBill = null;

        state.currentOrder = null;

        show("billDetails", false);

        show("paymentReceipt", false);

        show("receiptPanel", false);

        show("billPlaceholder", true);

        setText("fetchStatus", "");

    }


    /* =====================================================
       22. FORM EVENTS
    ===================================================== */

    function initializeFormEvents() {

        const form = $("fetchBillForm");

        if (form) {

            form.addEventListener(
                "submit",
                fetchElectricityBill
            );

        }

        const fetchButton = $("fetchBillButton");

        if (fetchButton && !form) {

            fetchButton.addEventListener(
                "click",
                fetchElectricityBill
            );

        }

        const payButton = $("payBillButton");

        payButton?.addEventListener(
            "click",
            initiatePayment
        );

        const stateSelect = $("paymentState");

        stateSelect?.addEventListener("change", function () {

            populatePaymentDiscoms();

            resetBillDisplay();

        });

        const discomSelect = $("paymentDiscom");

        discomSelect?.addEventListener("change", resetBillDisplay);

        const consumerNumber = $("consumerNumber");

        consumerNumber?.addEventListener(
            "input",
            resetBillDisplay
        );

        const mobile = $("consumerMobile");

        mobile?.addEventListener(
            "input",
            function () {

                this.value = this.value.replace(/\D/g, "").slice(0, 10);

            }
        );

        const receiptButton = $("printReceiptButton");

        receiptButton?.addEventListener(
            "click",
            printReceipt
        );

        const receiptButtonAlt = $("downloadReceipt");

        receiptButtonAlt?.addEventListener(
            "click",
            printReceipt
        );

    }


    /* =====================================================
       23. INITIALIZE PAGE
    ===================================================== */

    function initializeFetchPay() {

        if (!$("fetchBillForm") && !$("fetchBillButton")) {
            return;
        }

        populateLocations();

        initializeFormEvents();

        show("billDetails", false);

        show("paymentReceipt", false);

        show("receiptPanel", false);

        console.log(
            "PowerBill India Fetch & Pay initialized."
        );

    }


    /* =====================================================
       24. PUBLIC API
    ===================================================== */

    window.PowerBillPayment = {

        fetchBill: fetchElectricityBill,

        initiatePayment: initiatePayment,

        verifyPayment: verifyPayment,

        displayBill: displayBillDetails,

        displayReceipt: displayReceipt,

        reset: resetBillDisplay,

        formatCurrency: formatCurrency

    };


    /* =====================================================
       25. START APPLICATION
    ===================================================== */

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initializeFetchPay,
            { once: true }
        );

    } else {

        initializeFetchPay();

    }

})();
