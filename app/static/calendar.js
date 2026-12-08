(() => {
  const form = document.getElementById("booking-form");
  if (!form) return;

  const monthLabel = document.getElementById("calendar-month");
  const daysElement = document.getElementById("calendar-days");
  const weekdaysElement = document.getElementById("calendar-weekdays");
  const message = document.getElementById("calendar-message");
  const timesElement = document.getElementById("available-times");
  const startsInput = document.getElementById("booking-starts-at");
  const submitButton = document.getElementById("booking-submit");
  const previousButton = document.getElementById("calendar-prev");
  const nextButton = document.getElementById("calendar-next");
  const summaryDate = document.getElementById("summary-date");
  const summaryTime = document.getElementById("summary-time");
  const stepItems = [...document.querySelectorAll(".booking-steps li")];
  const names = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
  const weekdayNames = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"];
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const currentMonth = new Date(today.getFullYear(), today.getMonth(), 1);
  let shownMonth = new Date(currentMonth);
  let blockedDays = new Map();
  let selectedDate = "";

  weekdayNames.forEach((name) => {
    const cell = document.createElement("span");
    cell.textContent = name;
    cell.className = "calendar-weekday";
    weekdaysElement.appendChild(cell);
  });

  const dateString = (year, month, day) => `${year}-${String(month + 1).padStart(2, "0")}-${String(day).padStart(2, "0")}`;

  function setStep(step) {
    stepItems.forEach((item, index) => {
      item.classList.toggle("is-current", index + 1 === step);
      item.classList.toggle("is-complete", index + 1 < step);
    });
  }

  function displayDate(value) {
    const [year, month, day] = value.split("-").map(Number);
    return new Intl.DateTimeFormat("es-CL", {weekday:"long", day:"numeric", month:"long"})
      .format(new Date(year, month - 1, day));
  }

  async function loadBlockedDays() {
    const query = new URLSearchParams({year: shownMonth.getFullYear(), month: shownMonth.getMonth() + 1});
    const response = await fetch(`${form.dataset.holidaysUrl}?${query}`);
    if (!response.ok) throw new Error("No se pudo cargar el calendario de feriados.");
    const data = await response.json();
    blockedDays = new Map(data.holidays.map((item) => [item.date, item.name]));
  }

  function renderMonth() {
    monthLabel.textContent = `${names[shownMonth.getMonth()]} ${shownMonth.getFullYear()}`;
    daysElement.replaceChildren();
    const firstWeekday = (new Date(shownMonth.getFullYear(), shownMonth.getMonth(), 1).getDay() + 6) % 7;
    const totalDays = new Date(shownMonth.getFullYear(), shownMonth.getMonth() + 1, 0).getDate();
    for (let i = 0; i < firstWeekday; i += 1) {
      const empty = document.createElement("span");
      empty.className = "calendar-empty";
      daysElement.appendChild(empty);
    }
    for (let day = 1; day <= totalDays; day += 1) {
      const value = dateString(shownMonth.getFullYear(), shownMonth.getMonth(), day);
      const holidayName = blockedDays.get(value);
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = String(day);
      button.className = "calendar-day";
      button.disabled = value < dateString(today.getFullYear(), today.getMonth(), today.getDate()) || Boolean(holidayName);
      if (holidayName) {
        button.classList.add("is-blocked");
        button.title = holidayName;
      }
      if (value === selectedDate) button.classList.add("is-selected");
      button.addEventListener("click", () => selectDate(value));
      daysElement.appendChild(button);
    }
    previousButton.disabled = shownMonth <= currentMonth;
    nextButton.disabled = shownMonth.getFullYear() >= today.getFullYear() + 3 && shownMonth.getMonth() === 11;
  }

  async function showMonth() {
    message.textContent = "Cargando fechas disponibles…";
    timesElement.replaceChildren();
    startsInput.value = "";
    submitButton.disabled = true;
    summaryTime.textContent = "Selecciona un bloque";
    setStep(1);
    try {
      await loadBlockedDays();
      renderMonth();
      message.textContent = "Selecciona un día disponible.";
    } catch (error) {
      renderMonth();
      message.textContent = error.message;
    }
  }

  async function selectDate(day) {
    selectedDate = day;
    summaryDate.textContent = displayDate(day);
    summaryTime.textContent = "Selecciona un bloque";
    setStep(2);
    renderMonth();
    message.textContent = "Buscando horarios…";
    timesElement.replaceChildren();
    startsInput.value = "";
    submitButton.disabled = true;
    try {
      const response = await fetch(`${form.dataset.availabilityUrl}?date=${encodeURIComponent(day)}`);
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "No se pudieron consultar los horarios.");
      if (data.blocked) {
        message.textContent = data.blocked;
        return;
      }
      if (!data.slots.length) {
        message.textContent = "No hay bloques programados para este día.";
        return;
      }
      const availableCount = data.slots.filter((slot) => slot.available).length;
      message.textContent = availableCount
        ? "Elige un horario disponible. Los bloques ocupados o cerrados aparecen deshabilitados."
        : "No quedan horarios disponibles. Los bloques ocupados aparecen deshabilitados.";
      data.slots.forEach((slot) => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "time-option";
        button.classList.add(`is-${slot.status}`);
        button.disabled = !slot.available;
        const timeText = document.createElement("span");
        timeText.textContent = `${slot.time}–${slot.ends}`;
        const statusText = document.createElement("small");
        statusText.textContent = ({available:"Disponible", occupied:"Ocupado", maintenance:"Mantenimiento", past:"Pasado"})[slot.status] || "No disponible";
        button.setAttribute("aria-label", `${slot.time}, ${statusText.textContent}`);
        button.append(timeText, statusText);
        if (slot.available) button.addEventListener("click", () => {
          timesElement.querySelectorAll(".time-option").forEach((item) => item.classList.remove("is-selected"));
          button.classList.add("is-selected");
          startsInput.value = `${day}T${slot.time}`;
          summaryTime.textContent = `${slot.time}–${slot.ends}`;
          submitButton.disabled = false;
          setStep(3);
        });
        timesElement.appendChild(button);
      });
    } catch (error) {
      message.textContent = error.message;
    }
  }

  previousButton.addEventListener("click", () => {
    shownMonth = new Date(shownMonth.getFullYear(), shownMonth.getMonth() - 1, 1);
    selectedDate = "";
    summaryDate.textContent = "Selecciona un día";
    showMonth();
  });
  nextButton.addEventListener("click", () => {
    if (shownMonth.getFullYear() >= today.getFullYear() + 3 && shownMonth.getMonth() === 11) return;
    shownMonth = new Date(shownMonth.getFullYear(), shownMonth.getMonth() + 1, 1);
    selectedDate = "";
    summaryDate.textContent = "Selecciona un día";
    showMonth();
  });
  form.addEventListener("submit", (event) => {
    if (!startsInput.value) {
      event.preventDefault();
      message.textContent = "Selecciona un día y un horario antes de confirmar.";
    }
  });

  const requestedDate = new URLSearchParams(window.location.search).get("fecha");
  if (requestedDate && /^\d{4}-\d{2}-\d{2}$/.test(requestedDate) && requestedDate >= dateString(today.getFullYear(), today.getMonth(), today.getDate())) {
    const [year, month] = requestedDate.split("-").map(Number);
    shownMonth = new Date(year, month - 1, 1);
    showMonth().then(() => selectDate(requestedDate));
  } else {
    showMonth();
  }
})();
