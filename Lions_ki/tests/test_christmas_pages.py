"""Focused public pages and their Christmas imagery."""

import re

PAGE_IMAGES = {
    "/": "christmas-fireplace.jpg",
    "/how-it-works": "christmas-tree-lights.jpg",
    "/why-our-program": "christmas-merry.jpg",
    "/available-gifts": "christmas-gingerbread.jpg",
    "/faq": "christmas-wreath.jpg",
    "/orders": "christmas-decorated-tree.jpg",
}


def _main(html: str) -> str:
    match = re.search(r"<main[^>]*>(.*?)</main>", html, re.DOTALL)
    assert match is not None
    return match.group(1)


def test_each_public_page_has_only_its_assigned_christmas_image(client):
    for path, image_name in PAGE_IMAGES.items():
        response = client.get(path)
        assert response.status_code == 200
        main = _main(response.text)
        christmas_images = re.findall(r'src="/static/(christmas-[^"]+)"', main)
        assert christmas_images == [image_name]


def test_home_contains_no_other_section_content(client):
    main = _main(client.get("/").text)
    assert "Serving others is at the heart of Lions" in main
    assert "Choose a Christmas gift" in main
    for label in ("How It Works", "Why Our Program", "Available Gifts", "FAQ", "Contact"):
        assert label not in main


def test_contact_tab_is_available(client):
    response = client.get("/contact")
    assert response.status_code == 200
    assert "Email the Organizer" in _main(response.text)


def test_christmas_images_are_served_as_jpegs(client):
    for image_name in PAGE_IMAGES.values():
        response = client.get(f"/static/{image_name}")
        assert response.status_code == 200
        assert response.headers["content-type"] == "image/jpeg"
        assert response.content.startswith(b"\xff\xd8\xff")
