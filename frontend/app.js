
const API = "/api";

const rows = document.getElementById("medicine-rows");
const search = document.getElementById("search");
const form = document.getElementById("medicine-form");
const message = document.getElementById("form-message");

let batches = [];

let stockChartInstance = null;
let expiryChartInstance = null;
let quantityChartInstance = null;


// --------------------------------------------------
// DASHBOARD CARD UPDATE
// --------------------------------------------------

function setText(id, value) {
  const element = document.getElementById(id);

  if (element) {
    element.textContent = value ?? 0;
  }
}


// --------------------------------------------------
// EXPIRY DAYS
// --------------------------------------------------

function getDaysLeft(batch) {
  if (batch.days_left !== undefined && batch.days_left !== null) {
    return Number(batch.days_left);
  }

  if (!batch.expiry_date) {
    return null;
  }

  const today = new Date();
  today.setHours(0, 0, 0, 0);

  const expiry = new Date(`${batch.expiry_date}T00:00:00`);

  return Math.floor(
    (expiry - today) / (1000 * 60 * 60 * 24)
  );
}


// --------------------------------------------------
// MEDICINE STATUS
// --------------------------------------------------

function statusFor(batch) {
  const daysLeft = getDaysLeft(batch);
  const quantity = Number(batch.quantity || 0);
  const minimum = Number(batch.minimum_stock ?? 10);

  if (daysLeft !== null && daysLeft < 0) {
    return '<span class="status bad">Expired</span>';
  }

  if (daysLeft !== null && daysLeft <= 30) {
    return '<span class="status warn">Expiring soon</span>';
  }

  if (quantity <= 0) {
    return '<span class="status bad">Out of stock</span>';
  }

  if (quantity <= minimum) {
    return '<span class="status warn">Low stock</span>';
  }

  return '<span class="status">Healthy</span>';
}


// --------------------------------------------------
// HTML SAFETY
// --------------------------------------------------

function escapeHtml(value) {
  return String(value ?? "").replace(
    /[&<>"']/g,
    ch => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#039;"
    }[ch])
  );
}


// --------------------------------------------------
// DATE FORMAT
// --------------------------------------------------

function formatDate(value) {
  if (!value) return "N/A";

  return new Date(`${value}T00:00:00`).toLocaleDateString(
    undefined,
    {
      year: "numeric",
      month: "short",
      day: "numeric"
    }
  );
}


// --------------------------------------------------
// RENDER INVENTORY
// --------------------------------------------------

function render() {
  if (!rows || !search) return;

  const term = search.value.trim().toLowerCase();

  const filtered = batches.filter(batch => {
    const text =
      `${batch.name || ""} ${batch.batch_number || ""} ${batch.pharmacy || ""}`;

    return text.toLowerCase().includes(term);
  });

  setText(
    "batch-count",
    `${filtered.length} batch${filtered.length === 1 ? "" : "es"}`
  );

  if (!filtered.length) {
    rows.innerHTML = `
      <tr>
        <td colspan="5" class="empty">
          No batches found. Add your first medicine batch.
        </td>
      </tr>
    `;
    return;
  }

  rows.innerHTML = filtered.map(batch => {
    const daysLeft = getDaysLeft(batch);

    let expiryText = "Expiry date unavailable";

    if (daysLeft !== null) {
      if (daysLeft < 0) {
        expiryText = `${Math.abs(daysLeft)} days past expiry`;
      } else if (daysLeft === 0) {
        expiryText = "Expires today";
      } else {
        expiryText = `${daysLeft} days left`;
      }
    }

    return `
      <tr>
        <td>
          <strong>${escapeHtml(batch.name)}</strong>
          <small>
            ${escapeHtml(batch.batch_number)}
            · ${escapeHtml(batch.pharmacy || "My Pharmacy")}
          </small>
        </td>

        <td>${escapeHtml(batch.quantity)}</td>

        <td>
          ${formatDate(batch.expiry_date)}
          <small>${expiryText}</small>
        </td>

        <td>${statusFor(batch)}</td>

        <td>
          <button
            class="delete-btn"
            title="Delete batch"
            aria-label="Delete ${escapeHtml(batch.name)}"
            data-delete="${escapeHtml(batch.id)}"
          >×</button>
        </td>
      </tr>
    `;
  }).join("");
}


// --------------------------------------------------
// ANALYTICS CHARTS
// --------------------------------------------------

