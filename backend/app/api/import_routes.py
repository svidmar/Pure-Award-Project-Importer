from fastapi import APIRouter, HTTPException, UploadFile, File
from typing import Dict, Any
from app.models.import_session import (
    ImportSessionResponse,
    ImportSession,
    ImportRowData,
    BulkCreateRequest,
    BulkCreateProgress,
    RowStatus
)
from app.services.excel_service import excel_service
from app.services.pure_service_v2 import PureServiceV2
from app.models.schemas_v2 import (
    SimpleAwardInput,
    SimpleProjectInput,
    SimplePersonInput,
    SimpleOrganizationInput
)
from app.core.logging_config import get_logger

logger = get_logger("import_routes")

router = APIRouter(prefix="/import", tags=["import"])


@router.post("/upload", response_model=ImportSessionResponse)
async def upload_excel(file: UploadFile = File(...)):
    """
    Upload an Excel file for import.

    Returns a session with parsed data and suggested column mappings.
    """
    try:
        # Validate file type
        if not file.filename.endswith(('.xlsx', '.xls')):
            raise HTTPException(
                status_code=400,
                detail="File must be an Excel file (.xlsx or .xls)"
            )

        # Read file content
        content = await file.read()

        # Parse Excel
        session = await excel_service.parse_excel_file(content, file.filename)

        return session

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}", response_model=ImportSession)
async def get_session(session_id: str):
    """Get an import session by ID."""
    session = excel_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@router.put("/sessions/{session_id}/rows/{row_index}", response_model=ImportRowData)
async def update_row(
    session_id: str,
    row_index: int,
    updates: Dict[str, Any]
):
    """Update a row in an import session."""
    row = excel_service.update_row(session_id, row_index, updates)
    if not row:
        raise HTTPException(status_code=404, detail="Session or row not found")
    return row


