"""Các AC của UC-45 cần thao tác thật trên trình duyệt."""

import re
from contextlib import contextmanager

import pytest
from playwright.sync_api import expect, sync_playwright

URL = "/portal/content/articles"


@pytest.fixture
def open_staff(browser_type_launch_args, live_server, staff):
    # Vòng lặp của Playwright chỉ mở trong lúc thao tác để pr25 vẫn dùng được asyncio.Runner.
    @contextmanager
    def open_page(path):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(**(browser_type_launch_args | {"channel": "chrome"}))
            try:
                context = browser.new_context()
                context.add_cookies([{
                    "name": "portal_session", "value": staff.cookies["portal_session"], "url": live_server,
                }])
                page = context.new_page()
                page.goto(live_server + path)
                yield page
            finally:
                browser.close()

    return open_page


def shown_titles(page):
    return page.locator("#article-rows tr").evaluate_all("rows => rows.map(row => row.dataset.title)")


def saved_titles(page):
    """Thứ tự đang lưu, đọc bằng một yêu cầu khác với trang đang mở."""
    return re.findall(r'data-title="([^"]+)"', page.request.get(page.url).text())


# UC-45 AC-5: Giữ định dạng hợp lệ
def test_uc45_ac5_editor_keeps_all_six_formats(articles, open_staff, r2, picture):
    answers = {"Địa chỉ liên kết": "example.org/bang-size", "Mô tả ngắn cho ảnh": "Áo bơi xanh"}

    def answer(dialog):
        dialog.accept(next(value for text, value in answers.items() if dialog.message.startswith(text)))

    with open_staff(f"{URL}/new") as page:
        page.on("dialog", answer)
        page.get_by_label("Tiêu đề").fill("Đủ định dạng")
        editor = page.get_by_role("textbox", name="Nội dung")

        def tool(name):
            return page.get_by_role("toolbar").get_by_role("button", name=name, exact=True)

        editor.click()
        tool("Đề mục").click()
        page.keyboard.type("Chọn size")
        page.keyboard.press("Enter")
        for name, text in (("Đậm", "chữ đậm"), ("Nghiêng", "chữ nghiêng")):
            tool(name).click()
            page.keyboard.type(text)
            tool(name).click()
            page.keyboard.type(" ")
        # Nút thanh công cụ cũng dùng được bằng bàn phím.
        tool("Liên kết").focus()
        page.keyboard.press("Enter")
        page.keyboard.press("End")
        page.keyboard.press("Enter")
        with page.expect_file_chooser() as chooser:
            tool("Ảnh").click()
        chooser.value.set_files({"name": "Áo bơi.png", "mimeType": "image/png", "buffer": picture()})
        expect(editor.locator("img")).to_have_count(1)
        page.keyboard.press("Enter")
        tool("Danh sách").click()
        page.keyboard.type("Vòng ngực")
        page.keyboard.press("Enter")
        page.keyboard.type("Vòng eo")
        page.get_by_role("button", name="Lưu bài viết").click()
        expect(page.get_by_role("status").filter(has_text="Đã thêm bài viết")).to_be_visible()
        page.get_by_role("link", name="Sửa · Đủ định dạng").click()
        editor = page.get_by_role("textbox", name="Nội dung")
        expect(editor.locator("h2, h3")).to_have_text("Chọn size")
        expect(editor.locator("strong")).to_have_text("chữ đậm")
        expect(editor.locator("em")).to_have_text("chữ nghiêng")
        expect(editor.locator("ul > li")).to_have_text(["Vòng ngực", "Vòng eo"])
        expect(editor.locator("a")).to_have_attribute("href", "https://example.org/bang-size")
        image = editor.locator("img")
        expect(image).to_have_attribute("src", f"{r2.base}/sobie-blog/du-dinh-dang/ao-boi.webp")
        expect(image).to_have_attribute("alt", "Áo bơi xanh")
        # Lưu lại khi không sửa gì thì nội dung không đổi.
        first = page.locator("#article-content").input_value()
        page.get_by_role("button", name="Lưu bài viết").click()
        expect(page.get_by_role("status").filter(has_text="Đã lưu bài viết")).to_be_visible()
    assert articles.rows()[0]["article_content"] == first
    assert r2.has(f"{r2.base}/sobie-blog/du-dinh-dang/ao-boi.webp") and r2.deleted == []


