import axios from 'axios';
import type {
  ProjectInput,
  AwardInput,
  ProjectType,
  PersonInput,
  PersonLookup,
  OrganizationInput,
  OrganizationLookup,
  ProjectResponse,
  AwardResponse,
  LinkedAwardProjectResponse,
} from '../types';
import type {
  ImportSessionResponse,
  ImportSession,
  ImportRowData,
  BulkCreateRequest,
  BulkCreateProgress
} from '../types/import';

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const projectAPI = {
  // Lookups
  getProjectTypes: async (): Promise<ProjectType[]> => {
    const response = await api.get('/project-types');
    return response.data;
  },

  getAwardTypes: async (): Promise<ProjectType[]> => {
    const response = await api.get('/award-types');
    return response.data;
  },

  getAwardIdentifierTypes: async (): Promise<ProjectType[]> => {
    const response = await api.get('/award-identifier-types');
    return response.data;
  },

  lookupPerson: async (input: PersonInput): Promise<PersonLookup[]> => {
    const response = await api.post('/lookup/person', input);
    return response.data;
  },

  lookupOrganization: async (input: OrganizationInput): Promise<OrganizationLookup[]> => {
    const response = await api.post('/lookup/organization', input);
    return response.data;
  },

  // Create operations
  createProject: async (input: ProjectInput): Promise<ProjectResponse> => {
    const response = await api.post('/projects', input);
    return response.data;
  },

  createAward: async (input: AwardInput): Promise<AwardResponse> => {
    const response = await api.post('/awards', input);
    return response.data;
  },

  createAwardWithProject: async (
    awardInput: AwardInput,
    projectInput?: ProjectInput
  ): Promise<LinkedAwardProjectResponse> => {
    const response = await api.post('/awards-with-project', {
      award_input: awardInput,
      project_input: projectInput,
    });
    return response.data;
  },

  // Excel Import
  uploadExcel: async (file: File): Promise<ImportSessionResponse> => {
    const formData = new FormData();
    formData.append('file', file);

    const response = await api.post('/import/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  getImportSession: async (sessionId: string): Promise<ImportSession> => {
    const response = await api.get(`/import/sessions/${sessionId}`);
    return response.data;
  },

  updateImportRow: async (
    sessionId: string,
    rowIndex: number,
    updates: Record<string, any>
  ): Promise<ImportRowData> => {
    const response = await api.put(
      `/import/sessions/${sessionId}/rows/${rowIndex}`,
      updates
    );
    return response.data;
  },

  validateImportSession: async (sessionId: string): Promise<ImportSession> => {
    const response = await api.post(`/import/sessions/${sessionId}/validate`);
    return response.data;
  },

  bulkCreateFromSession: async (
    sessionId: string,
    request: Omit<BulkCreateRequest, 'session_id'>
  ): Promise<BulkCreateProgress> => {
    const response = await api.post(`/import/sessions/${sessionId}/create`, {
      session_id: sessionId,
      ...request,
    });
    return response.data;
  },

  deleteImportSession: async (sessionId: string): Promise<void> => {
    await api.delete(`/import/sessions/${sessionId}`);
  },

  // Health check
  healthCheck: async (): Promise<{ status: string }> => {
    const response = await api.get('/health');
    return response.data;
  },

  // Environment status
  getEnvironmentStatus: async (): Promise<{
    environment: string;
    api_url: string;
    has_basic_auth: boolean;
    is_staging: boolean;
  }> => {
    const response = await api.get('/environment/status');
    return response.data;
  },

  // Switch environment
  switchEnvironment: async (environment: 'staging' | 'production'): Promise<{
    environment: string;
    api_url: string;
    has_basic_auth: boolean;
    is_staging: boolean;
    error?: string;
  }> => {
    const response = await api.post(`/environment/switch/${environment}`);
    return response.data;
  },
};

export default api;