function renderCharts(medicineBatches) {
  if (typeof Chart === "undefined") {
    console.error(
      "Chart.js did not load. Check your internet connection and script URL."
    );
    return;
  }

  const stockCanvas = document.getElementById("stockChart");
  const expiryCanvas = document.getElementById("expiryChart");
  const quantityCanvas = document.getElementById("quantityChart");

  if (!stockCanvas || !expiryCanvas || !quantityCanvas) {
    console.error("Analytics chart canvas elements are missing.");
    return;
  }

  const data = medicineBatches || [];

  if (stockChartInstance) stockChartInstance.destroy();
  if (expiryChartInstance) expiryChartInstance.destroy();
  if (quantityChartInstance) quantityChartInstance.destroy();


  // STOCK DISTRIBUTION

  let healthy = 0;
  let lowStock = 0;
  let outOfStock = 0;
  let expiredStock = 0;

  data.forEach(batch => {
    const quantity = Number(batch.quantity || 0);
    const minimum = Number(batch.minimum_stock ?? 10);
    const daysLeft = getDaysLeft(batch);

    if (daysLeft !== null && daysLeft < 0) {
      expiredStock++;
    } else if (quantity <= 0) {
      outOfStock++;
    } else if (quantity <= minimum) {
      lowStock++;
    } else {
      healthy++;
    }
  });

  stockChartInstance = new Chart(stockCanvas, {
    type: "doughnut",

    data: {
      labels: [
        "Healthy stock",
        "Low stock",
        "Out of stock",
        "Expired batches"
      ],

      datasets: [{
        data: [
          healthy,
          lowStock,
          outOfStock,
          expiredStock
        ],

        backgroundColor: [
          "#14b8a6",
          "#f59e0b",
          "#ef4444",
          "#7c3aed"
        ],

        borderWidth: 0,
        hoverOffset: 8
      }]
    },

    options: {
      responsive: true,
      maintainAspectRatio: false,

      plugins: {
        legend: {
          position: "bottom"
        }
      }
    }
  });


  // EXPIRY ANALYSIS

  let expired = 0;
  let within7Days = 0;
  let within30Days = 0;
  let safe = 0;

  data.forEach(batch => {
    const days = getDaysLeft(batch);

    if (days === null) return;

    if (days < 0) {
      expired++;
    } else if (days <= 7) {
      within7Days++;
    } else if (days <= 30) {
      within30Days++;
    } else {
      safe++;
    }
  });

  expiryChartInstance = new Chart(expiryCanvas, {
    type: "bar",

    data: {
      labels: [
        "Expired",
        "Within 7 days",
        "Within 30 days",
        "Safe"
      ],

      datasets: [{
        label: "Medicine batches",

        data: [
          expired,
          within7Days,
          within30Days,
          safe
        ],

        backgroundColor: [
          "#ef4444",
          "#f97316",
          "#f59e0b",
          "#14b8a6"
        ],

        borderRadius: 8
      }]
    },

    options: {
      responsive: true,
      maintainAspectRatio: false,

      scales: {
        y: {
          beginAtZero: true,

          ticks: {
            precision: 0
          }
        }
      },

      plugins: {
        legend: {
          display: false
        }
      }
    }
  });


  // MEDICINE QUANTITY

  const medicineTotals = {};

  data.forEach(batch => {
    const name = batch.name || "Unknown medicine";

    medicineTotals[name] =
      (medicineTotals[name] || 0) +
      Number(batch.quantity || 0);
  });

  const topMedicines = Object.entries(medicineTotals)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 10);

  quantityChartInstance = new Chart(quantityCanvas, {
    type: "bar",

    data: {
      labels: topMedicines.map(item => item[0]),

      datasets: [{
        label: "Available units",

        data: topMedicines.map(item => item[1]),

        backgroundColor: "#6366f1",
        borderRadius: 6
      }]
    },

    options: {
      responsive: true,
      maintainAspectRatio: false,

      scales: {
        y: {
          beginAtZero: true,

          ticks: {
            precision: 0
          }
        }
      },

      plugins: {
        legend: {
          display: false
        }
      }
    }
  });
}


// --------------------------------------------------
// STOCK REDISTRIBUTION
// --------------------------------------------------

async function loadRedistribution() {
  const table = document.getElementById("redistribution-rows");
  const message = document.getElementById("redistribution-message");

  if (!table || !message) return;

  message.textContent = "Loading recommendations...";

  table.innerHTML = `
    <tr>
      <td colspan="5" class="empty">
        Loading recommendations...
      </td>
    </tr>
  `;

  try {
    const response = await fetch(`${API}/redistribution`);

    if (!response.ok) {
      throw new Error("Could not load redistribution recommendations.");
    }

    const result = await response.json();

    const recommendations = Array.isArray(result.recommendations)
      ? result.recommendations
      : [];

    setText("redistribution-count", recommendations.length);

    const totalUnits = recommendations.reduce(
      (total, item) =>
        total + Number(item.recommended_quantity || 0),
      0
    );

    setText("redistribution-units", totalUnits);

    if (recommendations.length === 0) {
      message.textContent = "No stock transfer recommendations found.";

      table.innerHTML = `
        <tr>
          <td colspan="5" class="empty">
            No redistribution recommendations available.
          </td>
        </tr>
      `;

      return;
    }

    message.textContent =
      "Stock transfer recommendations are available.";

    table.innerHTML = recommendations.map(item => `
      <tr>
        <td>
          <strong>${escapeHtml(item.medicine || "Medicine")}</strong>
        </td>

        <td>${escapeHtml(item.from_pharmacy || "N/A")}</td>

        <td>${escapeHtml(item.to_pharmacy || "N/A")}</td>

        <td>
          <strong>
            ${escapeHtml(item.recommended_quantity || 0)} units
          </strong>
        </td>

        <td>${escapeHtml(item.reason || "Stock balancing")}</td>
      </tr>
    `).join("");

  } catch (error) {
    console.error("Redistribution loading error:", error);

    message.textContent =
      "Unable to load stock redistribution recommendations.";

    setText("redistribution-count", 0);
    setText("redistribution-units", 0);

    table.innerHTML = `
      <tr>
        <td colspan="5" class="empty">
          Could not connect to the redistribution API.
        </td>
      </tr>
    `;
  }
}


