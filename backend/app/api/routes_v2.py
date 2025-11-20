from fastapi import APIRouter, HTTPException
from typing import List
from app.models.schemas_v2 import (
    SimpleProjectInput,
    SimpleAwardInput,
    ProjectResponse,
    AwardResponse,
    LinkedAwardProjectResponse,
    PersonLookupResponse,
    OrganizationLookupResponse,
    TypeResponse,
    SimplePersonInput,
    SimpleOrganizationInput,
    BulkImportRequest,
    BulkImportResult,
    DuplicateCheckResult
)
from app.services.pure_service_v2 import PureServiceV2
from app.core.pure_client_v2 import PureAPIClientV2

router = APIRouter()


@router.get("/project-types")
async def get_project_types():
    """Get all available project types from Pure."""
    try:
        client = PureAPIClientV2()
        types = await client.get_project_types()
        return types
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/award-types")
async def get_award_types():
    """Get all available award types from Pure."""
    try:
        client = PureAPIClientV2()
        types = await client.get_award_types()
        return types
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/award-identifier-types")
async def get_award_identifier_types():
    """Get all available award identifier types from Pure."""
    try:
        client = PureAPIClientV2()
        types = await client.get_award_identifier_types()
        return types
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/lookup/person", response_model=List[PersonLookupResponse])
async def lookup_person(person_input: SimplePersonInput):
    """
    Look up a person by ORCID or name.
    Returns matching persons with their organizations.
    """
    try:
        client = PureAPIClientV2()

        search_string = person_input.orcid or person_input.name
        if not search_string:
            raise HTTPException(status_code=400, detail="Must provide orcid or name")

        persons = await client.search_persons(search_string)

        results = []
        for person in persons:
            uuid = person.get("uuid")
            name_data = person.get("name", {})

            # Extract ORCID if available
            orcid = None
            for identifier in person.get("identifiers", []):
                id_type = identifier.get("type", {}).get("uri", "")
                if "orcid" in id_type.lower():
                    orcid = identifier.get("value", {}).get("value")
                    break

            # Extract organizations
            orgs = []
            for assoc in person.get("staffOrganizationAssociations", []):
                # Check if active
                period = assoc.get("period", {})
                if not period.get("endDate"):
                    org = assoc.get("organization", {})
                    if org.get("uuid"):
                        orgs.append({
                            "uuid": org["uuid"],
                            "name": org.get("name", {}).get("en_GB", "Unknown")
                        })

            # Extract workflow status
            workflow_status = person.get("workflow", {}).get("step", "unknown")

            results.append(PersonLookupResponse(
                uuid=uuid,
                first_name=name_data.get("firstName", ""),
                last_name=name_data.get("lastName", ""),
                orcid=orcid,
                organizations=orgs,
                workflow=workflow_status
            ))

        # Sort by workflow status: approved first
        def sort_key(p):
            if p.workflow == "approved":
                return 0
            elif p.workflow == "forApproval":
                return 1
            else:
                return 2

        results.sort(key=sort_key)

        return results

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/lookup/organization", response_model=List[OrganizationLookupResponse])
async def lookup_organization(org_input: SimpleOrganizationInput):
    """
    Look up an external organization by ROR ID or name.
    Returns matching organizations.
    """
    try:
        client = PureAPIClientV2()

        search_string = org_input.ror_id or org_input.name
        if not search_string:
            raise HTTPException(status_code=400, detail="Must provide ror_id or name")

        orgs = await client.search_external_organizations(search_string)

        results = []
        for org in orgs:
            # Extract ROR ID if available
            ror_id = None
            for identifier in org.get("identifiers", []):
                id_type = identifier.get("type", {}).get("uri", "")
                if "ror" in id_type.lower():
                    ror_id = identifier.get("value", {}).get("value")
                    break

            # Extract workflow status
            workflow_status = org.get("workflow", {}).get("step", "unknown")

            results.append(OrganizationLookupResponse(
                uuid=org.get("uuid"),
                name=org.get("name", {}).get("en_GB", "Unknown"),
                ror_id=ror_id,
                type=org.get("type", {}).get("term", {}).get("en_GB"),
                workflow=workflow_status
            ))

        # Sort by workflow status: approved first
        def sort_key(o):
            if o.workflow == "approved":
                return 0
            elif o.workflow == "forApproval":
                return 1
            else:
                return 2

        results.sort(key=sort_key)

        return results

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/check-duplicate/award", response_model=DuplicateCheckResult)
async def check_duplicate_award(title: str, external_id: str = None):
    """Check if an award with the given title or ID already exists."""
    try:
        service = PureServiceV2()
        identifiers = [external_id] if external_id else None
        result = await service.check_for_duplicates_award(title, identifiers)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/check-duplicate/project", response_model=DuplicateCheckResult)
async def check_duplicate_project(title: str, external_id: str = None):
    """Check if a project with the given title or ID already exists."""
    try:
        service = PureServiceV2()
        identifiers = [external_id] if external_id else None
        result = await service.check_for_duplicates_project(title, identifiers)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/projects", response_model=ProjectResponse)
async def create_project(project_input: SimpleProjectInput, check_duplicates: bool = True):
    """Create a new project in Pure."""
    try:
        service = PureServiceV2()
        result = await service.create_project(project_input, check_duplicates)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/awards", response_model=AwardResponse)
async def create_award(award_input: SimpleAwardInput, check_duplicates: bool = True):
    """Create a new award in Pure."""
    try:
        service = PureServiceV2()
        result = await service.create_award(award_input, check_duplicates)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/awards-and-projects", response_model=LinkedAwardProjectResponse)
async def create_award_and_project(
    award_input: SimpleAwardInput,
    project_input: SimpleProjectInput = None,
    link: bool = True,
    check_duplicates: bool = True
):
    """
    Create an award and optionally a project, then link them.

    Workflow:
    1. Create the award first
    2. Create the project (if provided)
    3. Link the award to the project via award cluster
    """
    try:
        service = PureServiceV2()
        result = await service.create_award_and_project(
            award_input,
            project_input,
            link,
            check_duplicates
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/bulk-import", response_model=BulkImportResult)
async def bulk_import(request: BulkImportRequest):
    """
    Bulk import multiple award-project pairs.

    Useful for importing a list of awards and projects from a single funder.
    Supports duplicate checking and can skip existing entries.
    """
    try:
        service = PureServiceV2()
        result = await service.bulk_import(request)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "api_version": "v2"}
