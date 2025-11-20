from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from enum import Enum


class RowStatus(str, Enum):
    """Status of each row in the import."""
    PENDING = "pending"
    VALID = "valid"
    INVALID = "invalid"
    CREATING = "creating"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


class ImportRowData(BaseModel):
    """Data for a single row in the import."""
    row_index: int

    # Raw data from Excel
    raw_data: Dict[str, Any]

    # Mapped/resolved data
    award_type_uri: Optional[str] = None
    award_title: str
    award_short_title: Optional[str] = None
    award_description: Optional[str] = None
    award_internal_id: Optional[str] = None  # Project ID (internal)
    award_external_id: Optional[str] = None  # External Project ID
    award_date: Optional[str] = None

    project_type_uri: Optional[str] = None
    project_title: Optional[str] = None
    project_short_title: Optional[str] = None
    project_description: Optional[str] = None
    project_internal_id: Optional[str] = None  # Project ID (internal)
    project_external_id: Optional[str] = None  # External Project ID

    # Resolved persons
    pi_uuid: Optional[str] = None
    pi_name: Optional[str] = None
    pi_orcid: Optional[str] = None
    pi_aauid: Optional[str] = None

    coi_uuids: List[str] = []
    coi_names: List[str] = []
    coi_aauids: List[str] = []

    # Resolved organizations
    funder_uuid: Optional[str] = None
    funder_name: Optional[str] = None
    funder_ror: Optional[str] = None

    funding_amount: Optional[float] = None
    currency: str = "DKK"

    collaborator_uuids: List[str] = []
    collaborator_names: List[str] = []
    collaborator_rors: List[str] = []

    # Dates
    start_date: Optional[str] = None
    end_date: Optional[str] = None

    collaborative: bool = False

    # Validation
    status: RowStatus = RowStatus.PENDING
    validation_errors: List[str] = []

    # Results (after creation)
    award_uuid: Optional[str] = None
    project_uuid: Optional[str] = None
    error_message: Optional[str] = None


class ImportSession(BaseModel):
    """Represents an import session."""
    session_id: str
    filename: str
    uploaded_at: str
    rows: List[ImportRowData]
    total_rows: int
    valid_rows: int = 0
    invalid_rows: int = 0

    # Column mappings (which Excel column maps to which field)
    column_mappings: Dict[str, str] = {}


class ImportSessionResponse(BaseModel):
    """Response when creating an import session."""
    session_id: str
    filename: str
    total_rows: int
    rows: List[ImportRowData]
    suggested_mappings: Dict[str, str] = {}


class BulkCreateRequest(BaseModel):
    """Request to bulk create from import session."""
    session_id: str
    check_duplicates: bool = True
    skip_on_duplicate: bool = True
    create_awards: bool = True  # Whether to create awards
    create_projects: bool = True  # Whether to create projects
    link_award_to_project: bool = True  # Whether to link (only if both are created)
    selected_rows: Optional[List[int]] = None  # If provided, only create these row indices


class BulkCreateProgress(BaseModel):
    """Progress update for bulk creation."""
    session_id: str
    total: int
    processed: int
    created: int
    skipped: int
    failed: int
    current_row: Optional[int] = None
    status: str  # "processing", "completed", "failed"
