"use strict";

// Shortcut to find an element by its id
const $ = (id) => document.getElementById(id);

const rupees = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" });

let categories = { income: [], expense: [] };
let categoryChart = null;
let monthlyChart = null;
let installPrompt = null;
let messageTimer = null;
let searchTimer = null;
let historyRequest = 0;

// ---------- Helpers ----------

// Send a request to the backend and return the JSON answer
async function api(url, method = "GET", body = null) {
    const options = { method };

    if (body) {
        options.headers = { "Content-Type": "application/json" };
        options.body = JSON.stringify(body);
    }

    let response;
    try {
        response = await fetch(url, options);
    } catch (error) {
        throw new Error("Cannot reach the server. Check that it is running.");
    }

    if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        let detail = data.detail || "Something went wrong";
        if (Array.isArray(detail)) {
            detail = detail.map((item) => item.msg).join(", ");
        }
        throw new Error(detail);
    }

    return response.json();
}

function showMessage(text, isError = false) {
    const box = $("message");
    box.textContent = text;
    box.classList.toggle("error", isError);
    box.hidden = false;

    clearTimeout(messageTimer);
    messageTimer = setTimeout(() => { box.hidden = true; }, 4000);
}

// Today's date in your own time zone, as YYYY-MM-DD
function today() {
    const now = new Date();
    const month = String(now.getMonth() + 1).padStart(2, "0");
    const day = String(now.getDate()).padStart(2, "0");
    return `${now.getFullYear()}-${month}-${day}`;
}

function formatDate(text) {
    return new Date(`${text}T00:00:00`).toLocaleDateString("en-IN", {
        day: "numeric", month: "short", year: "numeric"
    });
}

function formatMonth(text) {
    return new Date(`${text}-01T00:00:00`).toLocaleDateString("en-IN", {
        month: "short", year: "numeric"
    });
}

// Create an element. textContent keeps user text from running as code.
function createElement(tag, className = "", text = "") {
    const element = document.createElement(tag);
    element.className = className;
    element.textContent = text;
    return element;
}

// Fill a dropdown with a list of options
function fillSelect(select, values, firstLabel = null) {
    select.replaceChildren();
    if (firstLabel) {
        select.add(new Option(firstLabel, ""));
    }
    values.forEach((value) => select.add(new Option(value, value)));
}

// ---------- Navigation ----------

function showView(viewId) {
    document.querySelectorAll(".view").forEach((view) => {
        view.hidden = view.id !== viewId;
    });
    document.querySelectorAll(".nav-btn").forEach((button) => {
        button.classList.toggle("active", button.dataset.view === viewId);
    });
    window.scrollTo(0, 0);
}

// ---------- Transaction lists ----------

function renderList(list, transactions, withActions) {
    list.replaceChildren();

    if (transactions.length === 0) {
        list.append(createElement("li", "empty", "No transactions found"));
        return;
    }

    transactions.forEach((item) => {
        const row = createElement("li");

        const info = createElement("div", "transaction-info");
        info.append(createElement("strong", "", item.category));
        const details = item.description
            ? `${formatDate(item.date)} · ${item.description}`
            : formatDate(item.date);
        info.append(createElement("small", "", details));

        const sign = item.type === "income" ? "+" : "-";
        const amount = createElement(
            "span",
            `transaction-amount ${item.type}`,
            `${sign}${rupees.format(item.amount)}`
        );

        row.append(info, amount);

        if (withActions) {
            const actions = createElement("div", "transaction-actions");

            const editButton = createElement("button", "btn btn-small", "Edit");
            editButton.type = "button";
            editButton.addEventListener("click", () => startEdit(item));

            const deleteButton = createElement("button", "btn btn-small btn-danger", "Delete");
            deleteButton.type = "button";
            deleteButton.addEventListener("click", () => deleteTransaction(item));

            actions.append(editButton, deleteButton);
            row.append(actions);
        }

        list.append(row);
    });
}

// ---------- Dashboard and charts ----------

async function loadDashboard() {
    const [summary, months] = await Promise.all([
        api("/api/dashboard"),
        api("/api/summary/monthly")
    ]);

    $("balance").textContent = rupees.format(summary.balance);
    $("total-income").textContent = rupees.format(summary.total_income);
    $("total-expense").textContent = rupees.format(summary.total_expense);

    renderList($("recent-list"), summary.recent_transactions, false);
    renderMonthlyTable(months);
    drawCharts(summary.expense_by_category, months);
}

function renderMonthlyTable(months) {
    const body = $("monthly-table");
    body.replaceChildren();

    // Show the newest month first
    [...months].reverse().forEach((item) => {
        const row = createElement("tr");
        row.append(
            createElement("td", "", formatMonth(item.month)),
            createElement("td", "", rupees.format(item.income)),
            createElement("td", "", rupees.format(item.expense)),
            createElement("td", "", rupees.format(item.balance))
        );
        body.append(row);
    });
}

function drawCharts(byCategory, months) {
    // Chart.js comes from the internet, so it may be missing when offline
    if (typeof Chart === "undefined") {
        return;
    }

    if (categoryChart) categoryChart.destroy();
    if (monthlyChart) monthlyChart.destroy();

    categoryChart = new Chart($("category-chart"), {
        type: "doughnut",
        data: {
            labels: Object.keys(byCategory),
            datasets: [{
                data: Object.values(byCategory),
                backgroundColor: [
                    "#4f46e5", "#f59e0b", "#10b981", "#ef4444",
                    "#06b6d4", "#ec4899", "#6b7280"
                ]
            }]
        },
        options: {
            maintainAspectRatio: false,
            plugins: { legend: { position: "bottom" } }
        }
    });

    const lastMonths = months.slice(-6);

    monthlyChart = new Chart($("monthly-chart"), {
        type: "bar",
        data: {
            labels: lastMonths.map((item) => formatMonth(item.month)),
            datasets: [
                { label: "Income", data: lastMonths.map((item) => item.income), backgroundColor: "#15803d" },
                { label: "Expenses", data: lastMonths.map((item) => item.expense), backgroundColor: "#dc2626" }
            ]
        },
        options: {
            maintainAspectRatio: false,
            scales: { y: { beginAtZero: true } }
        }
    });
}

