import React, { useState } from 'react';
import { projectAPI } from '../services/api';
import { Upload, Check, X, AlertCircle, Download, Search, User, Building, ChevronDown, ChevronRight } from 'lucide-react';
import type { ImportSession, ImportRowData } from '../types/import';
import type { PersonLookup, OrganizationLookup } from '../types';

// Search modal component
interface SearchModalProps {
  isOpen: boolean;
  onClose: () => void;
  title: string;
  searchQuery: string;
  results: Array<PersonLookup | OrganizationLookup>;
  onSelect: (item: PersonLookup | OrganizationLookup) => void;
  type: 'person' | 'organization';
  onSearch: (query: string) => void;
}

const SearchModal: React.FC<SearchModalProps> = ({ isOpen, onClose, title, searchQuery, results, onSelect, type, onSearch }) => {
  const [currentQuery, setCurrentQuery] = React.useState(searchQuery);
  const [isSearching, setIsSearching] = React.useState(false);

  React.useEffect(() => {
    setCurrentQuery(searchQuery);
  }, [searchQuery]);

  if (!isOpen) return null;

  const handleSearch = async () => {
    if (!currentQuery.trim()) return;
    setIsSearching(true);
    try {
      await onSearch(currentQuery);
    } finally {
      setIsSearching(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      handleSearch();
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" onClick={onClose}>
      <div className="bg-white rounded-lg shadow-xl max-w-2xl w-full mx-4 max-h-[80vh] flex flex-col" onClick={(e) => e.stopPropagation()}>
        <div className="px-6 py-4 border-b flex justify-between items-center bg-[#211A52]">
          <h3 className="text-lg font-semibold text-white">{title}</h3>
          <button onClick={onClose} className="text-gray-300 hover:text-white">
            <X size={20} />
          </button>
        </div>

        <div className="px-6 py-3 bg-gray-50 border-b space-y-3">
          <div className="flex gap-2">
            <input
              type="text"
              value={currentQuery}
              onChange={(e) => setCurrentQuery(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder={type === 'person' ? 'Search by name, ORCID, or AAUID...' : 'Search by name or ROR ID...'}
              className="flex-1 px-3 py-2 border border-gray-300 rounded focus:outline-none focus:ring-2 focus:ring-[#211A52]"
            />
            <button
              onClick={handleSearch}
              disabled={isSearching || !currentQuery.trim()}
              className="px-4 py-2 bg-[#211A52] text-white rounded hover:bg-[#2d2466] disabled:bg-gray-400 flex items-center gap-2"
            >
              <Search size={16} />
              {isSearching ? 'Searching...' : 'Search'}
            </button>
          </div>
          <p className="text-xs text-gray-500">
            {results.length} {results.length === 1 ? 'result' : 'results'} found
          </p>
        </div>

        <div className="overflow-y-auto flex-1 p-4">
          {results.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              <AlertCircle size={48} className="mx-auto mb-4 text-gray-300" />
              <p>No results found for "{searchQuery}"</p>
              <p className="text-sm mt-2">Try searching with a different term or ID</p>
            </div>
          ) : (
            <div className="space-y-2">
              {results.map((result, idx) => (
                <button
                  key={idx}
                  onClick={() => {
                    onSelect(result);
                    onClose();
                  }}
                  className="w-full text-left p-4 border rounded-lg hover:bg-blue-50 hover:border-blue-300 transition-colors"
                >
                  {type === 'person' ? (
                    <div className="flex items-start gap-3">
                      <User size={20} className="text-blue-600 mt-1" />
                      <div className="flex-1">
                        <div className="flex items-center gap-2">
                          <div className="font-semibold text-gray-900">
                            {(result as PersonLookup).first_name} {(result as PersonLookup).last_name}
                          </div>
                          {(result as PersonLookup).workflow === 'approved' && (
                            <span className="px-2 py-0.5 bg-green-100 text-green-700 text-xs rounded">Approved</span>
                          )}
                        </div>
                        {(result as PersonLookup).orcid && (
                          <div className="text-sm text-gray-600 mt-1">
                            ORCID: {(result as PersonLookup).orcid}
                          </div>
                        )}
                        <div className="text-xs text-gray-500 mt-1">
                          UUID: {result.uuid}
                        </div>
                      </div>
                    </div>
                  ) : (
                    <div className="flex items-start gap-3">
                      <Building size={20} className="text-green-600 mt-1" />
                      <div className="flex-1">
                        <div className="flex items-center gap-2">
                          <div className="font-semibold text-gray-900">
                            {(result as OrganizationLookup).name}
                          </div>
                          {(result as OrganizationLookup).workflow === 'approved' && (
                            <span className="px-2 py-0.5 bg-green-100 text-green-700 text-xs rounded">Approved</span>
                          )}
                        </div>
                        {(result as OrganizationLookup).type && (
                          <div className="text-sm text-gray-600 mt-1">
                            Type: {(result as OrganizationLookup).type}
                          </div>
                        )}
                        <div className="text-xs text-gray-500 mt-1">
                          UUID: {result.uuid}
                        </div>
                      </div>
                    </div>
                  )}
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="px-6 py-3 border-t bg-gray-50">
          <button
            onClick={onClose}
            className="px-4 py-2 bg-gray-500 text-white rounded hover:bg-gray-600 w-full"
          >
            Cancel
          </button>
        </div>
      </div>
    </div>
  );
};

// Log entry type
interface LogEntry {
  timestamp: Date;
  type: 'info' | 'success' | 'warning' | 'error';
  rowIndex?: number;
  title: string;
  message: string;
  details?: string;
}

export const ExcelImport: React.FC = () => {
  const [session, setSession] = useState<ImportSession | null>(null);
  const [uploading, setUploading] = useState(false);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [expandedRows, setExpandedRows] = useState<Set<number>>(new Set());
  const [selectedRows, setSelectedRows] = useState<Set<number>>(new Set());
  const [activityLog, setActivityLog] = useState<LogEntry[]>([]);
  const [showLog, setShowLog] = useState(false);

  // Award and project types
  const [awardTypes, setAwardTypes] = useState<Array<any>>([]);
  const [projectTypes, setProjectTypes] = useState<Array<any>>([]);
  const [idTypes, setIdTypes] = useState<Array<any>>([]);

  // Environment info
  const [environment, setEnvironment] = useState<{
    environment: string;
    api_url: string;
    is_staging: boolean;
  } | null>(null);

  // Search modal state
  const [searchModal, setSearchModal] = useState<{
    isOpen: boolean;
    title: string;
    type: 'person' | 'organization';
    searchQuery: string;
    results: Array<PersonLookup | OrganizationLookup>;
    onSelect: (item: any) => void;
    onSearch: (query: string) => Promise<void>;
  }>({
    isOpen: false,
    title: '',
    type: 'person',
    searchQuery: '',
    results: [],
    onSelect: () => {},
    onSearch: async () => {},
  });

  // Load types and environment on mount
  React.useEffect(() => {
    loadTypes();
    loadEnvironment();
  }, []);

  const loadTypes = async () => {
    try {
      const [awards, projects, ids] = await Promise.all([
        projectAPI.getAwardTypes(),
        projectAPI.getProjectTypes(),
        projectAPI.getAwardIdentifierTypes()
      ]);
      setAwardTypes(awards);
      setProjectTypes(projects);
      setIdTypes(ids);
    } catch (err: any) {
      setError('Failed to load types');
    }
  };

  const loadEnvironment = async () => {
    try {
      const env = await projectAPI.getEnvironmentStatus();
      setEnvironment(env);
    } catch (err) {
      console.error('Failed to load environment status', err);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploading(true);
    setError(null);

    try {
      const uploadedSession = await projectAPI.uploadExcel(file);
      setSession(uploadedSession);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to upload file');
    } finally {
      setUploading(false);
    }
  };

  const handleUpdateRow = async (rowIndex: number, updates: Record<string, any>) => {
    if (!session) return;

    try {
      const updatedRow = await projectAPI.updateImportRow(
        session.session_id,
        rowIndex,
        updates
      );

      setSession({
        ...session,
        rows: session.rows.map(r => r.row_index === rowIndex ? updatedRow : r)
      });
    } catch (err: any) {
      setError('Failed to update row');
    }
  };

  const handleSearchPerson = async (rowIndex: number, query: string, field: 'pi' | 'coi') => {
    const performSearch = async (searchQuery: string) => {
      try {
        console.log('Searching for person:', searchQuery, 'field:', field);
        const results = await projectAPI.lookupPerson({ name: searchQuery });
        console.log('Search results:', results);

        setSearchModal(prev => ({
          ...prev,
          searchQuery: searchQuery,
          results
        }));
      } catch (err: any) {
        console.error('Person search failed', err);
        setError(`Person search failed: ${err.response?.data?.detail || err.message}`);
      }
    };

    // Initial search
    await performSearch(query);

    // Set up modal
    setSearchModal(prev => ({
      ...prev,
      isOpen: true,
      title: field === 'pi' ? 'Select Principal Investigator' : 'Select Co-Investigator',
      type: 'person',
      searchQuery: query,
      onSelect: async (person: PersonLookup) => {
        console.log('Selected person:', person);
        try {
          if (field === 'pi') {
            await handleUpdateRow(rowIndex, {
              pi_uuid: person.uuid,
              pi_name: `${person.first_name} ${person.last_name}`
            });
            // Close modal after successful update
            setSearchModal(prev => ({ ...prev, isOpen: false }));
          } else if (field === 'coi') {
            const row = session?.rows.find(r => r.row_index === rowIndex);
            if (row) {
              await handleUpdateRow(rowIndex, {
                coi_uuids: [...(row.coi_uuids || []), person.uuid],
                coi_names: [...(row.coi_names || []), `${person.first_name} ${person.last_name}`]
              });
              // Close modal after successful update
              setSearchModal(prev => ({ ...prev, isOpen: false }));
            }
          }
        } catch (updateErr) {
          console.error('Failed to update row:', updateErr);
          setError('Failed to update row with selected person');
        }
      },
      onSearch: performSearch
    }));
  };

  const handleSearchOrganization = async (rowIndex: number, query: string, type: 'funder' | 'collaborator') => {
    const performSearch = async (searchQuery: string) => {
      try {
        console.log('Searching for organization:', searchQuery, 'type:', type);
        const results = await projectAPI.lookupOrganization({ name: searchQuery });
        console.log('Search results:', results);

        setSearchModal(prev => ({
          ...prev,
          searchQuery: searchQuery,
          results
        }));
      } catch (err: any) {
        console.error('Org search failed', err);
        setError(`Organization search failed: ${err.response?.data?.detail || err.message}`);
      }
    };

    // Initial search
    await performSearch(query);

    // Set up modal
    setSearchModal(prev => ({
      ...prev,
      isOpen: true,
      title: type === 'funder' ? 'Select Funder' : 'Select Collaborator',
      type: 'organization',
      searchQuery: query,
      onSelect: async (org: OrganizationLookup) => {
        console.log('Selected organization:', org);
        try {
          if (type === 'funder') {
            await handleUpdateRow(rowIndex, {
              funder_uuid: org.uuid,
              funder_name: org.name
            });
            // Close modal after successful update
            setSearchModal(prev => ({ ...prev, isOpen: false }));
          } else {
            const row = session?.rows.find(r => r.row_index === rowIndex);
            if (row) {
              await handleUpdateRow(rowIndex, {
                collaborator_uuids: [...(row.collaborator_uuids || []), org.uuid],
                collaborator_names: [...(row.collaborator_names || []), org.name]
              });
              // Close modal after successful update
              setSearchModal(prev => ({ ...prev, isOpen: false }));
            }
          }
        } catch (updateErr) {
          console.error('Failed to update row:', updateErr);
          setError('Failed to update row with selected organization');
        }
      },
      onSearch: performSearch
    }));
  };

  const handleRemoveItem = async (rowIndex: number, field: 'coi' | 'collaborator', index: number) => {
    const row = session?.rows.find(r => r.row_index === rowIndex);
    if (!row) return;

    if (field === 'coi') {
      await handleUpdateRow(rowIndex, {
        coi_uuids: (row.coi_uuids || []).filter((_, i) => i !== index),
        coi_names: (row.coi_names || []).filter((_, i) => i !== index)
      });
    } else {
      await handleUpdateRow(rowIndex, {
        collaborator_uuids: (row.collaborator_uuids || []).filter((_, i) => i !== index),
        collaborator_names: (row.collaborator_names || []).filter((_, i) => i !== index)
      });
    }
  };

  const toggleRowExpanded = (rowIndex: number) => {
    const newExpanded = new Set(expandedRows);
    if (newExpanded.has(rowIndex)) {
      newExpanded.delete(rowIndex);
    } else {
      newExpanded.add(rowIndex);
    }
    setExpandedRows(newExpanded);
  };

  const toggleRowSelected = (rowIndex: number) => {
    const newSelected = new Set(selectedRows);
    if (newSelected.has(rowIndex)) {
      newSelected.delete(rowIndex);
    } else {
      newSelected.add(rowIndex);
    }
    setSelectedRows(newSelected);
  };

  const selectAllRows = () => {
    if (!session) return;
    setSelectedRows(new Set(session.rows.map(r => r.row_index)));
  };

  const deselectAllRows = () => {
    setSelectedRows(new Set());
  };

  const selectFailedRows = () => {
    if (!session) return;
    setSelectedRows(new Set(
      session.rows
        .filter(r => r.status === 'failed' || r.status === 'invalid')
        .map(r => r.row_index)
    ));
  };

  const addLogEntry = (entry: Omit<LogEntry, 'timestamp'>) => {
    setActivityLog(prev => [...prev, { ...entry, timestamp: new Date() }]);
  };

  const clearLog = () => {
    setActivityLog([]);
  };

  const handleValidate = async () => {
    if (!session) return;

    try {
      const validated = await projectAPI.validateImportSession(session.session_id);
      setSession(validated);
    } catch (err: any) {
      setError('Validation failed');
    }
  };

  const [creationMode, setCreationMode] = React.useState<'both' | 'award' | 'project'>('both');

  const handleBulkCreate = async (onlySelected: boolean = false) => {
    if (!session) return;

    setCreating(true);
    setError(null);
    clearLog();
    setShowLog(true);

    // Add start log entry
    const rowCount = onlySelected ? selectedRows.size : session.rows.filter(r => r.status === 'valid').length;
    addLogEntry({
      type: 'info',
      title: 'Bulk Creation Started',
      message: `Processing ${rowCount} row(s)...`,
      details: `Mode: ${creationMode === 'both' ? 'Awards + Projects' : creationMode === 'award' ? 'Awards Only' : 'Projects Only'}`
    });

    try {
      const progress = await projectAPI.bulkCreateFromSession(
        session.session_id,
        {
          check_duplicates: true,
          skip_on_duplicate: true,
          create_awards: creationMode === 'both' || creationMode === 'award',
          create_projects: creationMode === 'both' || creationMode === 'project',
          link_award_to_project: creationMode === 'both',
          selected_rows: onlySelected && selectedRows.size > 0 ? Array.from(selectedRows) : undefined
        }
      );

      const updated = await projectAPI.getImportSession(session.session_id);
      setSession(updated);

      // Build log entries from results
      updated.rows.forEach(row => {
        // Only log rows that were processed (based on selection or all)
        const wasProcessed = onlySelected
          ? selectedRows.has(row.row_index)
          : true;

        if (!wasProcessed) return;

        if (row.status === 'success') {
          addLogEntry({
            type: 'success',
            rowIndex: row.row_index + 1,
            title: row.award_title,
            message: 'Created successfully',
            details: [
              row.award_uuid ? `Award: ${row.award_uuid}` : null,
              row.project_uuid ? `Project: ${row.project_uuid}` : null
            ].filter(Boolean).join(' | ')
          });
        } else if (row.status === 'skipped') {
          addLogEntry({
            type: 'warning',
            rowIndex: row.row_index + 1,
            title: row.award_title,
            message: 'Skipped (duplicate)',
            details: row.error_message || 'Duplicate found in Pure'
          });
        } else if (row.status === 'failed') {
          addLogEntry({
            type: 'error',
            rowIndex: row.row_index + 1,
            title: row.award_title,
            message: 'Failed',
            details: row.error_message || 'Unknown error'
          });
        }
      });

      // Add summary log entry
      addLogEntry({
        type: 'info',
        title: 'Bulk Creation Completed',
        message: `Created: ${progress.created} | Skipped: ${progress.skipped} | Failed: ${progress.failed}`,
        details: `Total processed: ${progress.processed}`
      });

      // If there were failures, expand all failed rows to show errors
      if (progress.failed > 0) {
        const failedRows = updated.rows
          .filter(r => r.status === 'failed')
          .map(r => r.row_index);
        setExpandedRows(new Set(failedRows));
      }
    } catch (err: any) {
      console.error('Bulk creation error:', err);
      const errorDetail = err.response?.data?.detail || err.message || 'Bulk creation failed';
      addLogEntry({
        type: 'error',
        title: 'Bulk Creation Failed',
        message: errorDetail,
        details: 'Check console for more details'
      });
      setError(`Bulk creation failed: ${errorDetail}`);
    } finally {
      setCreating(false);
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'valid': return 'bg-green-50 text-green-700 border-green-200';
      case 'invalid': return 'bg-red-50 text-red-700 border-red-200';
      case 'success': return 'bg-green-100 text-green-800 border-green-300';
      case 'failed': return 'bg-red-100 text-red-800 border-red-300';
      case 'skipped': return 'bg-yellow-100 text-yellow-800 border-yellow-300';
      default: return 'bg-gray-50 text-gray-700 border-gray-200';
    }
  };

  const renderMatchStatus = (hasUuid: boolean, name: string | undefined, onClick: () => void) => {
    if (hasUuid && name) {
      return (
        <button
          onClick={(e) => { e.stopPropagation(); onClick(); }}
          className="flex items-center gap-1 text-green-700 hover:text-green-800"
        >
          <Check size={14} />
          <span className="text-sm truncate max-w-[150px]">{name}</span>
        </button>
      );
    }
    if (name) {
      return (
        <button
          onClick={(e) => { e.stopPropagation(); onClick(); }}
          className="flex items-center gap-1 text-orange-600 hover:text-orange-700"
        >
          <AlertCircle size={14} />
          <span className="text-sm truncate max-w-[150px]">{name}</span>
        </button>
      );
    }
    return <span className="text-sm text-gray-400">Not set</span>;
  };

  return (
    <div className="max-w-full mx-auto p-4">
      <div className="mb-4">
        <div className="flex items-center justify-end">
          {environment && (
            <div className={`px-4 py-2 rounded-lg ${
              environment.is_staging
                ? 'bg-yellow-100 border-2 border-yellow-400'
                : 'bg-green-100 border-2 border-green-400'
            }`}>
              <div className="text-sm font-semibold">
                {environment.is_staging ? 'STAGING' : 'PRODUCTION'}
              </div>
              <div className="text-xs text-gray-600 mb-1">
                {environment.api_url}
              </div>
              <button
                onClick={async () => {
                  try {
                    const newEnv = environment.is_staging ? 'production' : 'staging';
                    const result = await projectAPI.switchEnvironment(newEnv);
                    if (result.error) {
                      setError(result.error);
                    } else {
                      setEnvironment(result);
                      setSession(null); // Clear current session on env switch
                    }
                  } catch (err) {
                    setError('Failed to switch environment');
                  }
                }}
                className="text-xs text-blue-600 hover:text-blue-800 underline"
              >
                Switch to {environment.is_staging ? 'Production' : 'Staging'}
              </button>
            </div>
          )}
        </div>
      </div>

      {error && (
        <div className="mb-4 p-4 bg-red-50 border border-red-200 text-red-700 rounded flex items-center gap-2">
          <AlertCircle size={20} />
          {error}
          <button onClick={() => setError(null)} className="ml-auto">
            <X size={16} />
          </button>
        </div>
      )}

      {/* File Upload */}
      {!session && (
        <div className="space-y-4">
          {/* How to use section */}
          <div className="bg-white p-6 rounded-lg shadow-md border-l-4 border-[#211A52]">
            <h3 className="text-lg font-semibold text-[#211A52] mb-3">How to Use</h3>
            <ol className="list-decimal list-inside space-y-2 text-sm text-gray-700">
              <li><strong>Download the template</strong> and fill in your awards/projects data</li>
              <li><strong>Upload your Excel file</strong> - the system will auto-match persons and organizations</li>
              <li><strong>Review and fix</strong> any unmatched items (shown in orange)</li>
              <li><strong>Validate</strong> to check for errors before creating</li>
              <li><strong>Create All</strong> or select specific rows to import</li>
            </ol>

            <div className="mt-4 grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="p-3 bg-gray-50 rounded text-sm">
                <strong className="text-[#211A52]">Creation Process:</strong>
                <ol className="list-decimal list-inside mt-1 text-gray-600 space-y-1">
                  <li>Award is created first</li>
                  <li>Project is created (if enabled)</li>
                  <li>Award is linked to Project via cluster</li>
                </ol>
              </div>

              <div className="p-3 bg-gray-50 rounded text-sm">
                <strong className="text-[#211A52]">Duplicate Detection:</strong>
                <ul className="list-disc list-inside mt-1 text-gray-600 space-y-1">
                  <li>Checks by <strong>title</strong> (exact match)</li>
                  <li>Checks by <strong>Internal ID</strong> if provided</li>
                  <li>Checks by <strong>External ID</strong> if provided</li>
                  <li>Skips creation if duplicate found</li>
                </ul>
              </div>

              <div className="p-3 bg-gray-50 rounded text-sm">
                <strong className="text-[#211A52]">Managing Organization:</strong>
                <ul className="list-disc list-inside mt-1 text-gray-600 space-y-1">
                  <li>Set to PI's <strong>first active organization</strong></li>
                  <li>Based on staffOrganizationAssociations</li>
                  <li>Only active associations are used</li>
                </ul>
              </div>

              <div className="p-3 bg-gray-50 rounded text-sm">
                <strong className="text-[#211A52]">Tips:</strong>
                <ul className="list-disc list-inside mt-1 text-gray-600 space-y-1">
                  <li>Use ORCID/AAUID for accurate PI matching</li>
                  <li>Use ROR ID for reliable funder and collaborator matching if possible</li>
                  <li>Use "Select Failed" to retry failed imports</li>
                </ul>
              </div>
            </div>
          </div>

          {/* Upload area */}
          <div className="bg-white p-8 rounded-lg shadow-md border-2 border-dashed border-[#211A52]">
            <div className="text-center">
              {uploading ? (
                <div className="py-4">
                  <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-[#211A52] mx-auto mb-4"></div>
                  <p className="text-lg font-medium text-[#211A52]">Processing Excel file...</p>
                  <p className="mt-2 text-sm text-gray-500">
                    Parsing data and auto-matching persons & organizations
                  </p>
                  <p className="mt-1 text-xs text-gray-400">
                    This may take a while for large files
                  </p>
                </div>
              ) : (
                <>
                  <Upload size={48} className="mx-auto mb-4 text-[#211A52]" />
                  <label className="cursor-pointer">
                    <span className="text-[#211A52] hover:text-[#2d2466] font-medium text-lg">
                      Choose Excel file
                    </span>
                    <input
                      type="file"
                      className="hidden"
                      accept=".xlsx,.xls"
                      onChange={handleFileUpload}
                      disabled={uploading}
                    />
                  </label>
                  <p className="mt-2 text-sm text-gray-500">
                    or drag and drop your .xlsx or .xls file
                  </p>
                  <a
                    href="http://localhost:8000/api/template/download"
                    download="pure_import_template.xlsx"
                    className="mt-4 inline-flex items-center gap-2 text-sm text-[#211A52] hover:text-[#2d2466] font-medium"
                  >
                    <Download size={16} />
                    Download Excel template
                  </a>
                </>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Data Table */}
      {session && (
        <div className="bg-white rounded-lg shadow-md">
          <div className="p-4 border-b flex justify-between items-center">
            <div>
              <h3 className="font-semibold">{session.filename}</h3>
              <p className="text-sm text-gray-600">
                {session.total_rows} rows | Valid: {session.valid_rows} | Invalid: {session.invalid_rows}
              </p>
            </div>
            <div className="flex flex-col gap-2">
              <div className="flex items-center gap-4 text-sm">
                <span className="font-medium text-gray-700">Create:</span>
                <label className="flex items-center gap-1">
                  <input
                    type="radio"
                    value="both"
                    checked={creationMode === 'both'}
                    onChange={(e) => setCreationMode(e.target.value as any)}
                  />
                  <span>Awards + Projects</span>
                </label>
                <label className="flex items-center gap-1">
                  <input
                    type="radio"
                    value="award"
                    checked={creationMode === 'award'}
                    onChange={(e) => setCreationMode(e.target.value as any)}
                  />
                  <span>Awards Only</span>
                </label>
                <label className="flex items-center gap-1">
                  <input
                    type="radio"
                    value="project"
                    checked={creationMode === 'project'}
                    onChange={(e) => setCreationMode(e.target.value as any)}
                  />
                  <span>Projects Only</span>
                </label>
              </div>
              <div className="flex gap-2 items-center">
                <span className="text-sm text-gray-600">Select:</span>
                <button
                  onClick={selectAllRows}
                  className="px-2 py-1 text-xs bg-gray-200 text-gray-700 rounded hover:bg-gray-300"
                >
                  All
                </button>
                <button
                  onClick={deselectAllRows}
                  className="px-2 py-1 text-xs bg-gray-200 text-gray-700 rounded hover:bg-gray-300"
                >
                  None
                </button>
                <button
                  onClick={selectFailedRows}
                  className="px-2 py-1 text-xs bg-red-100 text-red-700 rounded hover:bg-red-200"
                >
                  Failed
                </button>
                <span className="text-sm text-gray-500">({selectedRows.size} selected)</span>
              </div>
              <div className="flex gap-2">
                <button
                  onClick={handleValidate}
                  className="px-4 py-2 bg-[#211A52] text-white rounded hover:bg-[#2d2466]"
                >
                  Validate
                </button>
                <button
                  onClick={() => handleBulkCreate(false)}
                  disabled={creating || session.valid_rows === 0}
                  className="px-4 py-2 bg-green-600 text-white rounded hover:bg-green-700 disabled:bg-gray-300"
                >
                  {creating ? 'Creating...' : `Create All (${session.valid_rows})`}
                </button>
                <button
                  onClick={() => handleBulkCreate(true)}
                  disabled={creating || selectedRows.size === 0}
                  className="px-4 py-2 bg-[#F9C939] text-[#211A52] font-semibold rounded hover:bg-[#e6b82e] disabled:bg-gray-300 disabled:text-gray-500"
                >
                  {creating ? 'Creating...' : `Create Selected (${selectedRows.size})`}
                </button>
                <button
                  onClick={() => setSession(null)}
                  className="px-4 py-2 bg-gray-500 text-white rounded hover:bg-gray-600"
                >
                  Cancel
                </button>
              </div>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-gray-50 border-b">
                <tr>
                  <th className="px-2 py-3 text-left text-xs font-medium text-gray-700 w-8">
                    <input
                      type="checkbox"
                      checked={session.rows.length > 0 && selectedRows.size === session.rows.length}
                      onChange={(e) => e.target.checked ? selectAllRows() : deselectAllRows()}
                      className="rounded"
                    />
                  </th>
                  <th className="px-2 py-3 text-left text-xs font-medium text-gray-700 w-8"></th>
                  <th className="px-2 py-3 text-left text-xs font-medium text-gray-700 w-12">#</th>
                  <th className="px-2 py-3 text-left text-xs font-medium text-gray-700 w-20">Status</th>
                  <th className="px-2 py-3 text-left text-xs font-medium text-gray-700">Award Title</th>
                  <th className="px-2 py-3 text-left text-xs font-medium text-gray-700">PI</th>
                  <th className="px-2 py-3 text-left text-xs font-medium text-gray-700">Funder</th>
                  <th className="px-2 py-3 text-left text-xs font-medium text-gray-700 text-right">Amount (DKK)</th>
                </tr>
              </thead>
              <tbody>
                {session.rows.map((row) => {
                  const isExpanded = expandedRows.has(row.row_index);
                  return (
                    <React.Fragment key={row.row_index}>
                      <tr className="border-b hover:bg-gray-50">
                        <td className="px-2 py-3">
                          <input
                            type="checkbox"
                            checked={selectedRows.has(row.row_index)}
                            onChange={() => toggleRowSelected(row.row_index)}
                            onClick={(e) => e.stopPropagation()}
                            className="rounded"
                          />
                        </td>
                        <td className="px-2 py-3 cursor-pointer" onClick={() => toggleRowExpanded(row.row_index)}>
                          {isExpanded ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
                        </td>
                        <td className="px-2 py-3 text-sm text-gray-600">{row.row_index + 1}</td>
                        <td className="px-2 py-3">
                          <span className={`px-2 py-1 rounded text-xs border ${getStatusColor(row.status)}`}>
                            {row.status}
                          </span>
                        </td>
                        <td className="px-2 py-3 text-sm font-medium">{row.award_title}</td>
                        <td className="px-2 py-3">
                          {renderMatchStatus(!!row.pi_uuid, row.pi_name, () => row.pi_name && handleSearchPerson(row.row_index, row.pi_name, 'pi'))}
                        </td>
                        <td className="px-2 py-3">
                          {renderMatchStatus(!!row.funder_uuid, row.funder_name, () => row.funder_name && handleSearchOrganization(row.row_index, row.funder_name, 'funder'))}
                        </td>
                        <td className="px-2 py-3 text-sm text-right">
                          {row.funding_amount?.toLocaleString()}
                        </td>
                      </tr>

                      {/* Expanded Row Details */}
                      {isExpanded && (
                        <tr className="bg-gray-50">
                          <td colSpan={8} className="px-4 py-4">
                            <div className="grid grid-cols-2 gap-6">
                              {/* Left Column */}
                              <div className="space-y-4">
                                <div>
                                  <h4 className="font-semibold text-sm mb-3 text-gray-700">Award Details</h4>
                                  <div className="space-y-2">
                                    <div>
                                      <label className="block text-xs font-medium text-gray-600 mb-1">Award Type *</label>
                                      <select
                                        value={row.award_type_uri || ''}
                                        onChange={(e) => handleUpdateRow(row.row_index, { award_type_uri: e.target.value })}
                                        className="w-full text-sm border border-gray-300 rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                                      >
                                        <option value="">Select award type...</option>
                                        {awardTypes.map(t => (
                                          <option key={t.uri} value={t.uri}>{t.uri}</option>
                                        ))}
                                      </select>
                                    </div>

                                    <div>
                                      <label className="block text-xs font-medium text-gray-600 mb-1">Short Title</label>
                                      <input
                                        type="text"
                                        value={row.award_short_title || ''}
                                        onChange={(e) => handleUpdateRow(row.row_index, { award_short_title: e.target.value })}
                                        className="w-full text-sm border border-gray-300 rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                                        placeholder="Optional short title"
                                      />
                                    </div>

                                    <div>
                                      <label className="block text-xs font-medium text-gray-600 mb-1">Description</label>
                                      <textarea
                                        value={row.award_description || ''}
                                        onChange={(e) => handleUpdateRow(row.row_index, { award_description: e.target.value })}
                                        className="w-full text-sm border border-gray-300 rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                                        rows={3}
                                        placeholder="Optional description"
                                      />
                                    </div>

                                    <div>
                                      <label className="block text-xs font-medium text-gray-600 mb-1">Internal ID</label>
                                      <input
                                        type="text"
                                        value={row.award_internal_id || ''}
                                        onChange={(e) => handleUpdateRow(row.row_index, { award_internal_id: e.target.value, project_internal_id: e.target.value })}
                                        className="w-full text-sm border border-gray-300 rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                                        placeholder="Optional internal ID (applied to both award & project)"
                                      />
                                    </div>

                                    <div>
                                      <label className="block text-xs font-medium text-gray-600 mb-1">External ID</label>
                                      <input
                                        type="text"
                                        value={row.award_external_id || ''}
                                        onChange={(e) => handleUpdateRow(row.row_index, { award_external_id: e.target.value, project_external_id: e.target.value })}
                                        className="w-full text-sm border border-gray-300 rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                                        placeholder="Optional external ID (applied to both award & project)"
                                      />
                                    </div>

                                    <div>
                                      <label className="block text-xs font-medium text-gray-600 mb-1">Award Date *</label>
                                      <input
                                        type="date"
                                        value={row.award_date || ''}
                                        onChange={(e) => handleUpdateRow(row.row_index, { award_date: e.target.value })}
                                        className="w-full text-sm border border-gray-300 rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                                      />
                                    </div>
                                  </div>
                                </div>

                                <div>
                                  <h4 className="font-semibold text-sm mb-3 text-gray-700">Project (Optional)</h4>
                                  <div className="space-y-2">
                                    <div>
                                      <label className="block text-xs font-medium text-gray-600 mb-1">Project Title</label>
                                      <input
                                        type="text"
                                        value={row.project_title || ''}
                                        onChange={(e) => handleUpdateRow(row.row_index, { project_title: e.target.value })}
                                        className="w-full text-sm border border-gray-300 rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                                        placeholder={creationMode === 'both' ? 'Defaults to award title if empty' : 'Leave empty to skip project creation'}
                                      />
                                    </div>

                                    {(row.project_title || creationMode === 'both') && (
                                      <>
                                        <div>
                                          <label className="block text-xs font-medium text-gray-600 mb-1">Project Type</label>
                                          <select
                                            value={row.project_type_uri || ''}
                                            onChange={(e) => handleUpdateRow(row.row_index, { project_type_uri: e.target.value })}
                                            className="w-full text-sm border border-gray-300 rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                                          >
                                            <option value="">Select project type...</option>
                                            {projectTypes.map(t => (
                                              <option key={t.uri} value={t.uri}>{t.uri}</option>
                                            ))}
                                          </select>
                                        </div>

                                        <div className="grid grid-cols-2 gap-2">
                                          <div>
                                            <label className="block text-xs font-medium text-gray-600 mb-1">Start Date</label>
                                            <input
                                              type="date"
                                              value={row.start_date || ''}
                                              onChange={(e) => handleUpdateRow(row.row_index, { start_date: e.target.value })}
                                              className="w-full text-sm border border-gray-300 rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                                            />
                                          </div>
                                          <div>
                                            <label className="block text-xs font-medium text-gray-600 mb-1">End Date</label>
                                            <input
                                              type="date"
                                              value={row.end_date || ''}
                                              onChange={(e) => handleUpdateRow(row.row_index, { end_date: e.target.value })}
                                              className="w-full text-sm border border-gray-300 rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                                            />
                                          </div>
                                        </div>
                                      </>
                                    )}
                                  </div>
                                </div>
                              </div>

                              {/* Right Column */}
                              <div className="space-y-4">
                                <div>
                                  <h4 className="font-semibold text-sm mb-3 text-gray-700">People</h4>
                                  <div className="space-y-3">
                                    <div>
                                      <label className="block text-xs font-medium text-gray-600 mb-1">Principal Investigator *</label>
                                      {row.pi_uuid ? (
                                        <div className="flex items-center gap-2 p-2 bg-green-50 border border-green-200 rounded">
                                          <Check size={16} className="text-green-600" />
                                          <span className="text-sm flex-1">{row.pi_name}</span>
                                          <button
                                            onClick={() => handleSearchPerson(row.row_index, row.pi_name || '', 'pi')}
                                            className="text-xs text-blue-600 hover:underline"
                                          >
                                            Change
                                          </button>
                                        </div>
                                      ) : (
                                        <button
                                          onClick={() => handleSearchPerson(row.row_index, row.pi_name || '', 'pi')}
                                          className="w-full p-2 border-2 border-orange-300 bg-orange-50 rounded text-sm text-left flex items-center gap-2 hover:bg-orange-100"
                                        >
                                          <Search size={16} className="text-orange-600" />
                                          <span className="flex-1">{row.pi_name || 'Click to search'}</span>
                                        </button>
                                      )}
                                    </div>

                                    <div>
                                      <label className="block text-xs font-medium text-gray-600 mb-2">Co-Investigators</label>
                                      <div className="space-y-1">
                                        {/* Matched CoIs */}
                                        {(row.coi_uuids || []).map((uuid, idx) => (
                                          <div key={idx} className="flex items-center gap-2 p-2 bg-green-50 border border-green-200 rounded">
                                            <Check size={14} className="text-green-600" />
                                            <span className="text-sm flex-1">{row.coi_names?.[idx] || 'Unknown'}</span>
                                            <button
                                              onClick={() => handleRemoveItem(row.row_index, 'coi', idx)}
                                              className="text-red-500 hover:text-red-700"
                                            >
                                              <X size={14} />
                                            </button>
                                          </div>
                                        ))}
                                        {/* Unmatched CoIs from Excel - show as search buttons */}
                                        {(row.coi_names || [])
                                          .filter((_, idx) => !(row.coi_uuids || [])[idx])
                                          .map((name, idx) => (
                                            <button
                                              key={`unmatched-${idx}`}
                                              onClick={() => handleSearchPerson(row.row_index, name, 'coi')}
                                              className="w-full p-2 border-2 border-orange-300 bg-orange-50 rounded text-sm text-left flex items-center gap-2 hover:bg-orange-100"
                                            >
                                              <Search size={14} className="text-orange-600" />
                                              <span className="flex-1">{name}</span>
                                            </button>
                                          ))}
                                        <button
                                          onClick={() => handleSearchPerson(row.row_index, '', 'coi')}
                                          className="w-full p-2 border border-dashed border-gray-300 rounded text-sm text-blue-600 hover:bg-blue-50 flex items-center justify-center gap-2"
                                        >
                                          <Search size={14} />
                                          + Add Co-Investigator
                                        </button>
                                      </div>
                                    </div>
                                  </div>
                                </div>

                                <div>
                                  <h4 className="font-semibold text-sm mb-3 text-gray-700">Funding</h4>
                                  <div className="space-y-3">
                                    <div>
                                      <label className="block text-xs font-medium text-gray-600 mb-1">Funder *</label>
                                      {row.funder_uuid ? (
                                        <div className="flex items-center gap-2 p-2 bg-green-50 border border-green-200 rounded">
                                          <Check size={16} className="text-green-600" />
                                          <span className="text-sm flex-1">{row.funder_name}</span>
                                          <button
                                            onClick={() => handleSearchOrganization(row.row_index, row.funder_name || '', 'funder')}
                                            className="text-xs text-blue-600 hover:underline"
                                          >
                                            Change
                                          </button>
                                        </div>
                                      ) : (
                                        <button
                                          onClick={() => handleSearchOrganization(row.row_index, row.funder_name || '', 'funder')}
                                          className="w-full p-2 border-2 border-orange-300 bg-orange-50 rounded text-sm text-left flex items-center gap-2 hover:bg-orange-100"
                                        >
                                          <Search size={16} className="text-orange-600" />
                                          <span className="flex-1">{row.funder_name || 'Click to search'}</span>
                                        </button>
                                      )}
                                    </div>

                                    <div>
                                      <label className="block text-xs font-medium text-gray-600 mb-1">Amount (DKK) *</label>
                                      <input
                                        type="number"
                                        value={row.funding_amount || ''}
                                        onChange={(e) => handleUpdateRow(row.row_index, { funding_amount: parseFloat(e.target.value) })}
                                        className="w-full text-sm border border-gray-300 rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                                      />
                                    </div>

                                    <div>
                                      <label className="block text-xs font-medium text-gray-600 mb-2">Collaborators</label>
                                      <div className="space-y-1">
                                        {/* Matched Collaborators */}
                                        {(row.collaborator_uuids || []).map((uuid, idx) => (
                                          <div key={idx} className="flex items-center gap-2 p-2 bg-green-50 border border-green-200 rounded">
                                            <Check size={14} className="text-green-600" />
                                            <span className="text-sm flex-1">{row.collaborator_names?.[idx] || 'Unknown'}</span>
                                            <button
                                              onClick={() => handleRemoveItem(row.row_index, 'collaborator', idx)}
                                              className="text-red-500 hover:text-red-700"
                                            >
                                              <X size={14} />
                                            </button>
                                          </div>
                                        ))}
                                        {/* Unmatched Collaborators from Excel - show as search buttons */}
                                        {(row.collaborator_names || [])
                                          .filter((_, idx) => !(row.collaborator_uuids || [])[idx])
                                          .map((name, idx) => (
                                            <button
                                              key={`unmatched-${idx}`}
                                              onClick={() => handleSearchOrganization(row.row_index, name, 'collaborator')}
                                              className="w-full p-2 border-2 border-orange-300 bg-orange-50 rounded text-sm text-left flex items-center gap-2 hover:bg-orange-100"
                                            >
                                              <Search size={14} className="text-orange-600" />
                                              <span className="flex-1">{name}</span>
                                            </button>
                                          ))}
                                        <button
                                          onClick={() => handleSearchOrganization(row.row_index, '', 'collaborator')}
                                          className="w-full p-2 border border-dashed border-gray-300 rounded text-sm text-blue-600 hover:bg-blue-50 flex items-center justify-center gap-2"
                                        >
                                          <Search size={14} />
                                          + Add Collaborator
                                        </button>
                                      </div>
                                    </div>
                                  </div>
                                </div>

                                {(row.validation_errors && row.validation_errors.length > 0) || row.error_message ? (
                                  <div className="p-3 bg-red-50 border border-red-200 rounded">
                                    {row.validation_errors && row.validation_errors.length > 0 && (
                                      <>
                                        <div className="text-xs font-semibold text-red-700 mb-1">Validation Errors:</div>
                                        <ul className="text-xs text-red-600 list-disc list-inside mb-2">
                                          {row.validation_errors.map((err, idx) => (
                                            <li key={idx}>{err}</li>
                                          ))}
                                        </ul>
                                      </>
                                    )}
                                    {row.error_message && (
                                      <>
                                        <div className="text-xs font-semibold text-red-700 mb-1">Error:</div>
                                        <div className="text-xs text-red-600 whitespace-pre-wrap">{row.error_message}</div>
                                      </>
                                    )}
                                  </div>
                                ) : null}
                              </div>
                            </div>
                          </td>
                        </tr>
                      )}
                    </React.Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Activity Log */}
      {showLog && activityLog.length > 0 && (
        <div className="mt-4 bg-white rounded-lg shadow-md border border-gray-200">
          <div className="p-3 border-b bg-gray-50 flex justify-between items-center">
            <h3 className="font-semibold text-sm text-gray-700">Activity Log</h3>
            <div className="flex gap-2">
              <button
                onClick={clearLog}
                className="text-xs text-gray-500 hover:text-gray-700"
              >
                Clear
              </button>
              <button
                onClick={() => setShowLog(false)}
                className="text-xs text-gray-500 hover:text-gray-700"
              >
                Hide
              </button>
            </div>
          </div>
          <div className="max-h-80 overflow-y-auto">
            {activityLog.map((entry, idx) => (
              <div
                key={idx}
                className={`px-3 py-2 border-b last:border-b-0 text-sm ${
                  entry.type === 'success' ? 'bg-green-50' :
                  entry.type === 'warning' ? 'bg-yellow-50' :
                  entry.type === 'error' ? 'bg-red-50' :
                  'bg-gray-50'
                }`}
              >
                <div className="flex items-start gap-2">
                  <span className={`mt-0.5 ${
                    entry.type === 'success' ? 'text-green-600' :
                    entry.type === 'warning' ? 'text-yellow-600' :
                    entry.type === 'error' ? 'text-red-600' :
                    'text-blue-600'
                  }`}>
                    {entry.type === 'success' ? '✓' :
                     entry.type === 'warning' ? '⚠' :
                     entry.type === 'error' ? '✗' :
                     'ℹ'}
                  </span>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      {entry.rowIndex && (
                        <span className="text-xs font-mono bg-gray-200 px-1 rounded">
                          #{entry.rowIndex}
                        </span>
                      )}
                      <span className="font-medium truncate">{entry.title}</span>
                    </div>
                    <div className={`text-xs ${
                      entry.type === 'success' ? 'text-green-700' :
                      entry.type === 'warning' ? 'text-yellow-700' :
                      entry.type === 'error' ? 'text-red-700' :
                      'text-gray-600'
                    }`}>
                      {entry.message}
                    </div>
                    {entry.details && (
                      <div className="text-xs text-gray-500 mt-0.5 font-mono break-all">
                        {entry.details}
                      </div>
                    )}
                  </div>
                  <span className="text-xs text-gray-400 whitespace-nowrap">
                    {entry.timestamp.toLocaleTimeString()}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Toggle Log Button (when hidden) */}
      {!showLog && activityLog.length > 0 && (
        <div className="mt-4">
          <button
            onClick={() => setShowLog(true)}
            className="text-sm text-[#211A52] hover:underline"
          >
            Show Activity Log ({activityLog.length} entries)
          </button>
        </div>
      )}

      {/* Search Modal */}
      <SearchModal
        isOpen={searchModal.isOpen}
        onClose={() => setSearchModal({ ...searchModal, isOpen: false })}
        title={searchModal.title}
        searchQuery={searchModal.searchQuery}
        results={searchModal.results}
        onSelect={searchModal.onSelect}
        type={searchModal.type}
        onSearch={searchModal.onSearch}
      />
    </div>
  );
};
