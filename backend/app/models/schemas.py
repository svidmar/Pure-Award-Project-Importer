from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import date


class PersonInput(BaseModel):
    """Input model for person (PI or CoI)."""
    orcid: Optional[str] = None
    name: Optional[str] = None
    uuid: Optional[str] = None  # If already resolved


class OrganizationInput(BaseModel):
    """Input model for organization (funder or collaborator)."""
    ror_id: Optional[str] = None
    name: Optional[str] = None
    uuid: Optional[str] = None  # If already resolved


class ProjectInput(BaseModel):
    """Input model for creating a project."""
    type_uri: str = Field(..., description="URI of the project type")
    title: str
    short_title: Optional[str] = None
    description: Optional[str] = None
    external_id: Optional[str] = None

    # People
    principal_investigator: PersonInput
    co_investigators: Optional[List[PersonInput]] = []

    # Dates
    start_date: Optional[date] = None
    end_date: Optional[date] = None

    # Collaboration
    collaborative: bool = False
    collaborating_organizations: Optional[List[OrganizationInput]] = []


class AwardInput(BaseModel):
    """Input model for creating an award (project with funding)."""
    # Inherits all project fields
    type_uri: str = Field(..., description="URI of the project type")
    title: str
    short_title: Optional[str] = None
    description: Optional[str] = None
    external_id: Optional[str] = None

    # People
    principal_investigator: PersonInput
    co_investigators: Optional[List[PersonInput]] = []

    # Dates
    award_date: date
    start_date: Optional[date] = None
    end_date: Optional[date] = None

    # Collaboration
    collaborative: bool = False
    collaborating_organizations: Optional[List[OrganizationInput]] = []

    # Award-specific fields
    funder: OrganizationInput
    funding_amount: float
    currency: str = "DKK"  # Default to Danish Krone, can be changed


class ProjectResponse(BaseModel):
    """Response model for created project."""
    uuid: str
    title: str
    type: str
    status: str = "success"
    pure_url: Optional[str] = None


class AwardResponse(BaseModel):
    """Response model for created award."""
    uuid: str
    title: str
    type: str
    funding_amount: float
    status: str = "success"
    pure_url: Optional[str] = None


class LinkedAwardProjectResponse(BaseModel):
    """Response model for linked award and project."""
    award: AwardResponse
    project: ProjectResponse
    linked: bool
    status: str = "success"


class PersonLookupResponse(BaseModel):
    """Response model for person lookup."""
    uuid: str
    first_name: str
    last_name: str
    orcid: Optional[str] = None
    active_departments: List[Dict] = []


class OrganizationLookupResponse(BaseModel):
    """Response model for organization lookup."""
    uuid: str
    name: str
    ror_id: Optional[str] = None
    type: Optional[str] = None


class ProjectTypeResponse(BaseModel):
    """Response model for project types."""
    uri: str
    term: str


class MappingTemplate(BaseModel):
    """Template for mapping source data to Pure fields."""
    source_format: str  # "csv", "json", "excel"
    field_mappings: Dict[str, str]  # source_field -> pure_field
    default_values: Optional[Dict[str, Any]] = {}


class AwardWithProjectRequest(BaseModel):
    """Request model for creating an award with optional project."""
    award_input: AwardInput
    project_input: Optional[ProjectInput] = None
