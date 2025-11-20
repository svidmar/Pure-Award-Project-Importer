# Pure Award & Project Importer

**Excel-based bulk import tool for Elsevier Pure API**

Import awards and projects into Pure from Excel spreadsheets with ID-based person/organization matching, validation, and duplicate detection. Handy for bulk importing project and award data from an external source and relating the content in Pure. 

> **Note:** This tool is optimized for bulk imports. For single entries, use Pure's native UI. Built for Aalborg University, but should work on other Pure instances. A few adjustments are required, depending on the configuration of the Pure instance to match local uri's, ID's, currencies, business logics etc. 

> **👉** Test in staging before going to production!  

## Features

- **Excel Import** - Upload spreadsheet, auto-parse columns, review in interactive table
- **Smart Matching** - Search persons by ORCID/AAUID/name, organizations by ROR/name
- **Duplicate Detection** - Check by title, internal ID, and external ID before creating
- **Selective Creation** - Choose which rows to import with checkboxes
- **Activity Log** - Visual log showing created/skipped/failed items with details
- **Environment Switching** - Toggle between staging and production in the UI

<img width="874" height="902" alt="Skærmbillede_2025-11-20_kl__15_32_22" src="https://github.com/user-attachments/assets/2673f88a-a58d-4e59-a137-d58adb1fc502" />


## Quick Start

### 1. Setup

```bash
./setup.sh
```

### 2. Configure

Edit `backend/.env`:

```env
PURE_API_URL=https://your-pure-instance.com
PURE_API_KEY=your-api-key-here

# Optional: Staging environment
PURE_STAGING_URL=https://test.your-pure-instance.com
PURE_STAGING_API_KEY=your-staging-api-key
PURE_STAGING_BASIC_AUTH_USER=your-username
PURE_STAGING_BASIC_AUTH_PASSWORD=your-password
```

### 3. Run

```bash
# Terminal 1
./run-backend.sh

# Terminal 2
./run-frontend.sh
```

Open http://localhost:5173

## Excel Template

Download the template from the app or http://localhost:8000/api/template/download

### Required Columns
- Award Title
- Award Date (YYYY-MM-DD)
- PI Name or PI ORCID or PI AAUID
- Funder Name or Funder ROR
- Funding Amount (in DKK)

### Optional Columns
- Short Title, Description, Internal ID, External ID
- Co-Investigator Names, Co-Investigator ORCIDs, Co-Investigator AAUIDs
- Start Date, End Date
- Collaborative (Yes/No), Collaborator Names, Collaborator RORs
- Project Title (defaults to Award Title if empty)

## Workflow

1. **Upload Excel** - Drag & drop or select file
2. **Select Types** - Choose award/project types from dropdowns
3. **Match Persons** - Click search buttons to resolve PIs and co-investigators
4. **Match Funders** - Click search to resolve funding organizations
5. **Validate** - Check all rows are valid (green checkmarks)
6. **Create** - Click "Create All" or select specific rows

The tool creates: **Award → Project → Links them via Award Cluster**

## How It Works

### Person Matching
- Searches by ORCID, AAUID, or name (ORCID or an internal ID recommended for precision)
- Can match by ID alone without name
- PI's department becomes the managing organization

### Funder Matching
- Searches by ROR ID (most reliable) or name

### Collaborator Matching
- Searches by ROR ID (most reliable) or name
- Same matching logic as funders (external organizations)

### Duplicate Detection
Checks for existing entries by:
- Exact title match (case-insensitive)
- Internal ID match
- External ID match

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── api/           # API routes
│   │   ├── core/          # Config, Pure API client
│   │   ├── models/        # Data models
│   │   └── services/      # Business logic
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── components/    # React components
│       ├── services/      # API client
│       └── types/         # TypeScript types
```

## API Endpoints

### Import
- `POST /api/import/upload` - Upload Excel file
- `GET /api/import/sessions/{id}` - Get session
- `POST /api/import/sessions/{id}/validate` - Validate
- `POST /api/import/sessions/{id}/create` - Bulk create

### Lookups
- `GET /api/award-types` - Get award types
- `GET /api/project-types` - Get project types
- `POST /api/lookup/person` - Search person
- `POST /api/lookup/organization` - Search organization

### Environment
- `GET /api/environment/status` - Current environment
- `POST /api/environment/switch/{env}` - Switch environment

Full API docs: http://localhost:8000/docs

## Troubleshooting

**"Could not find person"**
- Verify person exists in Pure
- Try ORCID or AAUID instead of name

**"Could not find organization"**
- Verify organization exists in Pure as external organization
- Try ROR ID instead of name

**Types dropdown empty**
- Check Pure API credentials in `.env`
- Verify Pure API access

**Duplicate detection not working**
- Ensure exact title match
- Provide internal/external ID for reliable matching

## Technology

- **Backend:** Python 3.9+, FastAPI, pandas
- **Frontend:** React 18, TypeScript, Tailwind CSS
- **API:** Pure API (Created on v. 5.34.1)

## License

MIT License - see [LICENSE](LICENSE)

## Contributing

Contributions welcome!

---

**Ready?** Run `./setup.sh`, configure `.env`, and start importing!
