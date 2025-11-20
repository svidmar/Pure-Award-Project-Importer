from typing import Dict, Any, List, Optional, Tuple
import json
from app.core.pure_client_v2 import PureAPIClientV2
from app.models.schemas_v2 import (
    SimpleProjectInput,
    SimpleAwardInput,
    SimplePersonInput,
    SimpleOrganizationInput,
    ProjectResponse,
    AwardResponse,
    LinkedAwardProjectResponse,
    DuplicateCheckResult,
    BulkImportRequest,
    BulkImportResult,
    PersonAssociationInput,
    FundingInput,
    PeriodInput,
    IdentifierInput
)
from app.core.logging_config import get_logger

logger = get_logger("pure_service")


class PureServiceV2:
    """Service layer for Pure operations using new API."""

    def __init__(self):
        self.client = PureAPIClientV2()

    async def check_for_duplicates_award(
        self,
        title: str,
        identifiers: Optional[List[str]] = None
    ) -> DuplicateCheckResult:
        """Check if an award already exists."""
        duplicates = await self.client.find_duplicate_awards(title, identifiers)

        if duplicates:
            return DuplicateCheckResult(
                is_duplicate=True,
                matches=[
                    {
                        "uuid": d.get("uuid"),
                        "title": d.get("title", {}).get("en_GB", ""),
                        "portal_url": d.get("portalUrl")
                    }
                    for d in duplicates
                ],
                match_reason="Found matching title or identifier"
            )

        return DuplicateCheckResult(is_duplicate=False, matches=[])

    async def check_for_duplicates_project(
        self,
        title: str,
        identifiers: Optional[List[str]] = None
    ) -> DuplicateCheckResult:
        """Check if a project already exists."""
        duplicates = await self.client.find_duplicate_projects(title, identifiers)

        if duplicates:
            return DuplicateCheckResult(
                is_duplicate=True,
                matches=[
                    {
                        "uuid": d.get("uuid"),
                        "title": d.get("title", {}).get("en_GB", ""),
                        "portal_url": d.get("portalUrl")
                    }
                    for d in duplicates
                ],
                match_reason="Found matching title or identifier"
            )

        return DuplicateCheckResult(is_duplicate=False, matches=[])

    async def resolve_person(
        self,
        person_input: SimplePersonInput
    ) -> Tuple[str, List[str]]:
        """
        Resolve a person to UUID and their organization UUIDs.
        Returns: (person_uuid, [org_uuids])
        """
        if person_input.uuid:
            # Already have UUID, get their orgs
            logger.debug(f"Fetching person data for UUID: {person_input.uuid}")
            person = await self.client.get_person(person_input.uuid)
            logger.debug(f"Person data keys: {person.keys() if person else 'None'}")
            logger.debug(f"staffOrganizationAssociations count: {len(person.get('staffOrganizationAssociations', []))}")
            org_uuids = self._extract_org_uuids(person)
            logger.debug(f"Extracted org UUIDs: {org_uuids}")
            return person_input.uuid, org_uuids

        # Search by AAUID, ORCID, or name (in that priority order)
        search_string = person_input.aauid or person_input.orcid or person_input.name
        if not search_string:
            raise ValueError("Person must have aauid, orcid, name, or uuid")

        persons = await self.client.search_persons(search_string)

        if not persons:
            raise ValueError(f"Could not find person: {search_string}")

        # Use first match
        person = persons[0]
        person_uuid = person.get("uuid")
        logger.debug(f"Person from search - staffOrganizationAssociations count: {len(person.get('staffOrganizationAssociations', []))}")
        org_uuids = self._extract_org_uuids(person)
        logger.debug(f"Extracted org UUIDs from search: {org_uuids}")

        return person_uuid, org_uuids

    def _extract_org_uuids(self, person: Dict[str, Any]) -> List[str]:
        """Extract organization UUIDs from person data (only active associations)."""
        from datetime import datetime
        org_uuids = []

        # Get from staff organization associations
        associations = person.get("staffOrganizationAssociations", [])
        logger.debug(f"Processing {len(associations)} staff organization associations")

        for idx, assoc in enumerate(associations):
            # Check if active (no end date, or end date is far in future, or after today)
            period = assoc.get("period", {})
            end_date_str = period.get("endDate")

            is_active = False
            if end_date_str is None:
                # No end date = active
                is_active = True
            else:
                # Parse end date and check if it's in the far future (e.g., year > 3000)
                # or if it's after today
                try:
                    # Pure uses dates like 4712-12-31 to indicate "no end date"
                    end_date = datetime.fromisoformat(end_date_str.replace('Z', '+00:00'))
                    if end_date.year > 3000:
                        # Far future date = indefinite/active
                        is_active = True
                    elif end_date.date() >= datetime.now().date():
                        # End date in future or today = active
                        is_active = True
                except Exception as e:
                    logger.warning(f"    Error parsing date {end_date_str}: {e}")

            logger.debug(f"  Assoc {idx}: endDate={end_date_str}, active={is_active}")

            if is_active:
                org = assoc.get("organization")
                if org and org.get("uuid"):
                    org_uuid = org["uuid"]
                    org_uuids.append(org_uuid)
                    logger.debug(f"    Added org UUID: {org_uuid}")

        logger.debug(f"Total active orgs extracted: {len(org_uuids)}")
        return org_uuids

    async def resolve_organization(
        self,
        org_input: SimpleOrganizationInput,
        external: bool = True
    ) -> str:
        """
        Resolve an organization to its UUID.
        external=True searches external orgs, False searches internal orgs.
        """
        if org_input.uuid:
            return org_input.uuid

        search_string = org_input.ror_id or org_input.name
        if not search_string:
            raise ValueError("Organization must have ror_id, name, or uuid")

        if external:
            orgs = await self.client.search_external_organizations(search_string)
        else:
            orgs = await self.client.search_organizations(search_string)

        if not orgs:
            raise ValueError(f"Could not find organization: {search_string}")

        return orgs[0].get("uuid")

    def _build_pure_award_data(
        self,
        award_input: SimpleAwardInput,
        pi_uuid: str,
        pi_org_uuids: List[str],
        coi_data: List[Tuple[str, List[str]]],
        funder_uuid: str,
        collab_org_uuids: List[str]  # External organization UUIDs only
    ) -> Dict[str, Any]:
        """Build the Pure API award data structure matching award_example.json exactly."""

        # Build in exact order from award_example.json (starting line 2)
        pure_data = {}

        # 0. typeDiscriminator (line 2 in example)
        pure_data["typeDiscriminator"] = "AwardManagementAward"

        # 1. awardHolders (line 10 in example)
        award_holders = []

        # PI
        pi_orgs = [{"systemName": "Organization", "uuid": org_uuid} for org_uuid in pi_org_uuids]
        award_holders.append({
            "typeDiscriminator": "InternalAwardHolderAssociation",
            "role": {"uri": "/dk/atira/pure/award/roles/award/pi"},
            "person": {"systemName": "Person", "uuid": pi_uuid},
            "organizations": pi_orgs
        })

        # CoIs
        for coi_uuid, coi_org_uuids in coi_data:
            coi_orgs = [{"systemName": "Organization", "uuid": org_uuid} for org_uuid in coi_org_uuids]
            award_holders.append({
                "typeDiscriminator": "InternalAwardHolderAssociation",
                "role": {"uri": "/dk/atira/pure/award/roles/award/coi"},
                "person": {"systemName": "Person", "uuid": coi_uuid},
                "organizations": coi_orgs
            })

        pure_data["awardHolders"] = award_holders

        # 2. awardDate (line 53 in example)
        pure_data["awardDate"] = award_input.award_date.isoformat()

        # 3. collaborators (line 88 in example, optional - external only)
        if award_input.collaborative and collab_org_uuids:
            collaborators = []
            for idx, org_uuid in enumerate(collab_org_uuids):
                collaborators.append({
                    "typeDiscriminator": "ExternalCollaboratorAssociation",
                    "leadCollaborator": idx == 0,  # First one is lead
                    "externalOrganization": {
                        "systemName": "ExternalOrganization",
                        "uuid": org_uuid
                    }
                })
            pure_data["collaborators"] = collaborators

        # 4. descriptions (line 126 in example, optional)
        if award_input.description:
            pure_data["descriptions"] = [{
                "value": {"en_GB": award_input.description},
                "type": {"uri": "/dk/atira/pure/award/descriptions/awarddescription"}
            }]

        # 5. actualPeriod (line 140 in example, optional)
        if award_input.start_date or award_input.end_date:
            period = {}
            if award_input.start_date:
                period["startDate"] = award_input.start_date.isoformat()
            if award_input.end_date:
                period["endDate"] = award_input.end_date.isoformat()
            pure_data["actualPeriod"] = period

        # 6. identifiers (line 144 in example, optional)
        identifiers = []
        if award_input.internal_id:
            identifiers.append({
                "typeDiscriminator": "ClassifiedId",
                "id": award_input.internal_id,
                "type": {"uri": "/dk/atira/pure/upm/classifiedsource/projectid"}
            })
        if award_input.external_id:
            identifiers.append({
                "typeDiscriminator": "ClassifiedId",
                "id": award_input.external_id,
                "type": {"uri": "/dk/atira/pure/upm/classifiedsource/externalprojectid"}
            })
        if identifiers:
            pure_data["identifiers"] = identifiers

        # 7. fundings (line 153 in example)
        funding = {
            "typeDiscriminator": "AwardFinancialFundingAssociation",
            "funder": {
                "systemName": "ExternalOrganization",
                "uuid": funder_uuid
            },
            "fundingProjectScheme": "",
            "visibility": {
                "key": "FREE"
            },
            "awardedAmount": {
                "currency": award_input.currency,
                "value": str(award_input.funding_amount)
            }
        }

        # Add fundingCollaborators if collaborative (line 165 in example - external only)
        if award_input.collaborative and collab_org_uuids:
            funding_collaborators = []
            for org_uuid in collab_org_uuids:
                funding_collaborators.append({
                    "typeDiscriminator": "AwardExternalFinancialFundingCollaboratorAssociation",
                    "collaborator": {
                        "systemName": "ExternalOrganization",
                        "uuid": org_uuid
                    }
                })
            funding["fundingCollaborators"] = funding_collaborators

        pure_data["fundings"] = [funding]

        # 8. organizations (line 184 in example)
        all_org_uuids = set(pi_org_uuids)
        for _, coi_orgs in coi_data:
            all_org_uuids.update(coi_orgs)
        pure_data["organizations"] = [{"systemName": "Organization", "uuid": uuid} for uuid in all_org_uuids]

        # 9. managingOrganization (line 206 in example)
        if pi_org_uuids:
            pure_data["managingOrganization"] = {"systemName": "Organization", "uuid": pi_org_uuids[0]}

        # 10. title (line 210 in example)
        pure_data["title"] = {"en_GB": award_input.title}

        # 10b. shortTitle (acronym)
        if award_input.short_title:
            pure_data["shortTitle"] = {"en_GB": award_input.short_title}

        # 11. type (line 213 in example)
        pure_data["type"] = {"uri": award_input.type_uri}

        # 12. visibility (line 220 in example)
        pure_data["visibility"] = {"key": "FREE"}

        return pure_data

    def _build_pure_project_data(
        self,
        project_input: SimpleProjectInput,
        pi_uuid: str,
        pi_org_uuids: List[str],
        coi_data: List[Tuple[str, List[str]]],
        collab_org_uuids: List[str]
    ) -> Dict[str, Any]:
        """Build the Pure API project data structure matching project_example.json exactly."""

        # Build in exact order from project_example.json (starting line 2)
        pure_data = {}

        # 0. typeDiscriminator (line 2 in example)
        pure_data["typeDiscriminator"] = "AwardManagementProject"

        # 1. participants (line 14 in example)
        participants = []

        # PI
        pi_orgs = [{"systemName": "Organization", "uuid": org_uuid} for org_uuid in pi_org_uuids]
        participants.append({
            "typeDiscriminator": "InternalParticipantAssociation",
            "role": {"uri": "/dk/atira/pure/upmproject/roles/upmproject/pi"},
            "person": {"systemName": "Person", "uuid": pi_uuid},
            "organizations": pi_orgs
        })

        # CoIs
        for coi_uuid, coi_org_uuids in coi_data:
            coi_orgs = [{"systemName": "Organization", "uuid": org_uuid} for org_uuid in coi_org_uuids]
            participants.append({
                "typeDiscriminator": "InternalParticipantAssociation",
                "role": {"uri": "/dk/atira/pure/upmproject/roles/upmproject/coi"},
                "person": {"systemName": "Person", "uuid": coi_uuid},
                "organizations": coi_orgs
            })

        pure_data["participants"] = participants

        # 1b. collaborators (external organizations, optional)
        if project_input.collaborative and collab_org_uuids:
            collaborators = []
            for idx, org_uuid in enumerate(collab_org_uuids):
                collaborators.append({
                    "typeDiscriminator": "ExternalCollaboratorAssociation",
                    "leadCollaborator": idx == 0,  # First one is lead
                    "externalOrganization": {
                        "systemName": "ExternalOrganization",
                        "uuid": org_uuid
                    }
                })
            pure_data["collaborators"] = collaborators

        # 2. descriptions (line 57 in example, optional)
        if project_input.description:
            pure_data["descriptions"] = [{
                "value": {"en_GB": project_input.description},
                "type": {"uri": "/dk/atira/pure/upmproject/descriptions/projectdescription"}
            }]

        # 3. period (line 92 in example, optional)
        if project_input.start_date or project_input.end_date:
            period = {}
            if project_input.start_date:
                period["startDate"] = project_input.start_date.isoformat()
            if project_input.end_date:
                period["endDate"] = project_input.end_date.isoformat()
            pure_data["period"] = period

        # 4. identifiers (line 96 in example, optional)
        identifiers = []
        if project_input.internal_id:
            identifiers.append({
                "typeDiscriminator": "ClassifiedId",
                "id": project_input.internal_id,
                "type": {"uri": "/dk/atira/pure/upm/classifiedsource/projectid"}
            })
        if project_input.external_id:
            identifiers.append({
                "typeDiscriminator": "ClassifiedId",
                "id": project_input.external_id,
                "type": {"uri": "/dk/atira/pure/upm/classifiedsource/externalprojectid"}
            })
        if identifiers:
            pure_data["identifiers"] = identifiers

        # 5. organizations (line 131 in example)
        all_org_uuids = set(pi_org_uuids)
        for _, coi_orgs in coi_data:
            all_org_uuids.update(coi_orgs)
        pure_data["organizations"] = [{"systemName": "Organization", "uuid": uuid} for uuid in all_org_uuids]

        # 6. managingOrganization (line 153 in example)
        if pi_org_uuids:
            pure_data["managingOrganization"] = {"systemName": "Organization", "uuid": pi_org_uuids[0]}

        # 7. title (line 157 in example)
        pure_data["title"] = {"en_GB": project_input.title}

        # 7b. shortTitle (acronym)
        if project_input.short_title:
            pure_data["shortTitle"] = {"en_GB": project_input.short_title}

        # 8. type (line 160 in example)
        pure_data["type"] = {"uri": project_input.type_uri}

        # 9. visibility (line 167 in example)
        pure_data["visibility"] = {"key": "FREE"}

        return pure_data

    async def create_award(
        self,
        award_input: SimpleAwardInput,
        check_duplicates: bool = True
    ) -> AwardResponse:
        """Create an award in Pure."""

        # Check for duplicates
        duplicate_check = None
        if check_duplicates:
            # Include both internal and external IDs for duplicate detection
            identifiers = []
            if award_input.internal_id:
                identifiers.append(award_input.internal_id)
            if award_input.external_id:
                identifiers.append(award_input.external_id)

            duplicate_check = await self.check_for_duplicates_award(
                award_input.title,
                identifiers if identifiers else None
            )

            if duplicate_check.is_duplicate:
                logger.warning(f"DUPLICATE DETECTED: Award '{award_input.title}' already exists")
                logger.warning(f"  Matches found: {len(duplicate_check.matches)}")
                for match in duplicate_check.matches:
                    logger.warning(f"    - {match['title']} (UUID: {match['uuid']})")
                    logger.debug(f"      URL: {match.get('portal_url', 'N/A')}")
                return AwardResponse(
                    uuid="",
                    title=award_input.title,
                    type=award_input.type_uri,
                    funding_amount=award_input.funding_amount,
                    status="skipped",
                    duplicate_check=duplicate_check
                )

        # Resolve PI
        pi_uuid, pi_org_uuids = await self.resolve_person(award_input.principal_investigator)

        # Resolve CoIs
        coi_data = []
        for coi in award_input.co_investigators or []:
            coi_uuid, coi_org_uuids = await self.resolve_person(coi)
            coi_data.append((coi_uuid, coi_org_uuids))

        # Resolve funder (external organization)
        funder_uuid = await self.resolve_organization(award_input.funder, external=True)

        # Resolve collaborating organizations (external only)
        collab_org_uuids = []
        for org in award_input.collaborating_organizations or []:
            org_uuid = await self.resolve_organization(org, external=True)
            collab_org_uuids.append(org_uuid)

        # Build Pure data structure
        pure_data = self._build_pure_award_data(
            award_input,
            pi_uuid,
            pi_org_uuids,
            coi_data,
            funder_uuid,
            collab_org_uuids
        )

        # Log the payload for debugging
        logger.info(f"Creating award: {award_input.title}")
        logger.debug("Pure API payload:")
        logger.debug(json.dumps(pure_data, indent=2, default=str))

        # Create the award
        try:
            result = await self.client.create_award(pure_data)
        except Exception as e:
            logger.error(f"ERROR creating award: {e}")
            logger.debug(f"Payload was: {json.dumps(pure_data, indent=2, default=str)}")
            raise

        return AwardResponse(
            uuid=result.get("uuid"),
            title=award_input.title,
            type=award_input.type_uri,
            funding_amount=award_input.funding_amount,
            pure_url=result.get("portalUrl"),
            duplicate_check=duplicate_check
        )

    async def create_project(
        self,
        project_input: SimpleProjectInput,
        check_duplicates: bool = True
    ) -> ProjectResponse:
        """Create a project in Pure."""

        # Check for duplicates
        duplicate_check = None
        if check_duplicates:
            # Include both internal and external IDs for duplicate detection
            identifiers = []
            if project_input.internal_id:
                identifiers.append(project_input.internal_id)
            if project_input.external_id:
                identifiers.append(project_input.external_id)

            duplicate_check = await self.check_for_duplicates_project(
                project_input.title,
                identifiers if identifiers else None
            )

            if duplicate_check.is_duplicate:
                logger.warning(f"DUPLICATE DETECTED: Project '{project_input.title}' already exists")
                logger.warning(f"  Matches found: {len(duplicate_check.matches)}")
                for match in duplicate_check.matches:
                    logger.warning(f"    - {match['title']} (UUID: {match['uuid']})")
                    logger.debug(f"      URL: {match.get('portal_url', 'N/A')}")
                return ProjectResponse(
                    uuid="",
                    title=project_input.title,
                    type=project_input.type_uri,
                    status="skipped",
                    duplicate_check=duplicate_check
                )

        # Resolve PI
        pi_uuid, pi_org_uuids = await self.resolve_person(project_input.principal_investigator)

        # Resolve CoIs
        coi_data = []
        for coi in project_input.co_investigators or []:
            coi_uuid, coi_org_uuids = await self.resolve_person(coi)
            coi_data.append((coi_uuid, coi_org_uuids))

        # Resolve collaborating organizations
        collab_org_uuids = []
        for org in project_input.collaborating_organizations or []:
            org_uuid = await self.resolve_organization(org, external=True)
            collab_org_uuids.append(org_uuid)

        # Build Pure data structure
        pure_data = self._build_pure_project_data(
            project_input,
            pi_uuid,
            pi_org_uuids,
            coi_data,
            collab_org_uuids
        )

        # Log the payload for debugging
        logger.info(f"Creating project: {project_input.title}")
        logger.debug("Pure API payload:")
        logger.debug(json.dumps(pure_data, indent=2, default=str))

        # Create the project
        try:
            result = await self.client.create_project(pure_data)
        except Exception as e:
            logger.error(f"ERROR creating project: {e}")
            logger.debug(f"Payload was: {json.dumps(pure_data, indent=2, default=str)}")
            raise

        return ProjectResponse(
            uuid=result.get("uuid"),
            title=project_input.title,
            type=project_input.type_uri,
            pure_url=result.get("portalUrl"),
            duplicate_check=duplicate_check
        )

    async def create_award_and_project(
        self,
        award_input: SimpleAwardInput,
        project_input: Optional[SimpleProjectInput] = None,
        link: bool = True,
        check_duplicates: bool = True
    ) -> LinkedAwardProjectResponse:
        """
        Create an award, optionally a project, and link them.

        Workflow:
        1. Create award
        2. Create project (if provided)
        3. Link them via award cluster (if link=True)
        """

        # Step 1: Create award
        award = await self.create_award(award_input, check_duplicates)

        if award.status == "skipped":
            return LinkedAwardProjectResponse(
                award=award,
                project=None,
                linked=False,
                status="skipped"
            )

        # Step 2: Create project if provided
        project = None
        if project_input:
            project = await self.create_project(project_input, check_duplicates)

            if project.status == "skipped":
                return LinkedAwardProjectResponse(
                    award=award,
                    project=project,
                    linked=False,
                    status="partial"
                )

        # Step 3: Link them
        linked = False
        if link and project and award.uuid and project.uuid:
            try:
                logger.debug(f"Attempting to link award {award.uuid} to project {project.uuid}")
                await self.client.link_award_to_project_via_cluster(
                    award.uuid,
                    project.uuid
                )
                linked = True
                logger.info(f"Successfully linked award to project")
            except Exception as e:
                # Log error but don't fail - award and project were created
                import traceback
                logger.error(f"Could not link award to project: {e}")
                logger.debug(f"Traceback: {traceback.format_exc()}")

        return LinkedAwardProjectResponse(
            award=award,
            project=project,
            linked=linked
        )

    async def bulk_import(
        self,
        request: BulkImportRequest
    ) -> BulkImportResult:
        """
        Bulk import multiple award-project pairs.
        Useful for importing a list from a funder.
        """

        total = len(request.pairs)
        created = 0
        skipped = 0
        failed = 0
        results = []
        errors = []

        for idx, pair in enumerate(request.pairs):
            try:
                result = await self.create_award_and_project(
                    award_input=pair.award,
                    project_input=pair.project,
                    link=pair.link,
                    check_duplicates=request.check_duplicates
                )

                results.append(result)

                if result.status == "success":
                    created += 1
                elif result.status == "skipped" or result.status == "partial":
                    skipped += 1

            except Exception as e:
                failed += 1
                errors.append({
                    "index": idx,
                    "award_title": pair.award.title,
                    "error": str(e)
                })

                # Add failed result
                results.append(LinkedAwardProjectResponse(
                    award=AwardResponse(
                        uuid="",
                        title=pair.award.title,
                        type=pair.award.type_uri,
                        status="failed"
                    ),
                    project=None,
                    linked=False,
                    status="failed"
                ))

        return BulkImportResult(
            total=total,
            created=created,
            skipped=skipped,
            failed=failed,
            results=results,
            errors=errors
        )
