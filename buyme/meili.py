from __future__ import annotations

import os

import meilisearch

from .gumtree import Listing


class MeilisearchClient:
    def __init__(self, url: str | None = None, api_key: str | None = None) -> None:
        self.url = url or os.environ.get("MEILI_URL", "http://127.0.0.1:7700")
        self.api_key = api_key or os.environ.get("MEILI_API_KEY")
        self.client = meilisearch.Client(self.url, self.api_key)

    def index_listings(self, listings: list[Listing], index_name: str) -> dict:
        index = self.client.index(index_name)
        documents = [listing.to_document() for listing in listings]
        task = index.add_documents(documents)
        return task

    def search(self, index_name: str, query: str, limit: int = 20) -> dict:
        index = self.client.index(index_name)
        return index.search(query, {"limit": limit})
