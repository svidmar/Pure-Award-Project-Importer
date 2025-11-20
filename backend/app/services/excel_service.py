import pandas as pd
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
from io import BytesIO
from app.models.import_session import (
    ImportSession,
    ImportRowData,
    RowStatus,
    ImportSessionResponse
)
from app.core.pure_client_v2 import PureAPIClientV2
from app.core.logging_config import get_logger

logger = get_logger("excel_service")


class ExcelImportService:
    """Service for handling Excel import operations."""

    def __init__(self):
        # Store sessions in memory (in production, use Redis or database)
        self.sessions: Dict[str, ImportSession] = {}

    def suggest_column_mappings(self, columns: List[str]) -> Dict[str, str]:
        """Suggest column mappings based on common column names."""
        mappings = {}

        # Common patterns for mapping
        patterns = {
            "award_title": ["award title", "title", "award_title", "grant title", "grant_title"],
            "award_short_title": ["acronym", "short title", "award acronym", "short_title"],
            "award_description": ["description", "abstract", "award description", "summary"],
            "award_type": ["award type", "award_type"],
            "project_type": ["project type", "project_type"],
            "internal_id": ["internal id", "internal_id", "project id"],
            "external_id": ["external id", "external_id", "grant id", "award id"],
            "award_date": ["award date", "grant date", "date granted", "award_date"],
            "pi_name": ["pi", "principal investigator", "pi name", "lead", "pi_name"],
            "pi_orcid": ["pi orcid", "orcid", "pi_orcid"],
            "pi_aauid": ["pi aauid", "aauid", "pi_aauid", "pi aau id"],
            "coi_names": ["co-investigators", "cois", "co investigators", "coi", "coi_names"],
            "coi_aauids": ["coi aauids", "coi aauid", "coi_aauids", "coi aau ids"],
            "funder_name": ["funder", "funding agency", "funder name", "sponsor", "funder_name"],
            "funder_ror": ["funder ror", "ror", "ror id", "funder_ror"],
            "funding_amount": ["amount", "funding amount", "grant amount", "funding", "funding_amount"],
            "currency": ["currency"],
            "start_date": ["start date", "start", "project start", "start_date"],
            "end_date": ["end date", "end", "project end", "end_date"],
            "project_title": ["project title", "project name", "project_title"],
            "collaborative": ["collaborative", "collaboration", "multi-party"],
            "collaborator_names": ["collaborators", "partners", "collaborator_names"],
            "collaborator_rors": ["collaborator rors", "collaborator ror", "partner rors", "collaborator_rors"]
        }

        # Normalize column names for matching
        for col in columns:
            col_lower = col.lower().strip()
            for field, patterns_list in patterns.items():
                if col_lower in patterns_list and field not in mappings:
                    mappings[field] = col
                    break

        return mappings

    async def _try_match_person(self, name: Optional[str], orcid: Optional[str], aauid: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Try to automatically match a person in Pure.

        Priority order:
        1. AAUID (most reliable for AAU persons)
        2. ORCID (most reliable internationally)
        3. Name (fallback)

        If only IDs are provided (no name), matching will still work.
        """
        if not name and not orcid and not aauid:
            return None

        try:
            client = PureAPIClientV2()

            # Try AAUID first (most reliable for AAU persons)
            if aauid:
                logger.debug(f"Searching for person by AAUID: {aauid}")
                results = await client.search_persons(aauid, size=5)
                if results:
                    # AAUID is unique, first match should be correct
                    result = results[0]
                    name_data = result.get("name", {})
                    matched_name = f"{name_data.get('firstName', '')} {name_data.get('lastName', '')}".strip()
                    logger.debug(f"Found person by AAUID: {matched_name}")
                    return {
                        "uuid": result.get("uuid"),
                        "name": matched_name or name or "Unknown"  # Use input name as fallback
                    }

            # Try ORCID second (most reliable internationally)
            if orcid:
                logger.debug(f"Searching for person by ORCID: {orcid}")
                results = await client.search_persons(orcid, size=5)
                if results:
                    # Return first match with ORCID
                    for result in results:
                        # Extract ORCID from identifiers
                        result_orcid = None
                        for identifier in result.get("identifiers", []):
                            id_type = identifier.get("type", {}).get("uri", "")
                            if "orcid" in id_type.lower():
                                result_orcid = identifier.get("value", {}).get("value")
                                break

                        if result_orcid == orcid:
                            name_data = result.get("name", {})
                            matched_name = f"{name_data.get('firstName', '')} {name_data.get('lastName', '')}".strip()
                            logger.debug(f"Found person by ORCID: {matched_name}")
                            return {
                                "uuid": result.get("uuid"),
                                "name": matched_name or name or "Unknown"  # Use input name as fallback
                            }

            # Try name search (only if name is provided)
            if name:
                logger.debug(f"Searching for person by name: {name}")
                results = await client.search_persons(name, size=5)
                if results:
                    # Return best match (first result)
                    result = results[0]
                    name_data = result.get("name", {})
                    matched_name = f"{name_data.get('firstName', '')} {name_data.get('lastName', '')}".strip()
                    logger.debug(f"Found person by name: {matched_name}")
                    return {
                        "uuid": result.get("uuid"),
                        "name": matched_name
                    }
        except Exception as e:
            logger.warning(f"Error matching person: {e}")

        return None

    async def _try_match_organization(self, name: Optional[str], ror: Optional[str]) -> Optional[Dict[str, Any]]:
        """
        Try to automatically match an organization in Pure.

        Priority order:
        1. ROR ID (most reliable)
        2. Name (fallback)

        If only ROR is provided (no name), matching will still work.
        """
        if not name and not ror:
            return None

        try:
            client = PureAPIClientV2()

            # Try ROR first (most reliable)
            if ror:
                # Clean up ROR - extract just the ID part if it's a full URL
                ror_id = ror
                if "ror.org/" in ror:
                    ror_id = ror.split("ror.org/")[-1]

                logger.debug(f"Searching for organization by ROR: {ror} (ID: {ror_id})")
                results = await client.search_external_organizations(ror_id, size=5)
                if results:
                    # First try to find exact ROR match
                    for result in results:
                        # Extract ROR from identifiers
                        result_ror = None
                        for identifier in result.get("identifiers", []):
                            id_type = identifier.get("type", {}).get("uri", "")
                            if "ror" in id_type.lower():
                                result_ror = identifier.get("value", {}).get("value")
                                # Also check if the value itself contains the ROR
                                if not result_ror:
                                    result_ror = identifier.get("value")
                                break

                        # Check if ROR matches (handle both full URL and ID-only formats)
                        ror_matches = False
                        if result_ror:
                            result_ror_id = result_ror.split("ror.org/")[-1] if "ror.org/" in str(result_ror) else result_ror
                            ror_matches = (result_ror_id == ror_id) or (result_ror == ror)

                        if ror_matches:
                            org_name = result.get("name")
                            if isinstance(org_name, dict):
                                org_name = org_name.get("en_GB", org_name.get("da_DK", "Unknown"))
                            logger.debug(f"Found organization by exact ROR match: {org_name}")
                            return {
                                "uuid": result.get("uuid"),
                                "name": org_name or name or "Unknown"
                            }

                    # If no exact ROR match found, trust Pure's search and use first result
                    result = results[0]
                    org_name = result.get("name")
                    if isinstance(org_name, dict):
                        org_name = org_name.get("en_GB", org_name.get("da_DK", "Unknown"))
                    logger.debug(f"Found organization by ROR search (first result): {org_name}")
                    return {
                        "uuid": result.get("uuid"),
                        "name": org_name or name or "Unknown"
                    }

            # Try name search (only if name is provided)
            if name:
                logger.debug(f"Searching for organization by name: {name}")
                results = await client.search_external_organizations(name, size=5)
                if results:
                    # Return best match (first result)
                    result = results[0]
                    org_name = result.get("name")
                    if isinstance(org_name, dict):
                        org_name = org_name.get("en_GB", org_name.get("da_DK", "Unknown"))
                    logger.debug(f"Found organization by name: {org_name}")
                    return {
                        "uuid": result.get("uuid"),
                        "name": org_name
                    }
        except Exception as e:
            logger.warning(f"Error matching organization: {e}")

        return None

    async def parse_excel_file(
        self,
        file_content: bytes,
        filename: str
    ) -> ImportSessionResponse:
        """Parse an Excel file and create an import session."""

        # Read Excel file
        df = pd.read_excel(BytesIO(file_content))

        # Generate session ID
        session_id = str(uuid.uuid4())

        # Suggest column mappings
        suggested_mappings = self.suggest_column_mappings(df.columns.tolist())

        # Create rows
        rows = []
        for idx, row in df.iterrows():
            # Convert row to dict and handle NaN values
            raw_data = row.to_dict()
            for key, value in raw_data.items():
                if pd.isna(value):
                    raw_data[key] = None

            # Create import row with suggested mappings
            row_data = ImportRowData(
                row_index=idx,
                raw_data=raw_data,
                award_title=str(raw_data.get(suggested_mappings.get("award_title", ""), ""))
            )

            # Apply suggested mappings
            if "award_short_title" in suggested_mappings:
                row_data.award_short_title = raw_data.get(suggested_mappings["award_short_title"])

            if "award_description" in suggested_mappings:
                row_data.award_description = raw_data.get(suggested_mappings["award_description"])

            if "award_type" in suggested_mappings:
                award_type = raw_data.get(suggested_mappings["award_type"])
                if pd.notna(award_type) and award_type:
                    row_data.award_type_uri = str(award_type)

            if "project_type" in suggested_mappings:
                project_type = raw_data.get(suggested_mappings["project_type"])
                if pd.notna(project_type) and project_type:
                    row_data.project_type_uri = str(project_type)

            # Shared IDs for both award and project
            if "internal_id" in suggested_mappings:
                internal_id = raw_data.get(suggested_mappings["internal_id"])
                if pd.notna(internal_id) and internal_id:
                    internal_id_str = str(internal_id)
                    row_data.award_internal_id = internal_id_str
                    row_data.project_internal_id = internal_id_str

            if "external_id" in suggested_mappings:
                external_id = raw_data.get(suggested_mappings["external_id"])
                if pd.notna(external_id) and external_id:
                    external_id_str = str(external_id)
                    row_data.award_external_id = external_id_str
                    row_data.project_external_id = external_id_str

            if "award_date" in suggested_mappings:
                award_date = raw_data.get(suggested_mappings["award_date"])
                if pd.notna(award_date):
                    row_data.award_date = str(award_date)

            if "pi_name" in suggested_mappings:
                row_data.pi_name = raw_data.get(suggested_mappings["pi_name"])

            if "pi_orcid" in suggested_mappings:
                row_data.pi_orcid = raw_data.get(suggested_mappings["pi_orcid"])

            if "pi_aauid" in suggested_mappings:
                row_data.pi_aauid = raw_data.get(suggested_mappings["pi_aauid"])

            # Auto-match PI
            pi_match = await self._try_match_person(row_data.pi_name, row_data.pi_orcid, row_data.pi_aauid)
            if pi_match:
                row_data.pi_uuid = pi_match["uuid"]
                row_data.pi_name = pi_match["name"]

            if "funder_name" in suggested_mappings:
                row_data.funder_name = raw_data.get(suggested_mappings["funder_name"])

            if "funder_ror" in suggested_mappings:
                row_data.funder_ror = raw_data.get(suggested_mappings["funder_ror"])

            # Auto-match funder
            funder_match = await self._try_match_organization(row_data.funder_name, row_data.funder_ror)
            if funder_match:
                row_data.funder_uuid = funder_match["uuid"]
                row_data.funder_name = funder_match["name"]

            if "funding_amount" in suggested_mappings:
                try:
                    amount = raw_data.get(suggested_mappings["funding_amount"])
                    if pd.notna(amount):
                        row_data.funding_amount = float(amount)
                except (ValueError, TypeError):
                    pass

            if "currency" in suggested_mappings:
                currency = raw_data.get(suggested_mappings["currency"])
                if currency:
                    row_data.currency = str(currency)

            if "start_date" in suggested_mappings:
                start_date = raw_data.get(suggested_mappings["start_date"])
                if pd.notna(start_date):
                    row_data.start_date = str(start_date)

            if "end_date" in suggested_mappings:
                end_date = raw_data.get(suggested_mappings["end_date"])
                if pd.notna(end_date):
                    row_data.end_date = str(end_date)

            if "project_title" in suggested_mappings:
                row_data.project_title = raw_data.get(suggested_mappings["project_title"])

            if "collaborative" in suggested_mappings:
                collab = raw_data.get(suggested_mappings["collaborative"])
                if pd.notna(collab):
                    row_data.collaborative = str(collab).lower() in ["yes", "true", "1", "y"]

            # Parse CoI AAUIDs (comma-separated)
            coi_aauids = []
            if "coi_aauids" in suggested_mappings:
                coi_aauid_str = raw_data.get(suggested_mappings["coi_aauids"])
                if pd.notna(coi_aauid_str):
                    coi_aauids = [c.strip() for c in str(coi_aauid_str).split(",") if c.strip()]

            # Parse CoI names (comma-separated)
            coi_names = []
            if "coi_names" in suggested_mappings:
                coi_str = raw_data.get(suggested_mappings["coi_names"])
                if pd.notna(coi_str):
                    coi_names = [c.strip() for c in str(coi_str).split(",") if c.strip()]

            # Match CoIs - handle both names and AAUIDs
            # Determine the max count between names and AAUIDs
            max_cois = max(len(coi_names), len(coi_aauids))

            for idx in range(max_cois):
                coi_name = coi_names[idx] if idx < len(coi_names) else None
                coi_aauid = coi_aauids[idx] if idx < len(coi_aauids) else None

                # Try to match using name and/or AAUID
                coi_match = await self._try_match_person(coi_name, None, coi_aauid)
                if coi_match:
                    row_data.coi_uuids.append(coi_match["uuid"])
                    row_data.coi_names.append(coi_match["name"])
                    if coi_aauid:
                        row_data.coi_aauids.append(coi_aauid)
                else:
                    # Keep unmatched for manual resolution
                    if coi_name:
                        row_data.coi_names.append(coi_name)
                    if coi_aauid:
                        row_data.coi_aauids.append(coi_aauid)
                        # If we have AAUID but no name, add placeholder
                        if not coi_name:
                            row_data.coi_names.append(f"AAUID: {coi_aauid}")

            # Parse collaborator names and RORs (comma-separated) and auto-match
            collab_names = []
            collab_rors = []

            if "collaborator_names" in suggested_mappings:
                collab_str = raw_data.get(suggested_mappings["collaborator_names"])
                if pd.notna(collab_str):
                    collab_names = [c.strip() for c in str(collab_str).split(",") if c.strip()]

            if "collaborator_rors" in suggested_mappings:
                ror_str = raw_data.get(suggested_mappings["collaborator_rors"])
                if pd.notna(ror_str):
                    collab_rors = [r.strip() for r in str(ror_str).split(",") if r.strip()]

            # Match collaborators - handle both names and RORs
            max_collabs = max(len(collab_names), len(collab_rors))
            for idx in range(max_collabs):
                collab_name = collab_names[idx] if idx < len(collab_names) else None
                collab_ror = collab_rors[idx] if idx < len(collab_rors) else None

                collab_match = await self._try_match_organization(collab_name, collab_ror)
                if collab_match:
                    row_data.collaborator_uuids.append(collab_match["uuid"])
                    row_data.collaborator_names.append(collab_match["name"])
                    if collab_ror:
                        row_data.collaborator_rors.append(collab_ror)
                else:
                    # Keep unmatched for manual resolution
                    if collab_name:
                        row_data.collaborator_names.append(collab_name)
                    if collab_ror:
                        row_data.collaborator_rors.append(collab_ror)
                        if not collab_name:
                            row_data.collaborator_names.append(f"ROR: {collab_ror}")

            rows.append(row_data)

        # Create session
        session = ImportSession(
            session_id=session_id,
            filename=filename,
            uploaded_at=datetime.now().isoformat(),
            rows=rows,
            total_rows=len(rows),
            column_mappings=suggested_mappings
        )

        # Store session
        self.sessions[session_id] = session

        return ImportSessionResponse(
            session_id=session_id,
            filename=filename,
            total_rows=len(rows),
            rows=rows,
            suggested_mappings=suggested_mappings
        )

    def get_session(self, session_id: str) -> Optional[ImportSession]:
        """Get an import session by ID."""
        return self.sessions.get(session_id)

    def update_row(
        self,
        session_id: str,
        row_index: int,
        updates: Dict[str, Any]
    ) -> Optional[ImportRowData]:
        """Update a row in an import session."""
        session = self.sessions.get(session_id)
        if not session:
            return None

        for row in session.rows:
            if row.row_index == row_index:
                # Update fields
                for key, value in updates.items():
                    if hasattr(row, key):
                        setattr(row, key, value)

                # Re-validate
                self._validate_row(row)
                return row

        return None

    def validate_session(self, session_id: str) -> ImportSession:
        """Validate all rows in a session."""
        session = self.sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")

        valid_count = 0
        invalid_count = 0

        for row in session.rows:
            self._validate_row(row)
            if row.status == RowStatus.VALID:
                valid_count += 1
            elif row.status == RowStatus.INVALID:
                invalid_count += 1

        session.valid_rows = valid_count
        session.invalid_rows = invalid_count

        return session

    def _validate_row(self, row: ImportRowData) -> None:
        """Validate a single row."""
        errors = []

        # Required fields for award
        if not row.award_title:
            errors.append("Award title is required")

        if not row.award_type_uri:
            errors.append("Award type must be selected")

        # PI can be identified by UUID, name, ORCID, or AAUID
        if not row.pi_uuid and not row.pi_name and not row.pi_orcid and not row.pi_aauid:
            errors.append("Principal Investigator is required (name, ORCID, AAUID, or UUID)")

        # Funder can be identified by UUID, name, or ROR
        if not row.funder_uuid and not row.funder_name and not row.funder_ror:
            errors.append("Funder is required (name, ROR, or UUID)")

        if row.funding_amount is None or row.funding_amount <= 0:
            errors.append("Funding amount must be greater than 0")

        if not row.award_date:
            errors.append("Award date is required")

        # If project should be created
        if row.project_title:
            if not row.project_type_uri:
                errors.append("Project type must be selected")

        row.validation_errors = errors
        row.status = RowStatus.INVALID if errors else RowStatus.VALID

    def delete_session(self, session_id: str) -> bool:
        """Delete an import session."""
        if session_id in self.sessions:
            del self.sessions[session_id]
            return True
        return False


# Global instance
excel_service = ExcelImportService()
