import httpx
from typing import Optional, Dict, Any, List, Tuple
from app.core.config import settings


class PureAPIClientV2:
    """Client for interacting with the new Pure API (v6+)."""

    def __init__(
        self,
        api_url: Optional[str] = None,
        api_key: Optional[str] = None,
        basic_auth: Optional[Tuple[str, str]] = None
    ):
        # Use provided values or get from settings based on environment
        self.api_url = (api_url or settings.get_active_api_url()).rstrip('/')

        # Remove /ws/api suffix if present and add it back
        if self.api_url.endswith('/ws/api'):
            self.base_url = self.api_url
        else:
            self.base_url = f"{self.api_url}/ws/api"

        self.api_key = api_key or settings.get_active_api_key()
        self.basic_auth = basic_auth or settings.get_basic_auth()

        self.headers = {
            "api-key": self.api_key,
            "Accept": "application/json",
            "Content-Type": "application/json"
        }

    async def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        json_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Make an HTTP request to the Pure API."""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"

        # Prepare request kwargs
        request_kwargs = {
            "method": method,
            "url": url,
            "headers": self.headers,
            "params": params,
            "json": json_data,
            "timeout": 30.0
        }

        # Add basic auth if configured (for staging)
        if self.basic_auth:
            request_kwargs["auth"] = self.basic_auth

        async with httpx.AsyncClient() as client:
            response = await client.request(**request_kwargs)
            response.raise_for_status()

            # Handle empty responses
            if response.status_code == 204 or not response.content:
                return {}

            return response.json()

    async def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """GET request to Pure API."""
        return await self._request("GET", endpoint, params=params)

    async def post(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """POST request to Pure API."""
        return await self._request("POST", endpoint, json_data=data)

    async def put(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """PUT request to Pure API."""
        return await self._request("PUT", endpoint, json_data=data)

    # Duplicate Detection

    async def search_awards(
        self,
        search_string: Optional[str] = None,
        uuids: Optional[List[str]] = None,
        size: int = 20
    ) -> List[Dict[str, Any]]:
        """Search for awards using the search endpoint."""
        query = {
            "size": size,
            "offset": 0
        }

        if search_string:
            query["searchString"] = search_string
        if uuids:
            query["uuids"] = uuids

        result = await self.post("awards/search", query)
        return result.get("items", [])

    async def search_projects(
        self,
        search_string: Optional[str] = None,
        uuids: Optional[List[str]] = None,
        size: int = 20
    ) -> List[Dict[str, Any]]:
        """Search for projects using the search endpoint."""
        query = {
            "size": size,
            "offset": 0
        }

        if search_string:
            query["searchString"] = search_string
        if uuids:
            query["uuids"] = uuids

        result = await self.post("projects/search", query)
        return result.get("items", [])

    async def find_duplicate_awards(
        self,
        title: str,
        identifiers: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Find potential duplicate awards by title or identifiers.
        Returns list of matching awards.
        """
        duplicates = []

        # Search by title
        title_matches = await self.search_awards(search_string=title, size=10)
        for award in title_matches:
            # Title structure: {"en_GB": "Title text"}
            award_title = award.get("title", {}).get("en_GB", "")
            if award_title.lower() == title.lower():
                duplicates.append(award)

        # Search by identifiers if provided
        if identifiers:
            for identifier_value in identifiers:
                matches = await self.search_awards(search_string=identifier_value, size=10)
                for award in matches:
                    # Check if any identifier matches
                    award_ids = award.get("identifiers", [])
                    for aid in award_ids:
                        # New structure: {"typeDiscriminator": "ClassifiedId", "id": "..."}
                        if aid.get("id") == identifier_value:
                            if award not in duplicates:
                                duplicates.append(award)
                            break

        return duplicates

    async def find_duplicate_projects(
        self,
        title: str,
        identifiers: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Find potential duplicate projects by title or identifiers.
        Returns list of matching projects.
        """
        duplicates = []

        # Search by title
        title_matches = await self.search_projects(search_string=title, size=10)
        for project in title_matches:
            # Title structure: {"en_GB": "Title text"}
            project_title = project.get("title", {}).get("en_GB", "")
            if project_title.lower() == title.lower():
                duplicates.append(project)

        # Search by identifiers if provided
        if identifiers:
            for identifier_value in identifiers:
                matches = await self.search_projects(search_string=identifier_value, size=10)
                for project in matches:
                    # Check if any identifier matches
                    project_ids = project.get("identifiers", [])
                    for pid in project_ids:
                        # New structure: {"typeDiscriminator": "ClassifiedId", "id": "..."}
                        if pid.get("id") == identifier_value:
                            if project not in duplicates:
                                duplicates.append(project)
                            break

        return duplicates

    # Lookup methods

    async def get_project_types(self) -> List[Dict[str, Any]]:
        """Get available project types from Pure."""
        result = await self.get("projects/allowed-types")
        return result.get("classifications", [])

    async def get_award_types(self) -> List[Dict[str, Any]]:
        """Get available award types from Pure."""
        result = await self.get("awards/allowed-types")
        return result.get("classifications", [])

    async def get_award_identifier_types(self) -> List[Dict[str, Any]]:
        """Get available award identifier types from Pure."""
        result = await self.get("awards/allowed-classified-identifier-types")
        return result.get("classifications", [])

    async def search_persons(
        self,
        search_string: str,
        size: int = 10
    ) -> List[Dict[str, Any]]:
        """Search for persons in Pure."""
        query = {
            "searchString": search_string,
            "size": size,
            "offset": 0
        }
        result = await self.post("persons/search", query)
        return result.get("items", [])

    async def get_person(self, uuid: str) -> Dict[str, Any]:
        """Get a person by UUID."""
        return await self.get(f"persons/{uuid}")

    async def search_external_organizations(
        self,
        search_string: str,
        size: int = 10
    ) -> List[Dict[str, Any]]:
        """Search for external organizations."""
        query = {
            "searchString": search_string,
            "size": size,
            "offset": 0
        }
        result = await self.post("external-organizations/search", query)
        return result.get("items", [])

    async def search_organizations(
        self,
        search_string: str,
        size: int = 10
    ) -> List[Dict[str, Any]]:
        """Search for internal organizations."""
        query = {
            "searchString": search_string,
            "size": size,
            "offset": 0
        }
        result = await self.post("organizations/search", query)
        return result.get("items", [])

    # Creation methods

    async def create_award(self, award_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new award in Pure."""
        return await self.put("awards", award_data)

    async def create_project(self, project_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new project in Pure."""
        return await self.put("projects", project_data)

    async def get_award(self, uuid: str) -> Dict[str, Any]:
        """Get an award by UUID."""
        return await self.get(f"awards/{uuid}")

    async def get_project(self, uuid: str) -> Dict[str, Any]:
        """Get a project by UUID."""
        return await self.get(f"projects/{uuid}")

    async def get_project_award_clusters(self, project_uuid: str) -> List[Dict[str, Any]]:
        """Get award clusters for a project."""
        result = await self.get(f"projects/{project_uuid}/award-clusters")
        return result.get("items", [])

    async def link_award_to_project_via_cluster(
        self,
        award_uuid: str,
        project_uuid: str
    ) -> Dict[str, Any]:
        """
        Link an award to a project.

        In the new Pure API, awards and projects are linked via award clusters.
        When you create an award, it may automatically create a cluster.
        This method ensures the project is associated with the award's cluster.
        """
        # Get the award to find its cluster
        award = await self.get_award(award_uuid)
        award_cluster = award.get("cluster")

        if not award_cluster:
            # Award doesn't have a cluster yet - this might happen
            # In this case, we need to check if there's another way to link
            # For now, raise an error
            raise ValueError(f"Award {award_uuid} does not have an associated cluster")

        cluster_uuid = award_cluster.get("uuid")

        # Get the project and update its award clusters
        project = await self.get_project(project_uuid)

        award_clusters = project.get("awardClusters", [])

        # Check if cluster is already linked
        if not any(ac.get("uuid") == cluster_uuid for ac in award_clusters):
            award_clusters.append({
                "systemName": "AwardCluster",
                "uuid": cluster_uuid
            })
            project["awardClusters"] = award_clusters

            # Update the project - PUT requires same structure as GET
            return await self.put(f"projects/{project_uuid}", project)

        return project
