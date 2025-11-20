export interface ImportRowData {
  row_index: number;
  raw_data: Record<string, any>;

  // Award fields
  award_type_uri?: string;
  award_title: string;
  award_short_title?: string;
  award_description?: string;
  award_internal_id?: string;  // Project ID (internal)
  award_external_id?: string;  // External Project ID
  award_date?: string;

  // Project fields
  project_type_uri?: string;
  project_title?: string;
  project_short_title?: string;
  project_description?: string;
  project_internal_id?: string;  // Project ID (internal)
  project_external_id?: string;  // External Project ID

  // Persons
  pi_uuid?: string;
  pi_name?: string;
  pi_orcid?: string;
  pi_aauid?: string;
  coi_uuids: string[];
  coi_names: string[];
  coi_aauids: string[];

  // Organizations
  funder_uuid?: string;
  funder_name?: string;
  funder_ror?: string;

  funding_amount?: number;
  currency: string;

  collaborator_uuids: string[];
  collaborator_names: string[];

  // Dates
  start_date?: string;
  end_date?: string;

  collaborative: boolean;

  // Validation
  status: 'pending' | 'valid' | 'invalid' | 'creating' | 'success' | 'failed' | 'skipped';
  validation_errors: string[];

  // Results
  award_uuid?: string;
  project_uuid?: string;
  error_message?: string;
}

export interface ImportSession {
  session_id: string;
  filename: string;
  uploaded_at: string;
  rows: ImportRowData[];
  total_rows: number;
  valid_rows: number;
  invalid_rows: number;
  column_mappings: Record<string, string>;
}

export interface ImportSessionResponse extends ImportSession {
  suggested_mappings: Record<string, string>;
}

export interface BulkCreateRequest {
  session_id: string;
  check_duplicates: boolean;
  skip_on_duplicate: boolean;
  create_awards: boolean;
  create_projects: boolean;
  link_award_to_project: boolean;
  selected_rows?: number[];
}

export interface BulkCreateProgress {
  session_id: string;
  total: number;
  processed: number;
  created: number;
  skipped: number;
  failed: number;
  current_row?: number;
  status: string;
}
