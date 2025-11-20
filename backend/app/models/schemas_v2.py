from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import date
from enum import Enum


# Input models matching new Pure API structure

class LocalizedString(BaseModel):
    """Localized string value."""
    value: str
    locale: str = "en_GB"


class IdentifierInput(BaseModel):
    """Identifier input."""
    value: str
    type_uri: Optional[str] = None  # URI of identifier type


class PeriodInput(BaseModel):
    """Period with start and end dates."""
    start_date: Optional[date] = Field(None, alias="startDate")
    end_date: Optional[date] = Field(None, alias="endDate")

    class Config:
        populate_by_name = True


class PersonAssociationInput(BaseModel):
    """Person association with role."""
    person_uuid: str
    role_uri: Optional[str] = None  # Role type URI
    affiliation_uuids: Optional[List[str]] = []  # Organization UUIDs


class OrganizationReferenceInput(BaseModel):
    """Reference to an organization."""
    uuid: str


class ExternalOrganizationInput(BaseModel):
    """External organization reference."""
    uuid: str


class FundingInput(BaseModel):
    """Funding information."""
    funder_uuid: str  # External organization UUID
    amount: Optional[float] = None
    currency: str = "DKK"


class ProjectInput(BaseModel):
    """Input model for creating a project in new Pure API."""
    title: str
    acronym: Optional[str] = None  # Short title
    type_uri: str  # URI of project type

    # Descriptions
    descriptions: Optional[List[Dict[str, Any]]] = []

    # People
    participants: List[PersonAssociationInput] = []

    # Organizations
    managing_organization_uuid: Optional[str] = None
    organizations: Optional[List[Dict[str, Any]]] = []
    co_managing_organizations: Optional[List[str]] = []
    external_organizations: Optional[List[str]] = []

    # Collaborators
    collaborators: Optional[List[Dict[str, Any]]] = []

    # Dates
    period: Optional[PeriodInput] = None

    # Identifiers
    identifiers: Optional[List[IdentifierInput]] = []

    # Other
    nature_types: Optional[List[str]] = []
    visibility_key: Optional[str] = "FREE"


class AwardInput(BaseModel):
    """Input model for creating an award in new Pure API."""
    title: str
    acronym: Optional[str] = None  # Short title
    type_uri: str  # URI of award type

    # Award-specific
    award_date: date

    # Descriptions
    descriptions: Optional[List[Dict[str, Any]]] = []

    # People (award holders)
    award_holders: List[PersonAssociationInput] = []

    # Organizations
    managing_organization_uuid: Optional[str] = None
    organizations: Optional[List[Dict[str, Any]]] = []
    co_managing_organizations: Optional[List[str]] = []
    external_organizations: Optional[List[str]] = []

    # Collaborators
    collaborators: Optional[List[Dict[str, Any]]] = []

    # Dates
    expected_period: Optional[PeriodInput] = None
    actual_period: Optional[PeriodInput] = None

    # Funding
    fundings: List[FundingInput] = []
    total_awarded_amount: Optional[Dict[str, Any]] = None

    # Identifiers
    identifiers: Optional[List[IdentifierInput]] = []

    # Other
    nature_types: Optional[List[str]] = []
    visibility_key: Optional[str] = "FREE"


# Simplified input for UI

class SimplePersonInput(BaseModel):
    """Simplified person input for UI."""
    orcid: Optional[str] = None
    aauid: Optional[str] = None  # AAU internal ID
    name: Optional[str] = None
    uuid: Optional[str] = None
    role: str = "PRINCIPAL_INVESTIGATOR"  # or CO_INVESTIGATOR


class SimpleOrganizationInput(BaseModel):
    """Simplified organization input for UI."""
    ror_id: Optional[str] = None
    name: Optional[str] = None
    uuid: Optional[str] = None


class SimpleProjectInput(BaseModel):
    """Simplified input for creating a project (from UI)."""
    type_uri: str
    title: str
    short_title: Optional[str] = None
    description: Optional[str] = None
    internal_id: Optional[str] = None  # Project ID (internal)
    external_id: Optional[str] = None  # External Project ID

    # People
    principal_investigator: SimplePersonInput
    co_investigators: Optional[List[SimplePersonInput]] = []

    # Dates
    start_date: Optional[date] = None
    end_date: Optional[date] = None

    # Collaboration
    collaborative: bool = False
    collaborating_organizations: Optional[List[SimpleOrganizationInput]] = []


class SimpleAwardInput(BaseModel):
    """Simplified input for creating an award (from UI)."""
    type_uri: str
    title: str
    short_title: Optional[str] = None
    description: Optional[str] = None
    internal_id: Optional[str] = None  # Project ID (internal)
    external_id: Optional[str] = None  # External Project ID

    # People
    principal_investigator: SimplePersonInput
    co_investigators: Optional[List[SimplePersonInput]] = []

    # Dates
    award_date: date
    start_date: Optional[date] = None
    end_date: Optional[date] = None

    # Collaboration
    collaborative: bool = False
    collaborating_organizations: Optional[List[SimpleOrganizationInput]] = []

    # Award-specific
    funder: SimpleOrganizationInput
    funding_amount: float
    currency: str = "DKK"


# Bulk import models

class BulkAwardProjectPair(BaseModel):
    """A pair of award and project to be created together."""
    award: SimpleAwardInput
    project: Optional[SimpleProjectInput] = None
    link: bool = True  # Whether to link them


class BulkImportRequest(BaseModel):
    """Request for bulk import of awards and projects."""
    pairs: List[BulkAwardProjectPair]
    check_duplicates: bool = True
    skip_on_duplicate: bool = True


# Response models

class DuplicateCheckResult(BaseModel):
    """Result of duplicate check."""
    is_duplicate: bool
    matches: List[Dict[str, Any]] = []
    match_reason: Optional[str] = None


class ProjectResponse(BaseModel):
    """Response model for created project."""
    uuid: str
    title: str
    type: str
    status: str = "success"
    pure_url: Optional[str] = None
    duplicate_check: Optional[DuplicateCheckResult] = None


class AwardResponse(BaseModel):
    """Response model for created award."""
    uuid: str
    title: str
    type: str
    funding_amount: Optional[float] = None
    status: str = "success"
    pure_url: Optional[str] = None
    duplicate_check: Optional[DuplicateCheckResult] = None


class LinkedAwardProjectResponse(BaseModel):
    """Response model for linked award and project."""
    award: AwardResponse
    project: Optional[ProjectResponse] = None
    linked: bool
    status: str = "success"


class BulkImportResult(BaseModel):
    """Result of bulk import operation."""
    total: int
    created: int
    skipped: int
    failed: int
    results: List[LinkedAwardProjectResponse]
    errors: List[Dict[str, str]] = []


# Lookup response models

class PersonLookupResponse(BaseModel):
    """Response model for person lookup."""
    uuid: str
    first_name: str
    last_name: str
    orcid: Optional[str] = None
    organizations: List[Dict[str, Any]] = []
    workflow: Optional[str] = None  # e.g. "approved", "forApproval", etc.


class OrganizationLookupResponse(BaseModel):
    """Response model for organization lookup."""
    uuid: str
    name: str
    ror_id: Optional[str] = None
    type: Optional[str] = None
    workflow: Optional[str] = None  # e.g. "approved", "forApproval", etc.


class TypeResponse(BaseModel):
    """Response model for types (project, award, etc)."""
    uri: str
    term: str