@router.post("/sessions/{session_id}/validate", response_model=ImportSession)
async def validate_session(session_id: str):
    """Validate all rows in a session."""
    try:
        session = excel_service.validate_session(session_id)
        return session
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/sessions/{session_id}/create", response_model=BulkCreateProgress)
async def bulk_create_from_session(
    session_id: str,
    request: BulkCreateRequest
):
    """
    Bulk create awards and projects from an import session.

    Process:
    1. Validates all rows
    2. Creates awards
    3. Creates projects (if specified)
    4. Links them (if specified)
    """
    try:
        # Get session
        session = excel_service.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        # Validate first
        excel_service.validate_session(session_id)

        # Filter rows if selected_rows is provided
        rows_to_process = session.rows
        if request.selected_rows is not None:
            rows_to_process = [r for r in session.rows if r.row_index in request.selected_rows]

        # Initialize progress
        progress = BulkCreateProgress(
            session_id=session_id,
            total=len(rows_to_process),
            processed=0,
            created=0,
            skipped=0,
            failed=0,
            status="processing"
        )

        service = PureServiceV2()

        # Logging setup
        import time
        start_time = time.time()

        creation_mode = "Awards + Projects" if (request.create_awards and request.create_projects) else \
                       "Awards Only" if request.create_awards else "Projects Only"

        logger.info("=" * 60)
        logger.info("BULK CREATION STARTED")
        logger.info(f"  Mode: {creation_mode}")
        logger.info(f"  Total rows: {len(rows_to_process)}" + (f" (selected from {session.total_rows})" if request.selected_rows else ""))
        logger.info(f"  Valid rows: {len([r for r in rows_to_process if r.status != RowStatus.INVALID])}")
        logger.info(f"  Check duplicates: {request.check_duplicates}")
        logger.info(f"  Link awards to projects: {request.link_award_to_project}")
        logger.info("=" * 60)

        # Process each row
        for idx, row in enumerate(rows_to_process, 1):
            progress.current_row = row.row_index

            # Progress logging
            elapsed = time.time() - start_time
            avg_time_per_row = elapsed / idx if idx > 0 else 0
            remaining_rows = len(rows_to_process) - idx
            eta_seconds = avg_time_per_row * remaining_rows

            logger.info(f"[{idx}/{len(rows_to_process)}] Row {row.row_index + 1}: {row.award_title[:50]}...")
            logger.debug(f"  Elapsed: {elapsed:.1f}s | ETA: {eta_seconds:.1f}s | Avg: {avg_time_per_row:.2f}s/row")

            # Skip invalid rows
            if row.status == RowStatus.INVALID:
                row.status = RowStatus.FAILED
                row.error_message = "; ".join(row.validation_errors)
                progress.failed += 1
                progress.processed += 1
                logger.warning(f"  Result: SKIPPED (invalid - {row.error_message[:100]})")
                continue

            try:
                # Build award input (if creating awards)
                award_input = None
                if request.create_awards:
                    award_input = SimpleAwardInput(
                        type_uri=row.award_type_uri,
                        title=row.award_title,
                        short_title=row.award_short_title,
                        description=row.award_description,
                        internal_id=row.award_internal_id,
                        external_id=row.award_external_id,
                        principal_investigator=SimplePersonInput(
                            uuid=row.pi_uuid,
                            name=row.pi_name,
                            orcid=row.pi_orcid,
                            aauid=row.pi_aauid
                        ),
                        co_investigators=[
                            SimplePersonInput(uuid=uuid, name=name)
                            for uuid, name in zip(row.coi_uuids, row.coi_names)
                        ] if row.coi_uuids else [],
                        award_date=row.award_date,
                        start_date=row.start_date,
                        end_date=row.end_date,
                        collaborative=row.collaborative,
                        collaborating_organizations=[
                            SimpleOrganizationInput(uuid=uuid, name=name)
                            for uuid, name in zip(row.collaborator_uuids, row.collaborator_names)
                        ] if row.collaborator_uuids else [],
                        funder=SimpleOrganizationInput(
                            uuid=row.funder_uuid,
                            name=row.funder_name,
                            ror_id=row.funder_ror
                        ),
                        funding_amount=row.funding_amount,
                        currency=row.currency
                    )

                # Build project input if needed
                project_input = None
                if request.create_projects:
                    # Inherit project title from award title if not provided
                    project_title = row.project_title or row.award_title
                    project_input = SimpleProjectInput(
                        type_uri=row.project_type_uri or row.award_type_uri,  # Fallback to award type
                        title=project_title,
                        short_title=row.project_short_title or row.award_short_title,
                        description=row.project_description or row.award_description,
                        internal_id=row.project_internal_id,
                        external_id=row.project_external_id,
                        principal_investigator=SimplePersonInput(
                            uuid=row.pi_uuid,
                            name=row.pi_name,
                            orcid=row.pi_orcid,
                            aauid=row.pi_aauid
                        ),
                        co_investigators=[
                            SimplePersonInput(uuid=uuid, name=name)
                            for uuid, name in zip(row.coi_uuids, row.coi_names)
                        ] if row.coi_uuids else [],
                        start_date=row.start_date,
                        end_date=row.end_date,
                        collaborative=row.collaborative,
                        collaborating_organizations=[
                            SimpleOrganizationInput(uuid=uuid, name=name)
                            for uuid, name in zip(row.collaborator_uuids, row.collaborator_names)
                        ] if row.collaborator_uuids else []
                    )

                # Create award and project
                row.status = RowStatus.CREATING
                result = await service.create_award_and_project(
                    award_input=award_input,
                    project_input=project_input,
                    link=request.link_award_to_project,
                    check_duplicates=request.check_duplicates
                )

                # Update row with results
                if result.status == "skipped":
                    row.status = RowStatus.SKIPPED
                    row.error_message = "Duplicate found"
                    progress.skipped += 1
                    logger.info(f"  Result: SKIPPED (duplicate)")
                elif result.status == "success":
                    row.status = RowStatus.SUCCESS
                    row.award_uuid = result.award.uuid
                    if result.project:
                        row.project_uuid = result.project.uuid
                    progress.created += 1
                    logger.info(f"  Result: SUCCESS")
                    if result.award and result.award.uuid:
                        logger.info(f"    Award UUID: {result.award.uuid}")
                    if result.project and result.project.uuid:
                        logger.info(f"    Project UUID: {result.project.uuid}")
                    if result.linked:
                        logger.info(f"    Linked: Yes")
                else:
                    row.status = RowStatus.FAILED
                    row.error_message = "Creation failed"
                    progress.failed += 1
                    logger.error(f"  Result: FAILED")

            except Exception as e:
                import traceback
                error_details = f"{str(e)}\n{traceback.format_exc()}"
                logger.error(f"Error creating award/project for row {row.row_index}:")
                logger.error(f"  Error: {str(e)}")
                logger.debug(f"  Full traceback: {traceback.format_exc()}")
                logger.debug(f"  Award data: type_uri={row.award_type_uri}, title={row.award_title}")
                logger.debug(f"  PI: uuid={row.pi_uuid}, name={row.pi_name}")
                logger.debug(f"  Funder: uuid={row.funder_uuid}, name={row.funder_name}")

                row.status = RowStatus.FAILED
                row.error_message = str(e)
                progress.failed += 1

            progress.processed += 1

        progress.status = "completed"
        progress.current_row = None

        # Final summary
        total_time = time.time() - start_time
        logger.info("")
        logger.info("=" * 60)
        logger.info("BULK CREATION COMPLETED")
        logger.info(f"  Total time: {total_time:.1f}s ({total_time/60:.1f} minutes)")
        logger.info(f"  Total processed: {progress.processed}")
        logger.info(f"  Created: {progress.created}")
        logger.info(f"  Skipped (duplicates): {progress.skipped}")
        logger.info(f"  Failed: {progress.failed}")
        if progress.processed > 0:
            logger.info(f"  Average time per row: {total_time/progress.processed:.2f}s")
        logger.info("=" * 60)

        return progress

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    """Delete an import session."""
    if excel_service.delete_session(session_id):
        return {"message": "Session deleted"}
    raise HTTPException(status_code=404, detail="Session not found")
