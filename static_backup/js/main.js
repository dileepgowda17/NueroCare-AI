/* NeuroCare AI — global interactions: theme, sidebar, toasts, loaders, charts */
(function () {
  "use strict";

  // ---------------------------------------------------------------- dark mode
  const THEME_KEY = "neurocare-theme";
  const root = document.documentElement;
  const saved = localStorage.getItem(THEME_KEY) || "light";
  root.setAttribute("data-theme", saved);

  function syncThemeIcons() {
    const dark = root.getAttribute("data-theme") === "dark";
    document.querySelectorAll("[data-theme-icon]").forEach((el) => {
      el.className = dark ? "fa-solid fa-sun" : "fa-solid fa-moon";
    });
  }

  document.addEventListener("click", (e) => {
    const toggle = e.target.closest("[data-theme-toggle]");
    if (toggle) {
      const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      localStorage.setItem(THEME_KEY, next);
      syncThemeIcons();
      window.dispatchEvent(new Event("neurocare:theme"));
    }

    // -------------------------------------------------------------- sidebar
    if (e.target.closest("[data-sidebar-toggle]")) {
      document.querySelector(".sidebar")?.classList.toggle("open");
      document.querySelector(".sidebar-backdrop")?.classList.toggle("show");
    }
    if (e.target.classList.contains("sidebar-backdrop")) {
      document.querySelector(".sidebar")?.classList.remove("open");
      e.target.classList.remove("show");
    }
  });

  // --------------------------------------------------------- confirm dialogs
  document.addEventListener("submit", (e) => {
    const form = e.target;
    const msg = form.getAttribute("data-confirm");
    if (msg && !window.confirm(msg)) {
      e.preventDefault();
      return;
    }
    if (form.hasAttribute("data-loading")) showLoader();
  });

  // ------------------------------------------------------------- loader
  function showLoader() {
    document.querySelector(".loader-overlay")?.classList.add("show");
  }
  window.NeuroCareLoader = showLoader;

  // ------------------------------------------------------------- toasts
  window.showToast = function (message, variant) {
    const container = document.querySelector(".toast-container");
    if (!container) return;
    const icons = { success: "fa-circle-check", danger: "fa-circle-exclamation",
                    warning: "fa-triangle-exclamation", info: "fa-circle-info" };
    const el = document.createElement("div");
    el.className = "toast align-items-center border-0 card-soft mb-2";
    el.setAttribute("role", "alert");
    el.innerHTML =
      '<div class="d-flex align-items-center p-3 gap-2">' +
      '<span class="pill pill-' + (variant || "info") + '"><i class="fa-solid ' +
      (icons[variant] || icons.info) + '"></i></span>' +
      '<div class="small fw-semibold flex-grow-1">' + message + "</div>" +
      '<button type="button" class="btn-close ms-2" data-bs-dismiss="toast"></button></div>';
    container.appendChild(el);
    new bootstrap.Toast(el, { delay: 4500 }).show();
    el.addEventListener("hidden.bs.toast", () => el.remove());
  };

  // ------------------------------------------------- image preview on upload
  document.addEventListener("change", (e) => {
    const input = e.target;
    if (!input.matches("[data-preview-target]")) return;
    const target = document.querySelector(input.getAttribute("data-preview-target"));
    const file = input.files && input.files[0];
    if (!target || !file) return;
    const ok = ["image/png", "image/jpeg", "image/jpg"];
    if (!ok.includes(file.type)) {
      window.showToast("Only PNG, JPG and JPEG files are allowed.", "danger");
      input.value = "";
      return;
    }
    const reader = new FileReader();
    reader.onload = (ev) => {
      target.src = ev.target.result;
      target.closest("[data-preview-wrap]")?.classList.remove("d-none");
    };
    reader.readAsDataURL(file);
  });

  // ------------------------------------------------------------ chart helper
  window.chartTheme = function () {
    const dark = root.getAttribute("data-theme") === "dark";
    return {
      grid: dark ? "rgba(255,255,255,.08)" : "rgba(15,39,51,.07)",
      text: dark ? "#9db2c0" : "#5b7182",
      palette: ["#0e7490", "#5b6ef5", "#f59f00", "#e03131", "#12b886", "#3aa8c1"],
    };
  };

  window.buildChart = function (id, config) {
    const el = document.getElementById(id);
    if (!el || typeof Chart === "undefined") return null;
    const t = window.chartTheme();
    Chart.defaults.font.family = "'Plus Jakarta Sans',sans-serif";
    Chart.defaults.color = t.text;
    const chart = new Chart(el, config);
    window.addEventListener("neurocare:theme", () => {
      const nt = window.chartTheme();
      Chart.defaults.color = nt.text;
      chart.update();
    });
    return chart;
  };

  // ---------------------------------------------------------- misc niceties
  document.addEventListener("DOMContentLoaded", () => {
    syncThemeIcons();
    document.querySelectorAll("[data-fill-demo]").forEach((chip) => {
      chip.addEventListener("click", () => {
        const [email, pass] = chip.getAttribute("data-fill-demo").split("|");
        const form = chip.closest("form") || document.querySelector("form");
        if (!form) return;
        form.querySelector('[name="email"]').value = email;
        form.querySelector('[name="password"]').value = pass;
      });
    });
    document.querySelectorAll("[data-print]").forEach((btn) =>
      btn.addEventListener("click", () => window.print()));
  });
})();