// ---------- History, search and filters ----------

async function loadHistory() {
    const requestNumber = ++historyRequest;
    const filters = {
        search: $("search").value.trim(),
        type: $("filter-type").value,
        category: $("filter-category").value,
        date_from: $("date-from").value,
        date_to: $("date-to").value
    };

    // Send only the filters that have a value
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([name, value]) => {
        if (value) params.set(name, value);
    });

    const transactions = await api(`/api/transactions?${params}`);

    // Ignore an old answer if a newer search has started
    if (requestNumber === historyRequest) {
        renderList($("history-list"), transactions, true);
    }
}

function updateFilterCategories() {
    const type = $("filter-type").value;
    const values = type
        ? categories[type]
        : [...new Set([...categories.expense, ...categories.income])];

    fillSelect($("filter-category"), values, "All categories");
}

async function refreshAll() {
    try {
        await Promise.all([loadDashboard(), loadHistory()]);
    } catch (error) {
        showMessage(error.message, true);
    }
}

// ---------- Add, edit and delete ----------

function updateFormCategories() {
    fillSelect($("category"), categories[$("type").value]);
}

function resetForm() {
    $("transaction-form").reset();
    $("transaction-id").value = "";
    $("date").value = today();
    $("form-title").textContent = "Add Transaction";
    $("save-btn").textContent = "Save";
    $("cancel-btn").hidden = true;
    updateFormCategories();
}

function startEdit(item) {
    $("transaction-id").value = item.id;
    $("type").value = item.type;
    updateFormCategories();
    $("amount").value = item.amount;
    $("category").value = item.category;
    $("date").value = item.date;
    $("description").value = item.description;

    $("form-title").textContent = "Edit Transaction";
    $("save-btn").textContent = "Update";
    $("cancel-btn").hidden = false;
    showView("add-view");
}

async function saveTransaction(event) {
    event.preventDefault();   // Stop the page from reloading

    const id = $("transaction-id").value;
    const transaction = {
        type: $("type").value,
        amount: Number($("amount").value),
        category: $("category").value,
        date: $("date").value,
        description: $("description").value.trim()
    };

    $("save-btn").disabled = true;   // Prevents saving twice by double-clicking

    try {
        if (id) {
            await api(`/api/transactions/${id}`, "PUT", transaction);
        } else {
            await api("/api/transactions", "POST", transaction);
        }

        resetForm();
        showView(id ? "history-view" : "dashboard-view");
        showMessage(id ? "Transaction updated" : "Transaction added");
        await refreshAll();
    } catch (error) {
        showMessage(error.message, true);
    } finally {
        $("save-btn").disabled = false;
    }
}

async function deleteTransaction(item) {
    const question = `Delete ${item.category} of ${rupees.format(item.amount)}?`;
    if (!confirm(question)) return;

    try {
        await api(`/api/transactions/${item.id}`, "DELETE");

        // Clear the form if it was editing the deleted item
        if ($("transaction-id").value === String(item.id)) resetForm();

        showMessage("Transaction deleted");
        await refreshAll();
    } catch (error) {
        showMessage(error.message, true);
    }
}

// ---------- Events ----------

function setupEvents() {
    document.querySelectorAll(".nav-btn").forEach((button) => {
        button.addEventListener("click", () => showView(button.dataset.view));
    });

    $("type").addEventListener("change", updateFormCategories);
    $("transaction-form").addEventListener("submit", saveTransaction);

    $("cancel-btn").addEventListener("click", () => {
        resetForm();
        showView("history-view");
    });

    const applyFilters = () => loadHistory().catch((error) => showMessage(error.message, true));

    $("filter-form").addEventListener("submit", (event) => event.preventDefault());

    // Wait until typing pauses before searching
    $("search").addEventListener("input", () => {
        clearTimeout(searchTimer);
        searchTimer = setTimeout(applyFilters, 300);
    });

    $("filter-type").addEventListener("change", () => {
        updateFilterCategories();
        applyFilters();
    });

    ["filter-category", "date-from", "date-to"].forEach((id) => {
        $(id).addEventListener("change", applyFilters);
    });

    $("filter-form").addEventListener("reset", () => {
        // Run after the browser has cleared the fields
        setTimeout(() => {
            updateFilterCategories();
            applyFilters();
        }, 0);
    });

    // PWA install button (shown only when the browser allows installing)
    window.addEventListener("beforeinstallprompt", (event) => {
        event.preventDefault();
        installPrompt = event;
        $("install-btn").hidden = false;
    });

    $("install-btn").addEventListener("click", async () => {
        if (!installPrompt) return;
        installPrompt.prompt();
        await installPrompt.userChoice;
        installPrompt = null;
        $("install-btn").hidden = true;
    });
}

// ---------- Start the app ----------

async function init() {
    setupEvents();
    showView("dashboard-view");

    if ("serviceWorker" in navigator) {
        navigator.serviceWorker.register("/service-worker.js")
            .catch((error) => console.warn("Service worker failed:", error));
    }

    try {
        categories = await api("/api/categories");
        resetForm();
        updateFilterCategories();
        await refreshAll();
    } catch (error) {
        showMessage(error.message, true);
    }
}

init();