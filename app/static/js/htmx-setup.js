document.addEventListener("htmx:beforeSwap", (event) => {
  const { xhr, target } = event.detail;
  if (xhr.status >= 400 && xhr.status < 600 &&
      event.detail.requestConfig?.elt?.hasAttribute("data-swap-errors") &&
      xhr.getResponseHeader("Content-Type")?.startsWith("text/html")) {
    event.detail.shouldSwap = true;
  }
  if (xhr.status === 404 && target?.id === "main-content") {
    event.detail.shouldSwap = true;
    event.detail.isError = false;
  }
});
