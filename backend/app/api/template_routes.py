from fastapi import APIRouter
from fastapi.responses import StreamingResponse
import pandas as pd
from io import BytesIO

router = APIRouter(prefix="/template", tags=["template"])


@router.get("/download")
async def download_template():
    """Download the Excel import template."""

    # Create sample data
    data = {
        "Award Title": [
            "Advanced Machine Learning Research",
            "Quantum Computing Initiative",
            "Sustainable Energy Systems"
        ],
        "Short Title": ["ML-2024", "QC-2024", "SES-2024"],
        "Description": [
            "Research on advanced ML techniques",
            "Quantum computing applications",
            "Research on renewable energy"
        ],
        "Award Type": [
            "/dk/atira/pure/award/awardtypes/award/grant",
            "/dk/atira/pure/award/awardtypes/award/grant",
            "/dk/atira/pure/award/awardtypes/award/grant"
        ],
        "Project Type": [
            "/dk/atira/pure/upm/projecttypes/research",
            "/dk/atira/pure/upm/projecttypes/research",
            "/dk/atira/pure/upm/projecttypes/research"
        ],
        "Internal ID": ["", "", "AAU-2024-123"],
        "External ID": ["GRANT-2024-001", "GRANT-2024-002", "GRANT-2024-003"],
        "Award Date": ["2024-01-15", "2024-02-01", "2024-01-20"],
        "PI Name": ["John Doe", "Alice Johnson", "Sarah Williams"],
        "PI ORCID": ["0000-0001-2345-6789", "0000-0002-3456-7890", "0000-0003-4567-8901"],
        "PI AAUID": ["", "", ""],
        "Co-Investigators": ["Jane Smith, Bob Johnson", "Michael Chen", ""],
        "CoI AAUIDs": ["", "", ""],
        "Funder Name": ["European Research Council", "National Science Foundation", "Research Council of Norway"],
        "Funder ROR": ["https://ror.org/0472cxd90", "", ""],
        "Funding Amount": [500000, 300000, 250000],
        "Start Date": ["2024-03-01", "2024-04-01", "2024-05-01"],
        "End Date": ["2027-02-28", "2026-03-31", "2026-04-30"],
        "Collaborative": ["Yes", "No", "Yes"],
        "Collaborators": ["MIT, Stanford", "", "University of Oslo"],
        "Collaborator RORs": ["https://ror.org/042nb2s44, https://ror.org/00f54p054", "", "https://ror.org/01xtthb56"],
        "Project Title": ["ML Research Implementation Project", "Quantum Computing Research", ""]
    }

    # Create DataFrame
    df = pd.DataFrame(data)

    # Create Excel file in memory
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Awards')

        # Add instructions sheet
        instructions = pd.DataFrame({
            "Field": [
                "Award Title",
                "Short Title",
                "Description",
                "Award Type",
                "Project Type",
                "Internal ID",
                "External ID",
                "Award Date",
                "PI Name",
                "PI ORCID",
                "PI AAUID",
                "Co-Investigators",
                "CoI AAUIDs",
                "Funder Name",
                "Funder ROR",
                "Funding Amount",
                "Start Date",
                "End Date",
                "Collaborative",
                "Collaborators",
                "Collaborator RORs",
                "Project Title"
            ],
            "Required": [
                "Yes", "No", "No", "No (UI default)", "No (UI default)", "No", "No",
                "Yes", "Yes (or ORCID/AAUID)", "No", "No", "No", "No",
                "Yes (or ROR)", "No", "Yes", "No", "No", "No", "No", "No", "No"
            ],
            "Format": [
                "Text",
                "Text (acronym)",
                "Text",
                "Pure type URI",
                "Pure type URI",
                "Your internal project ID",
                "Your external project ID",
                "YYYY-MM-DD (e.g., 2024-01-15)",
                "Full name",
                "0000-0001-2345-6789",
                "AAU internal ID",
                "Comma-separated names",
                "Comma-separated AAU IDs",
                "Full organization name",
                "https://ror.org/abc123",
                "Number in DKK (no symbol)",
                "YYYY-MM-DD",
                "YYYY-MM-DD",
                "Yes or No",
                "Comma-separated organization names",
                "Comma-separated ROR IDs",
                "If creating related project"
            ],
            "Notes": [
                "Full title of the award/grant",
                "Acronym or short title",
                "Project description/abstract",
                "E.g., /dk/atira/pure/award/awardtypes/award/grant",
                "E.g., /dk/atira/pure/upm/projecttypes/research",
                "Project ID - applied to both award and project",
                "External Project ID - for duplicate detection",
                "Date award was granted",
                "Will be searched in Pure",
                "Preferred for international matching",
                "Preferred for AAU internal persons",
                "Will be added as co-investigators",
                "Matches CoI names by position",
                "Will be searched in Pure",
                "Preferred for accurate matching",
                "Amount in DKK without currency symbol",
                "Project start date (optional)",
                "Project end date (optional)",
                "Whether project has external partners",
                "External organizations (partners)",
                "ROR IDs for collaborators (more reliable)",
                "Optional, defaults to award title"
            ]
        })
        instructions.to_excel(writer, index=False, sheet_name='Instructions')

    output.seek(0)

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": "attachment; filename=pure_import_template.xlsx"
        }
    )
