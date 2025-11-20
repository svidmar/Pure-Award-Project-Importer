from fastapi import APIRouter, HTTPException, UploadFile, File
from typing import List, Optional
from app.models.schemas import (
    ProjectInput,
    AwardInput,
    ProjectResponse,
    AwardResponse,
    LinkedAwardProjectResponse,
    PersonLookupResponse,
    OrganizationLookupResponse,
    ProjectTypeResponse,
    PersonInput,
    OrganizationInput,
    AwardWithProjectRequest
)
from app.services.pure_service import PureService
from app.core.pure_client import PureAPIClient

router = APIRouter()


@router.get("/project-types", response_model=List[ProjectTypeResponse])
async def get_project_types():
    """Get all available project types from Pure."""
    try:
        client = PureAPIClient()
        types = await client.get_project_types()

        return [
            ProjectTypeResponse(
                uri=t.get("uri"),
                term=t.get("term", {}).get("en_GB", "Unknown")
            )
            for t in types
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/lookup/person", response_model=List[PersonLookupResponse])
async def lookup_person(person_input: PersonInput):
    """
    Look up a person by ORCID or name.
    Returns matching persons with their active departments.
    """
    try:
        client = PureAPIClient()

        # Search for persons
        if person_input.orcid:
            persons = await client.search_persons(orcid=person_input.orcid)
        elif person_input.name:
            persons = await client.search_persons(name=person_input.name)
        else:
            raise HTTPException(status_code=400, detail="Must provide orcid or name")

        # Get departments for each person
        results = []
        for person in persons:
            uuid = person.get("uuid")
            name_data = person.get("name", {})
            orcid = None

            # Extract ORCID if available
            for identifier in person.get("orcids", []):
                if identifier.get("type", {}).get("uri") == "/dk/atira/pure/person/orcidid":
                    orcid = identifier.get("orcid")
                    break

            # Get departments
            departments = await client.get_person_organizations(uuid)

            results.append(PersonLookupResponse(
                uuid=uuid,
                first_name=name_data.get("firstName", ""),
                last_name=name_data.get("lastName", ""),
                orcid=orcid,
                active_departments=[
                    {
                        "uuid": dept.get("uuid"),
                        "name": dept.get("name", {}).get("en_GB", "Unknown")
                    }
                    for dept in departments
                ]
            ))

        return results

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/lookup/organization", response_model=List[OrganizationLookupResponse])
async def lookup_organization(org_input: OrganizationInput):
    """
    Look up an external organization by ROR ID or name.
    Returns matching organizations.
    """
    try:
        client = PureAPIClient()

        # Search for organizations
        if org_input.ror_id:
            orgs = await client.search_external_organizations(ror_id=org_input.ror_id)
        elif org_input.name:
            orgs = await client.search_external_organizations(name=org_input.name)
        else:
            raise HTTPException(status_code=400, detail="Must provide ror_id or name")

        results = []
        for org in orgs:
            # Extract ROR ID if available
            ror_id = None
            for identifier in org.get("ids", []):
                if "ror" in identifier.get("type", {}).get("uri", "").lower():
                    ror_id = identifier.get("value", {}).get("value")
                    break

            results.append(OrganizationLookupResponse(
                uuid=org.get("uuid"),
                name=org.get("name", {}).get("en_GB", "Unknown"),
                ror_id=ror_id,
                type=org.get("type", {}).get("term", {}).get("en_GB")
            ))

        return results

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/projects", response_model=ProjectResponse)
async def create_project(project_input: ProjectInput):
    """Create a new project in Pure."""
    try:
        service = PureService()
        result = await service.create_project(project_input)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/awards", response_model=AwardResponse)
async def create_award(award_input: AwardInput):
    """Create a new award in Pure."""
    try:
        service = PureService()
        result = await service.create_award(award_input)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/awards-with-project", response_model=LinkedAwardProjectResponse)
async def create_award_with_project(request: AwardWithProjectRequest):
    """
    Create an award and optionally a related project, then link them.
    """
    try:
        service = PureService()
        result = await service.create_award_and_link_to_project(
            request.award_input,
            request.project_input
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}
