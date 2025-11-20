export interface PersonInput {
  orcid?: string;
  name?: string;
  uuid?: string;
}

export interface OrganizationInput {
  ror_id?: string;
  name?: string;
  uuid?: string;
}

export interface ProjectInput {
  type_uri: string;
  title: string;
  short_title?: string;
  description?: string;
  external_id?: string;
  principal_investigator: PersonInput;
  co_investigators?: PersonInput[];
  start_date?: string;
  end_date?: string;
  collaborative: boolean;
  collaborating_organizations?: OrganizationInput[];
}

export interface AwardInput {
  type_uri: string;
  title: string;
  short_title?: string;
  description?: string;
  external_id?: string;
  principal_investigator: PersonInput;
  co_investigators?: PersonInput[];
  award_date: string;
  start_date?: string;
  end_date?: string;
  collaborative: boolean;
  collaborating_organizations?: OrganizationInput[];
  funder: OrganizationInput;
  funding_amount: number;
  currency?: string;
}

export interface ProjectType {
  uri: string;
  term: string;
}

export interface PersonLookup {
  uuid: string;
  first_name: string;
  last_name: string;
  orcid?: string;
  active_departments?: {
    uuid: string;
    name: string;
  }[];
  workflow?: string;
}

export interface OrganizationLookup {
  uuid: string;
  name: string;
  ror_id?: string;
  type?: string;
  workflow?: string;
}

export interface ProjectResponse {
  uuid: string;
  title: string;
  type: string;
  status: string;
  pure_url?: string;
}

export interface AwardResponse {
  uuid: string;
  title: string;
  type: string;
  funding_amount: number;
  status: string;
  pure_url?: string;
}

export interface LinkedAwardProjectResponse {
  award: AwardResponse;
  project?: ProjectResponse;
  linked: boolean;
  status: string;
}
