import json
import os
from pathlib import Path

from azure.core.credentials import AzureKeyCredential
from azure.identity import DefaultAzureCredential
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    SearchField,
    SearchFieldDataType,
    SearchIndex,
    SearchableField,
    SimpleField,
)


def main() -> None:
    endpoint = os.getenv("AZURE_SEARCH_ENDPOINT")
    index_name = os.getenv("AZURE_SEARCH_INDEX")
    if not endpoint or not index_name:
        raise RuntimeError("AZURE_SEARCH_ENDPOINT and AZURE_SEARCH_INDEX are required.")

    api_key = os.getenv("AZURE_SEARCH_API_KEY")
    credential = AzureKeyCredential(api_key) if api_key else DefaultAzureCredential()
    fields = [
        SimpleField(name="id", type=SearchFieldDataType.String, key=True),
        SearchableField(name="content", type=SearchFieldDataType.String),
        SimpleField(name="jurisdiction", type=SearchFieldDataType.String, filterable=True),
        SearchField(
            name="allowed_regions",
            type=SearchFieldDataType.Collection(SearchFieldDataType.String),
            filterable=True,
        ),
        SearchableField(name="source", type=SearchFieldDataType.String),
    ]
    SearchIndexClient(endpoint, credential).create_or_update_index(
        SearchIndex(name=index_name, fields=fields)
    )
    documents = json.loads(
        Path(__file__).with_name("policy-corpus.json").read_text(encoding="utf-8")
    )
    results = SearchClient(endpoint, index_name, credential).upload_documents(documents)
    failures = [result.key for result in results if not result.succeeded]
    if failures:
        raise RuntimeError(f"Policy documents failed to index: {failures}")
    print(f"Indexed {len(documents)} policy references into {index_name}.")


if __name__ == "__main__":
    main()
