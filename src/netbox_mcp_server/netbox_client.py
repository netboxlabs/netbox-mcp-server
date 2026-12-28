#!/usr/bin/env python3
"""
NetBox Client Library

This module provides a base class for NetBox client implementations and a REST API implementation.
"""

import abc
from typing import Any

import httpx2


class NetBoxClientBase(abc.ABC):
    """
    Abstract base class for NetBox client implementations.

    This class defines the interface for CRUD operations that can be implemented
    either via the REST API or directly via the ORM in a NetBox plugin.
    """

    @abc.abstractmethod
    def get(
        self,
        endpoint: str,
        id: int | None = None,
        params: dict[str, Any] | None = None,
        fallback_endpoint: str | None = None,
    ) -> dict[str, Any]:
        """
        Retrieve one or more objects from NetBox.

        Args:
            endpoint: The API endpoint (e.g., 'dcim/sites', 'ipam/prefixes')
            id: Optional ID to retrieve a specific object
            params: Optional query parameters for filtering
            fallback_endpoint: Optional alternative endpoint to try if primary returns 404
                               (used for NetBox version compatibility)

        Returns:
            For single object queries (with id): Returns the object dict
            For list queries (without id): Returns the full paginated response dict with:
                - count: Total number of objects matching the query
                - next: URL to next page (or null if no more pages)
                - previous: URL to previous page (or null if on first page)
                - results: Array of objects for this page
        """
        pass

    @abc.abstractmethod
    def create(self, endpoint: str, data: dict[str, Any]) -> dict[str, Any]:
        """
        Create a new object in NetBox.

        Args:
            endpoint: The API endpoint (e.g., 'dcim/sites', 'ipam/prefixes')
            data: Object data to create

        Returns:
            The created object as a dict
        """
        pass

    @abc.abstractmethod
    def update(self, endpoint: str, id: int, data: dict[str, Any]) -> dict[str, Any]:
        """
        Update an existing object in NetBox.

        Args:
            endpoint: The API endpoint (e.g., 'dcim/sites', 'ipam/prefixes')
            id: ID of the object to update
            data: Object data to update

        Returns:
            The updated object as a dict
        """
        pass

    @abc.abstractmethod
    def delete(self, endpoint: str, id: int) -> bool:
        """
        Delete an object from NetBox.

        Args:
            endpoint: The API endpoint (e.g., 'dcim/sites', 'ipam/prefixes')
            id: ID of the object to delete

        Returns:
            True if deletion was successful, False otherwise
        """
        pass

    @abc.abstractmethod
    def bulk_create(self, endpoint: str, data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """
        Create multiple objects in NetBox.

        Args:
            endpoint: The API endpoint (e.g., 'dcim/sites', 'ipam/prefixes')
            data: List of object data to create

        Returns:
            List of created objects as dicts
        """
        pass

    @abc.abstractmethod
    def bulk_update(self, endpoint: str, data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """
        Update multiple objects in NetBox.

        Args:
            endpoint: The API endpoint (e.g., 'dcim/sites', 'ipam/prefixes')
            data: List of object data to update (must include ID)

        Returns:
            List of updated objects as dicts
        """
        pass

    @abc.abstractmethod
    def bulk_delete(self, endpoint: str, ids: list[int]) -> bool:
        """
        Delete multiple objects from NetBox.

        Args:
            endpoint: The API endpoint (e.g., 'dcim/sites', 'ipam/prefixes')
            ids: List of IDs to delete

        Returns:
            True if deletion was successful, False otherwise
        """
        pass


class NetBoxRestClient(NetBoxClientBase):
    """
    NetBox client implementation using the REST API.
    """

    # # Example of how to use the client
    # client = NetBoxRestClient(
    #     url="https://netbox.example.com",
    #     token="your_api_token_here",
    #     verify_ssl=True
    # )

    # # Get all sites
    # sites = client.get("dcim/sites")
    # print(f"Found {len(sites)} sites")

    # # Get a specific site
    # site = client.get("dcim/sites", id=1)
    # print(f"Site name: {site.get('name')}")

    # # Create a new site
    # new_site = client.create("dcim/sites", {
    #     "name": "New Site",
    #     "slug": "new-site",
    #     "status": "active"
    # })
    # print(f"Created site: {new_site.get('name')} (ID: {new_site.get('id')})")

    def __init__(
        self,
        url: str,
        token: str | None,
        verify_ssl: bool = True,
        session: httpx2.Client | None = None,
        extra_headers: dict[str, str] | None = None,
    ):
        """
        Initialize the REST API client.

        Args:
            url: The base URL of the NetBox instance (e.g., 'https://netbox.example.com')
            token: API token for authentication, or None to send no credentials
            verify_ssl: Whether to verify SSL certificates
            session: Optional HTTP session to share with other clients (see with_token)
            extra_headers: Optional extra headers sent with every request, for when
                NetBox sits behind a gateway or tunnel (e.g. a ``Host`` override)
        """
        self.base_url = url.rstrip("/")
        self.api_url = f"{self.base_url}/api"
        self.token = token
        self.verify_ssl = verify_ssl
        self.session = session or httpx2.Client(verify=self.verify_ssl)
        # Extra headers go on the shared session, so clients from with_token send
        # them too. Apply JSON headers separately so the case-insensitive HTTP
        # header mapping replaces any conflicting extra headers.
        self.session.headers.update(extra_headers or {})
        self.session.headers.update(
            {
                "Content-Type": "application/json",
                "Accept": "application/json",
            }
        )
        # Sent per request instead of on the session, so clients sharing a
        # session can each use their own token.
        self.request_headers: dict[str, str] = {}
        if token:
            auth_scheme = "Bearer" if token.startswith("nbt_") else "Token"
            self.request_headers["Authorization"] = f"{auth_scheme} {token}"

    def with_token(self, token: str) -> "NetBoxRestClient":
        """
        Return a client that uses another token but shares this client's connections.

        Args:
            token: API token for the new client

        Returns:
            A NetBoxRestClient authenticated with the given token
        """
        return NetBoxRestClient(self.base_url, token, self.verify_ssl, session=self.session)

    def _request(self, method: str, url: str, **kwargs: Any) -> httpx2.Response:
        """Send a request with this client's per-request headers."""
        return self.session.request(method, url, headers=self.request_headers, **kwargs)

    def _build_url(self, endpoint: str, id: int | None = None) -> str:
        """Build the full URL for an API request."""
        endpoint = endpoint.strip("/")
        if id is not None:
            return f"{self.api_url}/{endpoint}/{id}/"
        return f"{self.api_url}/{endpoint}/"

    def get(
        self,
        endpoint: str,
        id: int | None = None,
        params: dict[str, Any] | None = None,
        fallback_endpoint: str | None = None,
    ) -> dict[str, Any]:
        """
        Retrieve one or more objects from NetBox via the REST API.

        Args:
            endpoint: The API endpoint (e.g., 'dcim/sites', 'ipam/prefixes')
            id: Optional ID to retrieve a specific object
            params: Optional query parameters for filtering
            fallback_endpoint: Optional alternative endpoint to try if primary returns 404
                               (used for NetBox version compatibility)

        Returns:
            For single object queries (with id): Returns the object dict
            For list queries (without id): Returns the full paginated response dict with:
                - count: Total number of objects matching the query
                - next: URL to next page (or null)
                - previous: URL to previous page (or null)
                - results: Array of objects for this page

        Raises:
            httpx2.HTTPStatusError: If the request fails
        """
        url = self._build_url(endpoint, id)
        response = self._request("GET", url, params=params)

        # Try fallback endpoint if primary returns 404
        if response.status_code == 404 and fallback_endpoint:
            fallback_url = self._build_url(fallback_endpoint, id)
            response = self._request("GET", fallback_url, params=params)

        response.raise_for_status()

        return response.json()

    def create(self, endpoint: str, data: dict[str, Any]) -> dict[str, Any]:
        """
        Create a new object in NetBox via the REST API.

        Args:
            endpoint: The API endpoint (e.g., 'dcim/sites', 'ipam/prefixes')
            data: Object data to create

        Returns:
            The created object as a dict

        Raises:
            httpx2.HTTPStatusError: If the request fails
        """
        url = self._build_url(endpoint)
        response = self._request("POST", url, json=data)
        response.raise_for_status()
        return response.json()

    def update(self, endpoint: str, id: int, data: dict[str, Any]) -> dict[str, Any]:
        """
        Update an existing object in NetBox via the REST API.

        Args:
            endpoint: The API endpoint (e.g., 'dcim/sites', 'ipam/prefixes')
            id: ID of the object to update
            data: Object data to update

        Returns:
            The updated object as a dict

        Raises:
            httpx2.HTTPStatusError: If the request fails
        """
        url = self._build_url(endpoint, id)
        response = self._request("PATCH", url, json=data)
        response.raise_for_status()
        return response.json()

    def delete(self, endpoint: str, id: int) -> bool:
        """
        Delete an object from NetBox via the REST API.

        Args:
            endpoint: The API endpoint (e.g., 'dcim/sites', 'ipam/prefixes')
            id: ID of the object to delete

        Returns:
            True if deletion was successful, False otherwise

        Raises:
            httpx2.HTTPStatusError: If the request fails
        """
        url = self._build_url(endpoint, id)
        response = self._request("DELETE", url)
        response.raise_for_status()
        return response.status_code == 204

    def bulk_create(self, endpoint: str, data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """
        Create multiple objects in NetBox via the REST API.

        Args:
            endpoint: The API endpoint (e.g., 'dcim/sites', 'ipam/prefixes')
            data: List of object data to create

        Returns:
            List of created objects as dicts

        Raises:
            httpx2.HTTPStatusError: If the request fails
        """
        url = self._build_url(endpoint)
        response = self._request("POST", url, json=data)
        response.raise_for_status()
        return response.json()

    def bulk_update(self, endpoint: str, data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """
        Update multiple objects in NetBox via the REST API.

        Args:
            endpoint: The API endpoint (e.g., 'dcim/sites', 'ipam/prefixes')
            data: List of object data to update (must include ID)

        Returns:
            List of updated objects as dicts

        Raises:
            httpx2.HTTPStatusError: If the request fails
        """
        url = self._build_url(endpoint)
        response = self._request("PATCH", url, json=data)
        response.raise_for_status()
        return response.json()

    def bulk_delete(self, endpoint: str, ids: list[int]) -> bool:
        """
        Delete multiple objects from NetBox via the REST API.

        Args:
            endpoint: The API endpoint (e.g., 'dcim/sites', 'ipam/prefixes')
            ids: List of IDs to delete

        Returns:
            True if deletion was successful, False otherwise

        Raises:
            httpx2.HTTPStatusError: If the request fails
        """
        url = self._build_url(endpoint)
        data = [{"id": id} for id in ids]
        response = self._request("DELETE", url, json=data)
        response.raise_for_status()
        return response.status_code == 204
