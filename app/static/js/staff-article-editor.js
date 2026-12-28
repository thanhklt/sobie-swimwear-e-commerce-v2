// UC-45: trình soạn thảo bài viết. Máy chủ lọc lại toàn bộ nội dung, phần này chỉ giúp nhập liệu.
(() => {
  const form = document.getElementById('article-form');
  const editor = document.getElementById('article-editor');
  const source = document.getElementById('article-content');
  const contentImages = document.getElementById('article-content-images');
  const imagePicker = document.getElementById('article-image-picker');
  const tools = document.getElementById('article-editor-tools');
  const cover = document.getElementById('article-cover');
  const coverPreview = document.getElementById('article-cover-preview');
  const savedCover = coverPreview.src;
  const files = new Map(); // địa chỉ blob của ảnh vừa chèn -> tệp
  let selection = null;

  editor.innerHTML = source.value;
  editor.hidden = tools.hidden = false;
  source.hidden = true;
  document.execCommand('defaultParagraphSeparator', false, 'p');
  document.execCommand('styleWithCSS', false, false);

  document.addEventListener('selectionchange', () => {
    const current = document.getSelection();
    if (!current.rangeCount || !editor.contains(current.anchorNode)) return;
    selection = current.getRangeAt(0).cloneRange();
    for (const button of tools.children) {
      const format = button.dataset.format;
      if (format === 'link' || format === 'image') continue;
      const active = format === 'heading'
        ? /^h[1-6]$/i.test(document.queryCommandValue('formatBlock'))
        : document.queryCommandState(format);
      button.setAttribute('aria-pressed', active);
    }
  });

  // Nút trên thanh công cụ lấy mất tiêu điểm khi dùng bàn phím, nên phải trả lại vùng đang chọn.
  function restoreSelection() {
    editor.focus();
    if (!selection) return;
    const current = document.getSelection();
    current.removeAllRanges();
    current.addRange(selection);
  }

  function insertElement(name, attributes, text = '') {
    const element = document.createElement(name);
    for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
    element.textContent = text;
    document.execCommand('insertHTML', false, element.outerHTML);
  }

  function addLink() {
    let url = window.prompt('Địa chỉ liên kết. Để trống để gỡ liên kết.', 'https://');
    if (url === null) return;
    url = url.trim();
    restoreSelection();
    if (!url || url === 'https://') {
      document.execCommand('unlink');
      return;
    }
    if (!/^([a-z][a-z0-9+.-]*:|\/)/i.test(url)) url = `https://${url}`;
    if (document.getSelection().isCollapsed) insertElement('a', { href: url }, url);
    else document.execCommand('createLink', false, url);
  }

  function addImages(selected) {
    restoreSelection();
    for (const file of selected) {
      const alt = window.prompt(`Mô tả ngắn cho ảnh ${file.name} (dành cho người không xem được ảnh)`, '') || '';
      const url = URL.createObjectURL(file);
      files.set(url, file);
      restoreSelection();
      insertElement('img', { src: url, alt });
    }
  }

  tools.addEventListener('mousedown', event => event.preventDefault());
  tools.addEventListener('click', event => {
    const format = event.target.closest('[data-format]')?.dataset.format;
    if (!format) return;
    if (format === 'link') addLink();
    else if (format === 'image') imagePicker.click();
    else {
      restoreSelection();
      if (format === 'heading') {
        const isHeading = /^h[1-6]$/i.test(document.queryCommandValue('formatBlock'));
        document.execCommand('formatBlock', false, isHeading ? 'p' : 'h2');
      } else document.execCommand(format);
    }
  });
  imagePicker.addEventListener('change', () => {
    addImages(Array.from(imagePicker.files));
    imagePicker.value = '';
  });

  // Dán hoặc thả tệp ảnh thì coi như chọn ảnh bằng nút Ảnh.
  for (const type of ['paste', 'drop']) {
    editor.addEventListener(type, event => {
      const data = event.clipboardData || event.dataTransfer;
      if (data.types.includes('text/html') || !data.files.length) return;
      event.preventDefault();
      addImages(Array.from(data.files));
    });
  }

  // Ghi nội dung và tệp vào trường của form ngay trước khi HTMX đọc form.
  form.addEventListener('submit', () => {
    // DOMParser tạo tài liệu tách rời nên đổi src không làm trình duyệt tải lại ảnh.
    const copy = new DOMParser().parseFromString(editor.innerHTML, 'text/html');
    const used = new DataTransfer();
    for (const image of copy.querySelectorAll('img')) {
      const file = files.get(image.getAttribute('src'));
      if (!file) continue;
      image.setAttribute('src', `upload:${used.items.length}`);
      used.items.add(file);
    }
    // Máy chủ luôn bỏ style và ảnh nhúng data:. Bỏ trước khi gửi để nội dung dán từ Word không vượt cỡ biểu mẫu.
    for (const image of copy.querySelectorAll('img[src^="data:" i]')) image.remove();
    for (const element of copy.querySelectorAll('[style]')) element.removeAttribute('style');
    source.value = copy.body.innerHTML;
    contentImages.files = used.files;
  }, { capture: true });

  function showError(message) {
    const feedback = document.getElementById('article-feedback');
    const alert = document.createElement('p');
    alert.className = 'error';
    alert.setAttribute('role', 'alert');
    alert.textContent = message;
    feedback.replaceChildren(alert);
    feedback.focus();
  }

  // HTMX phát sự kiện này trên vùng nhận kết quả, không phải trên form.
  document.addEventListener('htmx:beforeSwap', event => {
    const { requestConfig, xhr } = event.detail;
    if (requestConfig.elt !== form || xhr.status < 400) return;
    event.detail.isError = false;
    event.detail.shouldSwap = xhr.responseText.includes('id="article-feedback"');
    if (!event.detail.shouldSwap) showError('Không lưu được bài viết. Vui lòng thử lại.');
  });
  form.addEventListener('htmx:sendError', () => showError('Mất kết nối. Bài viết có thể chưa được lưu, vui lòng thử lại.'));
  document.addEventListener('htmx:afterSettle', event => {
    if (event.detail.requestConfig?.elt !== form) return;
    const feedback = document.getElementById('article-feedback');
    const invalid = Array.from(feedback.querySelectorAll('[data-error-field]'), item => item.dataset.errorField);
    for (const field of form.querySelectorAll('[data-field]')) {
      if (invalid.includes(field.dataset.field)) field.setAttribute('aria-invalid', 'true');
      else field.removeAttribute('aria-invalid');
    }
    feedback.focus();
  });

  cover.addEventListener('change', () => {
    coverPreview.src = cover.files.length ? URL.createObjectURL(cover.files[0]) : savedCover;
  });
})();