// --------------------------------------------------
// LOAD INVENTORY AND DASHBOARD
// --------------------------------------------------

async function loadData() {
  try {
    rows.innerHTML = `
      <tr>
        <td colspan="5" class="empty">
          Loading inventory...
        </td>
      </tr>
    `;

    const [
      medicineResponse,
      dashboardResponse
    ] = await Promise.all([
      fetch(`${API}/medicines`),
      fetch(`${API}/dashboard`)
    ]);

    if (!medicineResponse.ok) {
      throw new Error("Could not load medicine inventory.");
    }

    if (!dashboardResponse.ok) {
      throw new Error("Could not load dashboard statistics.");
    }

    batches = await medicineResponse.json();

    const stats = await dashboardResponse.json();

    // Main dashboard cards
    setText("total-batches", stats.total_batches ?? 0);
    setText("total-units", stats.total_units ?? 0);
    setText("expiring-soon", stats.expiring_soon ?? 0);
    setText("low-stock", stats.low_stock ?? 0);

    // Expiry intelligence cards
    setText("expired-batches", stats.expired_batches ?? 0);
    setText("expired-units", stats.expired_units ?? 0);
    setText("high-risk-batches", stats.high_risk_batches ?? 0);
    setText("high-risk-units", stats.high_risk_units ?? 0);
    setText("expiring-units", stats.expiring_units ?? 0);

    // Render inventory and charts
    render();
    renderCharts(batches);

    // Load stock redistribution
    await loadRedistribution();

  } catch (error) {
    console.error("MedSupply loading error:", error);

    rows.innerHTML = `
      <tr>
        <td colspan="5" class="empty">
          Cannot load inventory. Check that Flask is running.
        </td>
      </tr>
    `;
  }
}


// --------------------------------------------------
// ADD MEDICINE BATCH
// --------------------------------------------------

form.addEventListener("submit", async event => {
  event.preventDefault();

  message.textContent = "";

  const data = Object.fromEntries(
    new FormData(form).entries()
  );

  data.quantity = Number(data.quantity);
  data.minimum_stock = Number(data.minimum_stock);

  try {
    const response = await fetch(`${API}/medicines`, {
      method: "POST",

      headers: {
        "Content-Type": "application/json"
      },

      body: JSON.stringify(data)
    });

    const result = await response.json();

    if (!response.ok) {
      throw new Error(
        result.error || "Could not save medicine batch."
      );
    }

    form.reset();

    form.elements.minimum_stock.value = 10;
    form.elements.quantity.value = 20;
    form.elements.pharmacy.value = "My Pharmacy";

    message.style.color = "var(--teal)";
    message.textContent = "Medicine batch saved successfully.";

    await loadData();

  } catch (error) {
    console.error("MedSupply save error:", error);

    message.style.color = "var(--red)";
    message.textContent = error.message;
  }
});


// --------------------------------------------------
// DELETE MEDICINE BATCH
// --------------------------------------------------

rows.addEventListener("click", async event => {
  const button = event.target.closest("[data-delete]");

  if (!button) return;

  if (!confirm("Delete this medicine batch?")) {
    return;
  }

  try {
    const response = await fetch(
      `${API}/medicines/${button.dataset.delete}`,
      {
        method: "DELETE"
      }
    );

    if (!response.ok) {
      alert("Could not delete medicine batch.");
      return;
    }

    await loadData();

  } catch (error) {
    console.error("MedSupply delete error:", error);
    alert("Could not connect to the backend.");
  }
});


// --------------------------------------------------
// SEARCH
// --------------------------------------------------

search.addEventListener("input", render);


// --------------------------------------------------
// SHOW ADD MEDICINE FORM
// --------------------------------------------------

document.getElementById("show-form").addEventListener(
  "click",
  () => {
    document.getElementById("form-panel").scrollIntoView({
      behavior: "smooth",
      block: "start"
    });

    form.elements.name.focus();
  }
);


// --------------------------------------------------
// REFRESH REDISTRIBUTION
// --------------------------------------------------

const refreshRedistributionButton =
  document.getElementById("refresh-redistribution");

if (refreshRedistributionButton) {
  refreshRedistributionButton.addEventListener(
    "click",
    loadRedistribution
  );
}


// --------------------------------------------------
// INITIAL LOAD
// --------------------------------------------------

loadData();
