"use strict";

(() => {
  function copySelection(code) {
    const selection = window.getSelection();
    const range = document.createRange();
    range.selectNodeContents(code);
    selection.removeAllRanges();
    selection.addRange(range);
    if (!document.execCommand("copy")) throw new Error("Copy failed");
    selection.removeAllRanges();
  }

  function announce(message) {
    // Dùng chung bộ hẹn giờ và vùng thông báo của storefront-ui.
    const trigger = document.createElement("button");
    trigger.hidden = true;
    trigger.type = "button";
    trigger.dataset.storeToast = message;
    document.body.append(trigger);
    trigger.click();
    trigger.remove();
  }

  document.addEventListener("click", async event => {
    const button = event.target.closest("[data-copy-code]");
    if (!button) return;
    const code = button.dataset.copyCode;
    try {
      if (navigator.clipboard?.writeText) await navigator.clipboard.writeText(code);
      else copySelection(button.closest(".home-coupon").querySelector("strong"));
      announce("Đã sao chép mã " + code);
    } catch {
      announce("Không sao chép được, vui lòng chép mã thủ công");
    }
  });

  function setupRail() {
    const track = document.getElementById("best-sellers");
    if (!track) return;
    const prev = track.parentElement.querySelector("[data-carousel-prev]");
    const next = track.parentElement.querySelector("[data-carousel-next]");
    const step = () => track.firstElementChild.offsetWidth + parseFloat(getComputedStyle(track).columnGap);
    function update() {
      prev.hidden = track.scrollLeft < 1;
      next.hidden = track.scrollLeft + track.clientWidth >= track.scrollWidth - 1;
    }
    function move(direction) {
      track.scrollBy({
        left: direction * step(),
        behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth"
      });
    }
    prev.addEventListener("click", () => move(-1));
    next.addEventListener("click", () => move(1));
    track.addEventListener("scroll", update);
    new ResizeObserver(update).observe(track);
    update();
    track.addEventListener("keydown", event => {
      if (event.target !== track || !["ArrowLeft", "ArrowRight"].includes(event.key)) return;
      event.preventDefault();
      move(event.key === "ArrowLeft" ? -1 : 1);
    });

    let start;
    let dragged = false;
    track.addEventListener("dragstart", event => event.preventDefault());
    track.addEventListener("pointerdown", event => {
      dragged = false;
      if (event.pointerType !== "mouse" || event.button !== 0 || event.target.closest("button, input")) return;
      start = { x: event.clientX, left: track.scrollLeft };
    });
    track.addEventListener("pointermove", event => {
      if (!start || !(event.buttons & 1)) return;
      const delta = event.clientX - start.x;
      if (!dragged && Math.abs(delta) < 5) return;
      if (!dragged) {
        track.setPointerCapture(event.pointerId);
        track.classList.add("is-dragging");
        dragged = true;
      }
      track.scrollLeft = start.left - delta;
    });
    function finish() {
      start = null;
      track.classList.remove("is-dragging");
    }
    track.addEventListener("pointerup", finish);
    track.addEventListener("pointercancel", finish);
    track.addEventListener("pointerleave", () => { if (!dragged) finish(); });
    track.addEventListener("click", event => {
      if (dragged && event.detail) {
        event.preventDefault();
        event.stopPropagation();
      }
    }, true);
  }

  setupRail();
  document.addEventListener("htmx:historyRestore", setupRail);
})();
