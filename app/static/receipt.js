(() => {
  const button = document.getElementById("copy-receipt");
  const message = document.getElementById("copy-message");
  if (!button || !message) return;

  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(button.dataset.copy);
      message.textContent = "Detalles copiados. Ya puedes pegarlos en un mensaje.";
    } catch {
      message.textContent = "No pudimos copiar automáticamente. Anota el código y los detalles de arriba.";
    }
  });
})();
