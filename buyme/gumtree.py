from __future__ import annotations

import dataclasses
import json
import re
from typing import Iterable
from urllib.parse import urlencode

import requests
from bs4 import BeautifulSoup

DEFAULT_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/126.0.0.0 Safari/537.36"
    ),
}


@dataclasses.dataclass(frozen=True)
class Listing:
    listing_id: str
    title: str
    price: str | None
    location: str | None
    url: str
    posted_at: str | None

    def to_document(self) -> dict:
        return {
            "id": self.listing_id,
            "title": self.title,
            "price": self.price,
            "location": self.location,
            "url": self.url,
            "posted_at": self.posted_at,
        }


def build_search_url(query: str, page: int) -> str:
    params = {
        "search_category": "all",
        "search_location": "all",
        "keywords": query,
        "page": page,
    }
    return f"https://www.gumtree.com/search?{urlencode(params)}"


def fetch_listings(
    query: str,
    *,
    max_pages: int = 1,
    timeout_s: int = 20,
    session: requests.Session | None = None,
) -> list[Listing]:
    listings: list[Listing] = []
    seen: set[str] = set()
    http = session or requests.Session()

    for page in range(1, max_pages + 1):
        url = build_search_url(query, page)
        response = http.get(url, headers=DEFAULT_HEADERS, timeout=timeout_s)
        response.raise_for_status()
        page_listings = parse_listings(response.text)
        for listing in page_listings:
            if listing.listing_id in seen:
                continue
            seen.add(listing.listing_id)
            listings.append(listing)

    return listings


def parse_listings(html: str) -> list[Listing]:
    soup = BeautifulSoup(html, "html.parser")
    listings = extract_from_next_data(soup)
    if listings:
        return listings
    return list(extract_from_dom(soup))


def extract_from_next_data(soup: BeautifulSoup) -> list[Listing]:
    script = soup.find("script", id="__NEXT_DATA__")
    if not script or not script.string:
        return []
    try:
        data = json.loads(script.string)
    except json.JSONDecodeError:
        return []

    candidates: list[dict] = []
    stack: list[object] = [data]
    while stack:
        current = stack.pop()
        if isinstance(current, dict):
            if {"title", "url"}.issubset(current.keys()):
                candidates.append(current)
            stack.extend(current.values())
        elif isinstance(current, list):
            stack.extend(current)

    listings = []
    for entry in candidates:
        title = entry.get("title")
        url = entry.get("url") or entry.get("link")
        if not title or not url:
            continue
        listings.append(
            Listing(
                listing_id=str(entry.get("id") or entry.get("adId") or url),
                title=str(title).strip(),
                price=stringify(entry.get("price")),
                location=stringify(entry.get("location")),
                url=normalize_url(url),
                posted_at=stringify(entry.get("postedAt") or entry.get("datePosted")),
            )
        )
    return listings


def extract_from_dom(soup: BeautifulSoup) -> Iterable[Listing]:
    cards = soup.select("article, div[data-qid], div[data-adid]")
    if not cards:
        cards = soup.select("a[href*='/p/']")

    for card in cards:
        anchor = card if card.name == "a" else card.select_one("a[href]")
        if not anchor:
            continue
        url = anchor.get("href")
        if not url:
            continue

        title_el = (
            card.select_one("h2")
            or card.select_one("h3")
            or card.select_one("span[data-testid='listing-title']")
            or anchor
        )
        title = title_el.get_text(strip=True)
        if not title:
            continue

        listing_id = (
            card.get("data-adid")
            or card.get("data-qid")
            or anchor.get("data-qid")
            or anchor.get("data-adid")
            or extract_id_from_url(url)
            or url
        )

        price_el = card.select_one("span[class*='price']")
        location_el = card.select_one("span[class*='location']")
        posted_el = card.select_one("time")

        yield Listing(
            listing_id=str(listing_id),
            title=title,
            price=stringify(price_el.get_text(strip=True) if price_el else None),
            location=stringify(location_el.get_text(strip=True) if location_el else None),
            url=normalize_url(url),
            posted_at=stringify(
                posted_el.get("datetime") if posted_el else None
            ),
        )


def normalize_url(url: str) -> str:
    if url.startswith("http"):
        return url
    return f"https://www.gumtree.com{url}"


def extract_id_from_url(url: str) -> str | None:
    match = re.search(r"/(\d+)$", url)
    if match:
        return match.group(1)
    return None


def stringify(value: object | None) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None