# UC-45 AC-9: Từ chối toàn bộ lần lưu, form trên trình duyệt giữ nguyên
def test_uc45_ac9_browser_keeps_form_after_image_error(articles, open_staff, picture):
    with open_staff(f"{URL}/new") as page:
        page.get_by_label("Tiêu đề").fill("Bài đang viết")
        editor = page.get_by_role("textbox", name="Nội dung")
        editor.click()
        page.keyboard.type("Nội dung đang viết")
        cover = page.locator("#article-cover")
        cover.set_input_files({"name": "gia.png", "mimeType": "image/png", "buffer": b"khong phai anh"})
        page.get_by_role("button", name="Lưu bài viết").click()
        expect(page.get_by_role("alert")).to_contain_text("Ảnh gia.png không phải ảnh JPEG, PNG hoặc WebP hợp lệ.")
        expect(page.get_by_label("Tiêu đề")).to_have_value("Bài đang viết")
        expect(editor).to_have_text("Nội dung đang viết")
        assert cover.evaluate("input => input.files[0].name") == "gia.png"
        expect(cover).to_have_attribute("aria-invalid", "true")
        cover.set_input_files({"name": "that.png", "mimeType": "image/png", "buffer": picture()})
        page.get_by_role("button", name="Lưu bài viết").click()
        expect(page.get_by_role("status").filter(has_text="Đã thêm bài viết")).to_be_visible()
    assert articles.titles() == ["Bài đang viết"]


# UC-45 AC-16: Hủy xóa
def test_uc45_ac16_cancel_delete_changes_nothing(articles, open_staff, r2):
    articles.add("A", cover=r2.add("mot"), content=f'<p><img src="{r2.add("hai")}" alt=""></p>')
    before = articles.rows()
    with open_staff(URL) as page:
        page.get_by_role("button", name="Xóa · A").click()
        dialog = page.get_by_role("dialog", name="Xóa bài viết?")
        expect(dialog).to_contain_text("“A”")
        dialog.get_by_role("button", name="Hủy").click()
        expect(dialog).to_be_hidden()
        page.reload()
        assert shown_titles(page) == ["A"]
    assert articles.rows() == before
    assert len(r2.objects) == 2 and r2.deleted == []


# UC-45 AC-18: Lưu thứ tự chung
def test_uc45_ac18_drag_is_saved_only_on_submit(articles, open_staff):
    for title in "ABCD":
        articles.add(title)
    with open_staff(URL) as page:
        save = page.get_by_role("button", name="Lưu thứ tự")
        unsaved = page.get_by_text("Thứ tự có thay đổi chưa lưu.")
        expect(save).to_be_disabled()
        expect(unsaved).to_be_hidden()
        page.locator("tr[data-title=D] .article-handle").drag_to(page.locator("tr[data-title=A]"))
        assert shown_titles(page) == ["D", "A", "B", "C"]
        expect(unsaved).to_be_visible()
        assert saved_titles(page) == ["A", "B", "C", "D"]
        save.click()
        expect(page.get_by_role("status").filter(has_text="Đã lưu thứ tự")).to_be_visible()
        assert shown_titles(page) == ["D", "A", "B", "C"]
    assert articles.titles() == articles.visible() == ["D", "A", "B", "C"]
    assert articles.visible(limit=3) == ["D", "A", "B"]


# UC-45 AC-19: Sắp bằng bàn phím
def test_uc45_ac19_reorder_with_keyboard_only(articles, open_staff):
    for title in "ABC":
        articles.add(title)

    def tab_to(name):
        for _ in range(80):
            page.keyboard.press("Tab")
            if page.evaluate("document.activeElement.ariaLabel || document.activeElement.textContent.trim()") == name:
                return
        pytest.fail(f"Không tới được {name} bằng phím Tab")

    with open_staff(URL) as page:
        tab_to("Lên · C")
        page.keyboard.press("Enter")
        page.keyboard.press("Enter")
        assert shown_titles(page) == ["C", "A", "B"]
        # Nút Lên đã tắt ở đầu danh sách nên tiêu điểm chuyển sang nút Xuống.
        page.keyboard.press("Enter")
        assert shown_titles(page) == ["A", "C", "B"]
        assert saved_titles(page) == ["A", "B", "C"]
        tab_to("Lưu thứ tự")
        page.keyboard.press("Enter")
        expect(page.get_by_role("status").filter(has_text="Đã lưu thứ tự")).to_be_visible()
        assert shown_titles(page) == ["A", "C", "B"]
    assert articles.titles() == ["A", "C", "B"]


# UC-45 AC-28: Giới hạn số ký tự, không giới hạn dung lượng phần dán kèm
def test_uc45_ac28_heavy_paste_is_saved(articles, open_staff):
    with open_staff(f"{URL}/new") as page:
        page.get_by_label("Tiêu đề").fill("Dán từ Word")
        page.get_by_role("textbox", name="Nội dung").evaluate("""editor => {
            const style = `font-family: ${'x'.repeat(700000)}`;
            editor.innerHTML = `<p><span style="${style}">Chữ dán</span>`
                + `<img src="data:image/png;base64,${'A'.repeat(700000)}"></p>`;
        }""")
        page.get_by_role("button", name="Lưu bài viết").click()
        expect(page.get_by_role("status").filter(has_text="Đã thêm bài viết")).to_be_visible()
    assert [row["article_content"] for row in articles.rows()] == ["<p>Chữ dán</p>"]
