import httpx
from typing import Optional, Dict, Any, List
from app.core.config import settings


class PureAPIClient:
    """Client for interacting with the Pure API."""

    def __init__(self, api_url: Optional[str] = None, api_key: Optional[str] = None):
        self.api_url = (api_url or settings.pure_api_url).rstrip('/')
        self.api_key = api_key or settings.pure_api_key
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
        url = f"{self.api_url}/{endpoint.lstrip('/')}"

        async with httpx.AsyncClient() as client:
            response = await client.request(
                method=method,
                url=url,
                headers=self.headers,
                params=params,
                json=json_data,
                timeout=30.0
            )
            response.raise_for_status()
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

    # Lookup methods

    async def get_project_types(self) -> List[Dict[str, Any]]:
        """Get available project types from Pure."""
        result = await self.get("project-types")
        return result.get("items", [])

    async def search_persons(
        self,
        orcid: Optional[str] = None,
        name: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Search for persons in Pure by ORCID or name."""
        params = {"size": limit}

        if orcid:
            params["orcids.orcid"] = orcid
        elif name:
            params["q"] = name
        else:
            raise ValueError("Either orcid or name must be provided")

        result = await self.get("persons", params=params)
        return result.get("items", [])

    async def get_person_organizations(self, person_uuid: str) -> List[Dict[str, Any]]:
        """Get organization affiliations for a person."""
        person = await self.get(f"persons/{person_uuid}")

        # Extract staff organization affiliations
        staff_orgs = person.get("staffOrganizationAssociations", [])

        # Filter for active affiliations and department-type organizations
        active_departments = []
        for assoc in staff_orgs:
            if assoc.get("period", {}).get("endDate") is None:  # Active affiliation
                org = assoc.get("organizationalUnit", {})
                if "Department" in org.get("type", {}).get("term", {}).get("en_GB", ""):
                    active_departments.append(org)

        return active_departments

    async def search_external_organizations(
        self,
        ror_id: Optional[str] = None,
        name: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Search for external organizations by ROR ID or name."""
        params = {"size": limit}

        if ror_id:
            params["ids.value"] = ror_id
        elif name:
            params["q"] = name
        else:
            raise ValueError("Either ror_id or name must be provided")

        result = await self.get("external-organizations", params=params)
        return result.get("items", [])

    async def create_project(self, project_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new project in Pure."""
        return await self.post("projects", project_data)

    async def create_award(self, award_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new award (project with funding) in Pure."""
        return await self.post("projects", award_data)

    async def link_award_to_project(
        self,
        award_uuid: str,
        project_uuid: str
    ) -> Dict[str, Any]:
        """Link an award to a project via the related projects field."""
        # Get the current award
        award = await self.get(f"projects/{award_uuid}")

        # Add the project to relatedProjects if not already there
        related_projects = award.get("relatedProjects", [])

        # Check if already linked
        if not any(rp.get("uuid") == project_uuid for rp in related_projects):
            related_projects.append({
                "uuid": project_uuid
            })
            award["relatedProjects"] = related_projects

            # Update the award
            return await self.put(f"projects/{award_uuid}", award)

        return award
