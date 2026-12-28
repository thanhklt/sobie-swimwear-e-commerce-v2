// UC-45: xếp thứ tự bài viết bằng kéo thả hoặc nút Lên/Xuống, và hộp xác nhận xóa.
(() => {
  const rows = document.getElementById('article-rows');
  if (!rows) return;

  const save = document.querySelector('#article-order button[type="submit"]');
  const dirtyHint = document.getElementById('article-order-dirty');
  const live = document.getElementById('article-order-live');
  const currentOrder = () => Array.from(rows.children, row => row.dataset.article).join(',');
  const savedOrder = currentOrder();
  let dragged = null;
  let dropTarget = null;

  function refresh(moved) {
    for (const row of rows.children) {
      row.querySelector('[data-move="up"]').disabled = row === rows.firstElementChild;
      row.querySelector('[data-move="down"]').disabled = row === rows.lastElementChild;
    }
    save.disabled = dirtyHint.hidden = currentOrder() === savedOrder;
    if (moved) live.textContent = `${moved.dataset.title}: vị trí ${Array.from(rows.children).indexOf(moved) + 1}`;
  }

  rows.addEventListener('click', event => {
    const button = event.target.closest('[data-move]');
    if (!button) return;
    const row = button.closest('tr');
    if (button.dataset.move === 'up') row.previousElementSibling.before(row);
    else row.nextElementSibling.after(row);
    refresh(row);
    (button.disabled ? row.querySelector('[data-move]:not(:disabled)') : button)?.focus();
  });

  function markDropTarget(target) {
    dropTarget?.classList.remove('is-drop-target');
    dropTarget = target;
    dropTarget?.classList.add('is-drop-target');
  }

  rows.addEventListener('dragstart', event => {
    const handle = event.target.closest('.article-handle');
    if (!handle) return;
    dragged = handle.closest('tr');
    event.dataTransfer.setData('text/plain', dragged.dataset.title);
    event.dataTransfer.effectAllowed = 'move';
  });

  rows.addEventListener('dragover', event => {
    if (!dragged) return;
    event.preventDefault();
    event.dataTransfer.dropEffect = 'move';
    markDropTarget(event.target.closest('tr'));
  });

  rows.addEventListener('drop', event => {
    if (!dragged) return;
    event.preventDefault();
    const target = event.target.closest('tr');
    if (target && target !== dragged) {
      const isBelow = dragged.compareDocumentPosition(target) & Node.DOCUMENT_POSITION_FOLLOWING;
      if (isBelow) target.after(dragged);
      else target.before(dragged);
      refresh(dragged);
    }
  });

  rows.addEventListener('dragend', () => {
    dragged = null;
    markDropTarget(null);
  });

  const dialog = document.getElementById('article-delete');
  rows.addEventListener('click', event => {
    const button = event.target.closest('[data-delete]');
    if (!button) return;
    dialog.querySelector('form').action = button.dataset.delete;
    dialog.querySelector('[data-delete-name]').textContent = button.closest('tr').dataset.title;
    dialog.showModal();
  });
  dialog.querySelector('[data-delete-cancel]').addEventListener('click', () => dialog.close());
})();
