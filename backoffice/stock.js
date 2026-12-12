const pageMessage = document.getElementById("message");
const branchPlaque = document.getElementById("branch");
const branchTitle = document.getElementById("branch-h1");
const stockLines = document.getElementById("stock-lines");
const stockRows = document.getElementById("stock-rows");
const moveStockForm = document.getElementById("move-stock-form");
const addButton = document.getElementById("add-button");
const removeButton = document.getElementById("remove-button");
const catalogList = document.getElementById("catalog-list");
const logoutButton = document.getElementById("logout-button");
const productNameBySku = new Map();
const ARABIC_DIGITS = "٠١٢٣٤٥٦٧٨٩";
const PERSIAN_DIGITS = "۰۱۲۳۴۵۶۷۸۹";

function showMessage(text) {
    pageMessage.textContent = text;
}

function logout() {
    clearLoginToken();
    window.location.href = "login.html";
}

function leavePageWhenNotAllowed(response) {
    if (response.status === 401) {
        logout();
        return true;
    }
    if (response.status === 403) {
        goToPageByRole("common");
        return true;
    }
    return false;
}

async function sendStockRequest(method, path, body) {
    try {
        const response = await sendRequestWithToken(method, path, body);
        if (leavePageWhenNotAllowed(response)) return null;
        let reply = {};
        if (response.status !== 204) {
            reply = await response.json();
        }
        if (!response.ok) {
            showMessage(reply.message);
            return null;
        }
        showMessage("");
        return reply;
    } catch (error) {
        showMessage("The service is not answering. Try again in a moment.");
        return null;
    }
}

async function loadBranchName() {
    const branches = await sendStockRequest("GET", "/api/branches");
    if (branches === null) return;
    const myBranchId = readLoginSession().branchId;
    const myBranch = branches.find((branch) => branch.id === myBranchId);
    if (myBranch === undefined) {
        showMessage("Your branch was not found. Ask the admin.");
        return;
    }
    branchPlaque.textContent = myBranch.name;
    branchTitle.textContent = myBranch.name;
    addButton.textContent = `Add to ${myBranch.name}`;
    document.title = `HBntory - ${myBranch.name}`;
}

async function loadCatalog() {
    const reply = await sendStockRequest("GET", "/api/products?offset=0&limit=100");
    if (reply === null) return;
    const products = reply.results;

    for (const product of products) {
        productNameBySku.set(product.sku, product.name);
    }

    catalogList.replaceChildren();
    for (const product of products.slice(0, 20).sort((a, b) => a.sku.localeCompare(b.sku))) {
        const line = document.createElement("div");

        const skuText = document.createElement("span");
        skuText.className = "sku";
        skuText.textContent = product.sku;

        const nameText = document.createElement("span");
        nameText.className = "product-name";
        nameText.textContent = product.name;

        const priceText = document.createElement("span");
        priceText.className = "price";
        priceText.textContent = product.unit_price.toFixed(2);

        const pickButton = document.createElement("button");
        pickButton.type = "button";
        pickButton.className = "quiet-button";
        pickButton.textContent = "Use";
        pickButton.addEventListener("click", () => {
            moveStockForm.elements.sku.value = product.sku;
        });

        line.append(skuText, nameText, priceText, pickButton);
        catalogList.append(line);
    }
}

function levelOf(units) {
    if (units === 0) return { label: "None left", css: "level-none" };
    if (units <= 3) return { label: "Low", css: "level-low" };
    return { label: "In stock", css: "level-good" };
}

async function loadStock() {
    const stock = await sendStockRequest("GET", "/api/stock");
    if (stock === null) return;

    stockRows.replaceChildren();
    let totalUnits = 0;

    for (const item of stock) {
        totalUnits += item.quantity;

        const skuCell = document.createElement("td");
        skuCell.className = "sku";
        skuCell.textContent = item.product_id;

        const nameCell = document.createElement("td");
        nameCell.textContent = productNameBySku.get(item.product_id) ?? "Not in the catalog";

        const unitsCell = document.createElement("td");
        unitsCell.className = "units";
        unitsCell.textContent = item.quantity;

        const level = levelOf(item.quantity);
        const badge = document.createElement("span");
        badge.className = level.css;
        badge.textContent = level.label;
        const levelCell = document.createElement("td");
        levelCell.append(badge);

        const row = document.createElement("tr");
        row.append(skuCell, nameCell, unitsCell, levelCell);
        stockRows.append(row);
    }

    stockLines.textContent = `${totalUnits} units across ${stock.length} SKUs`;
}

function showEnglishDigits(input) {
    let englishText = "";
    for (const letter of input.value) {
        let digit = ARABIC_DIGITS.indexOf(letter);
        if (digit === -1) digit = PERSIAN_DIGITS.indexOf(letter);
        englishText += digit === -1 ? letter : String(digit);
    }
    if (englishText !== input.value) input.value = englishText;
}

async function moveStock(path) {
    const sku = moveStockForm.elements.sku.value.trim();
    const units = Number(moveStockForm.elements.units.value);
    if (sku === "" || !Number.isInteger(units) || units < 1 || units > 1000000) {
        showMessage("Enter a SKU and a whole number of units between 1 and 1,000,000.");
        return;
    }
    const reply = await sendStockRequest("POST", path, { product_id: sku, quantity: units });
    if (reply === null) return;
    await loadStock();
}

async function startPage() {
    const session = readLoginSession();
    if (session === null || !session.token) {
        window.location.href = "login.html";
        return;
    }
    if (session.role !== "common") {
        goToPageByRole(session.role);
        return;
    }
    await loadBranchName();
    await loadCatalog();
    await loadStock();
}

for (const input of [moveStockForm.elements.sku, moveStockForm.elements.units]) {
    input.addEventListener("input", () => showEnglishDigits(input));
}
addButton.addEventListener("click", () => moveStock("/api/stock/add"));
removeButton.addEventListener("click", () => moveStock("/api/stock/remove"));
logoutButton.addEventListener("click", logout);

startPage();
