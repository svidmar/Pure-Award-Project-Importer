from typing import Dict, Any, List, Optional, Tuple
from app.core.pure_client import PureAPIClient
from app.models.schemas import (
    ProjectInput,
    AwardInput,
    PersonInput,
    OrganizationInput,
    ProjectResponse,
    AwardResponse,
    LinkedAwardProjectResponse
)


class PureService:
    """Service layer for Pure operations."""

    def __init__(self):
        self.client = PureAPIClient()

    async def resolve_person(self, person_input: PersonInput) -> Tuple[str, List[Dict[str, Any]]]:
        """
        Resolve a person to their UUID and active departments.
        Returns: (person_uuid, list_of_departments)
        """
        if person_input.uuid:
            # Already have UUID, just get departments
            departments = await self.client.get_person_organizations(person_input.uuid)
            return person_input.uuid, departments

        # Search by ORCID first (more reliable)
        if person_input.orcid:
            persons = await self.client.search_persons(orcid=person_input.orcid)
        elif person_input.name:
            persons = await self.client.search_persons(name=person_input.name)
        else:
            raise ValueError("Person must have orcid, name, or uuid")

        if not persons:
            raise ValueError(f"Could not find person: {person_input.orcid or person_input.name}")

        # Use first match
        person_uuid = persons[0].get("uuid")
        departments = await self.client.get_person_organizations(person_uuid)

        return person_uuid, departments

    async def resolve_organization(self, org_input: OrganizationInput) -> str:
        """
        Resolve an organization to its UUID.
        Returns: organization_uuid
        """
        if org_input.uuid:
            return org_input.uuid

        # Search by ROR ID first (more reliable)
        if org_input.ror_id:
            orgs = await self.client.search_external_organizations(ror_id=org_input.ror_id)
        elif org_input.name:
            orgs = await self.client.search_external_organizations(name=org_input.name)
        else:
            raise ValueError("Organization must have ror_id, name, or uuid")

        if not orgs:
            raise ValueError(f"Could not find organization: {org_input.ror_id or org_input.name}")

        return orgs[0].get("uuid")

    def _build_pure_project_data(
        self,
        project_input: ProjectInput,
        pi_uuid: str,
        pi_departments: List[Dict[str, Any]],
        coi_uuids: List[str],
        collab_org_uuids: List[str]
    ) -> Dict[str, Any]:
        """Build the Pure API project data structure."""

        # Start with basic project data
        pure_data = {
            "type": {
                "uri": project_input.type_uri
            },
            "title": {
                "en_GB": project_input.title
            }
        }

        # Add short title if provided
        if project_input.short_title:
            pure_data["acronym"] = project_input.short_title

        # Add description if provided
        if project_input.description:
            pure_data["description"] = {
                "en_GB": project_input.description
            }

        # Add external ID if provided
        if project_input.external_id:
            pure_data["ids"] = [{
                "value": {"value": project_input.external_id},
                "type": {"uri": "/dk/atira/pure/project/id/externalid"}
            }]

        # Add project period
        if project_input.start_date or project_input.end_date:
            period = {}
            if project_input.start_date:
                period["startDate"] = project_input.start_date.isoformat()
            if project_input.end_date:
                period["endDate"] = project_input.end_date.isoformat()
            pure_data["period"] = period

        # Add participants (PI and CoIs)
        participants = []

        # Principal Investigator
        participants.append({
            "role": {
                "uri": "/dk/atira/pure/project/roles/role1"  # PI role
            },
            "person": {
                "uuid": pi_uuid
            }
        })

        # Co-Investigators
        for coi_uuid in coi_uuids:
            participants.append({
                "role": {
                    "uri": "/dk/atira/pure/project/roles/role2"  # CoI role
                },
                "person": {
                    "uuid": coi_uuid
                }
            })

        pure_data["participants"] = participants

        # Managing organization (PI's department)
        if pi_departments:
            pure_data["managingOrganization"] = {
                "uuid": pi_departments[0].get("uuid")
            }

        # Collaborating organizations
        if project_input.collaborative and collab_org_uuids:
            pure_data["participatingOrganizations"] = [
                {"uuid": org_uuid} for org_uuid in collab_org_uuids
            ]

        return pure_data

    async def create_project(self, project_input: ProjectInput) -> ProjectResponse:
        """Create a project in Pure."""

        # Resolve PI
        pi_uuid, pi_departments = await self.resolve_person(project_input.principal_investigator)

        # Resolve CoIs
        coi_uuids = []
        for coi in project_input.co_investigators or []:
            coi_uuid, _ = await self.resolve_person(coi)
            coi_uuids.append(coi_uuid)

        # Resolve collaborating organizations
        collab_org_uuids = []
        for org in project_input.collaborating_organizations or []:
            org_uuid = await self.resolve_organization(org)
            collab_org_uuids.append(org_uuid)

        # Build Pure data structure
        pure_data = self._build_pure_project_data(
            project_input,
            pi_uuid,
            pi_departments,
            coi_uuids,
            collab_org_uuids
        )

        # Create the project
        result = await self.client.create_project(pure_data)

        return ProjectResponse(
            uuid=result.get("uuid"),
            title=project_input.title,
            type=project_input.type_uri
        )

    async def create_award(self, award_input: AwardInput) -> AwardResponse:
        """Create an award (funded project) in Pure."""

        # Resolve PI
        pi_uuid, pi_departments = await self.resolve_person(award_input.principal_investigator)

        # Resolve CoIs
        coi_uuids = []
        for coi in award_input.co_investigators or []:
            coi_uuid, _ = await self.resolve_person(coi)
            coi_uuids.append(coi_uuid)

        # Resolve funder
        funder_uuid = await self.resolve_organization(award_input.funder)

        # Resolve collaborating organizations
        collab_org_uuids = []
        for org in award_input.collaborating_organizations or []:
            org_uuid = await self.resolve_organization(org)
            collab_org_uuids.append(org_uuid)

        # Build basic project data
        # Convert AwardInput to ProjectInput for the base structure
        project_input = ProjectInput(
            type_uri=award_input.type_uri,
            title=award_input.title,
            short_title=award_input.short_title,
            description=award_input.description,
            external_id=award_input.external_id,
            principal_investigator=award_input.principal_investigator,
            co_investigators=award_input.co_investigators,
            start_date=award_input.start_date,
            end_date=award_input.end_date,
            collaborative=award_input.collaborative,
            collaborating_organizations=award_input.collaborating_organizations
        )

        pure_data = self._build_pure_project_data(
            project_input,
            pi_uuid,
            pi_departments,
            coi_uuids,
            collab_org_uuids
        )

        # Add award-specific fields
        pure_data["awardDate"] = award_input.award_date.isoformat()

        # Add funding
        pure_data["totalAwardAmount"] = {
            "value": award_input.funding_amount,
            "currency": award_input.currency
        }

        # Add funder
        pure_data["fundingSources"] = [{
            "externalOrganization": {
                "uuid": funder_uuid
            }
        }]

        # Create the award
        result = await self.client.create_award(pure_data)

        return AwardResponse(
            uuid=result.get("uuid"),
            title=award_input.title,
            type=award_input.type_uri,
            funding_amount=award_input.funding_amount
        )

    async def create_award_and_link_to_project(
        self,
        award_input: AwardInput,
        project_input: Optional[ProjectInput] = None
    ) -> LinkedAwardProjectResponse:
        """
        Create an award and optionally a related project, then link them.
        If project_input is None, only the award is created.
        """

        # Create the award
        award = await self.create_award(award_input)

        if project_input:
            # Create the project
            project = await self.create_project(project_input)

            # Link them
            await self.client.link_award_to_project(award.uuid, project.uuid)

            return LinkedAwardProjectResponse(
                award=award,
                project=project,
                linked=True
            )
        else:
            # Just return the award
            return LinkedAwardProjectResponse(
                award=award,
                project=None,
                linked=False
            )
