"use strict";

(() => {
  const toast = document.querySelector(".store-toast");
  let timer;
  function announce(message) {
    clearTimeout(timer);
    (document.querySelector("#store-menu[open]") || document.body).append(toast);
    toast.hidden = false;
    toast.textContent = message;
    timer = setTimeout(() => { toast.hidden = true; }, 3000);
  }
  document.addEventListener("click", event => {
    const button = event.target.closest("[data-store-toast]");
    if (button) announce(button.dataset.storeToast);
  });
  document.querySelector(".store-newsletter").addEventListener("submit", event => {
    event.preventDefault();
    announce("Tính năng sắp ra mắt");
  });
})();
