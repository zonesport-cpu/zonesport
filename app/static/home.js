(() => {
  const search = document.getElementById("venue-search");
  const grid = document.getElementById("venue-grid");
  if (!search || !grid) return;

  const cards = [...grid.querySelectorAll(".venue-card")];
  const chips = [...document.querySelectorAll(".filter-chip")];
  const noResults = document.getElementById("venue-no-results");
  let activeSport = "all";

  const normalize = (value) => value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLocaleLowerCase("es");

  function updateCards() {
    const term = normalize(search.value.trim());
    let visible = 0;
    cards.forEach((card) => {
      const matchesSport = activeSport === "all" || normalize(card.dataset.sport) === normalize(activeSport);
      const matchesText = !term || normalize(card.dataset.search).includes(term);
      card.hidden = !(matchesSport && matchesText);
      if (!card.hidden) visible += 1;
    });
    noResults.hidden = visible > 0;
  }

  search.addEventListener("input", updateCards);
  chips.forEach((chip) => {
    chip.addEventListener("click", () => {
      activeSport = chip.dataset.filter;
      chips.forEach((item) => {
        const selected = item === chip;
        item.classList.toggle("is-active", selected);
        item.setAttribute("aria-pressed", String(selected));
      });
      updateCards();
    });
  });

  document.addEventListener("keydown", (event) => {
    if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey) return;
    const target = event.target;
    if (target instanceof HTMLElement && (target.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName))) return;
    event.preventDefault();
    search.focus();
  });
})();
