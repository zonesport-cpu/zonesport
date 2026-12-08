document.addEventListener("submit", (event) => {
  const form = event.target.closest("form[data-confirm]");
  if (form && !window.confirm(form.dataset.confirm)) event.preventDefault();
});

const adminNav = document.querySelector(".admin-quick-nav");
if (adminNav) {
  const panels = [...document.querySelectorAll(".admin-panel")];
  const tabs = [...adminNav.querySelectorAll("[data-admin-tab]")];

  const resolvePanel = (hash) => {
    const target = document.getElementById((hash || "").replace(/^#/, ""));
    return target?.closest(".admin-panel")?.id || (target?.classList.contains("admin-panel") ? target.id : "resumen");
  };

  const showPanel = (id, updateHistory = false) => {
    const panelId = panels.some((panel) => panel.id === id) ? id : "resumen";
    panels.forEach((panel) => { panel.hidden = panel.id !== panelId; });
    tabs.forEach((tab) => {
      const active = tab.dataset.adminTab === panelId;
      tab.classList.toggle("is-active", active);
      if (active) tab.setAttribute("aria-current", "page");
      else tab.removeAttribute("aria-current");
    });
    if (updateHistory && window.location.hash !== `#${panelId}`) {
      window.history.pushState({ adminPanel: panelId }, "", `#${panelId}`);
    }
  };

  adminNav.addEventListener("click", (event) => {
    const tab = event.target.closest("[data-admin-tab]");
    if (!tab) return;
    event.preventDefault();
    showPanel(tab.dataset.adminTab, true);
  });

  window.addEventListener("popstate", () => showPanel(resolvePanel(window.location.hash)));
  showPanel(resolvePanel(window.location.hash));
}
