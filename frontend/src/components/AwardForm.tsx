import React, { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { projectAPI } from '../services/api';
import type { AwardInput, ProjectType, PersonLookup, OrganizationLookup } from '../types';
import { Search, Plus, Trash2 } from 'lucide-react';

interface AwardFormProps {
  onSuccess?: (result: any) => void;
}

export const AwardForm: React.FC<AwardFormProps> = ({ onSuccess }) => {
  const { register, handleSubmit, formState: { errors }, watch, setValue } = useForm<AwardInput>();
  const [projectTypes, setProjectTypes] = useState<ProjectType[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Lookup states
  const [piSearch, setPiSearch] = useState('');
  const [piResults, setPiResults] = useState<PersonLookup[]>([]);
  const [selectedPI, setSelectedPI] = useState<PersonLookup | null>(null);

  const [funderSearch, setFunderSearch] = useState('');
  const [funderResults, setFunderResults] = useState<OrganizationLookup[]>([]);
  const [selectedFunder, setSelectedFunder] = useState<OrganizationLookup | null>(null);

  const [coInvestigators, setCoInvestigators] = useState<PersonLookup[]>([]);
  const [collaborators, setCollaborators] = useState<OrganizationLookup[]>([]);

  const isCollaborative = watch('collaborative');

  useEffect(() => {
    loadProjectTypes();
  }, []);

  const loadProjectTypes = async () => {
    try {
      const types = await projectAPI.getProjectTypes();
      setProjectTypes(types);
    } catch (err: any) {
      setError('Failed to load project types');
    }
  };

  const searchPI = async () => {
    try {
      const results = await projectAPI.lookupPerson({ name: piSearch });
      setPiResults(results);
    } catch (err: any) {
      setError('Failed to search for person');
    }
  };

  const searchFunder = async () => {
    try {
      const results = await projectAPI.lookupOrganization({ name: funderSearch });
      setFunderResults(results);
    } catch (err: any) {
      setError('Failed to search for organization');
    }
  };

  const onSubmit = async (data: AwardInput) => {
    setLoading(true);
    setError(null);
    setSuccess(null);

    try {
      // Build the award input with selected values
      const awardInput: AwardInput = {
        ...data,
        principal_investigator: {
          uuid: selectedPI?.uuid,
          name: selectedPI ? `${selectedPI.first_name} ${selectedPI.last_name}` : undefined,
        },
        funder: {
          uuid: selectedFunder?.uuid,
          name: selectedFunder?.name,
        },
        co_investigators: coInvestigators.map(ci => ({
          uuid: ci.uuid,
          name: `${ci.first_name} ${ci.last_name}`,
        })),
        collaborating_organizations: collaborators.map(collab => ({
          uuid: collab.uuid,
          name: collab.name,
        })),
      };

      const result = await projectAPI.createAward(awardInput);
      setSuccess(`Award created successfully! UUID: ${result.uuid}`);
      if (onSuccess) onSuccess(result);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to create award');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto p-6 bg-white rounded-lg shadow-md">
      <h2 className="text-2xl font-bold mb-6">Create Award</h2>

      {error && (
        <div className="mb-4 p-4 bg-red-50 border border-red-200 text-red-700 rounded">
          {error}
        </div>
      )}

      {success && (
        <div className="mb-4 p-4 bg-green-50 border border-green-200 text-green-700 rounded">
          {success}
        </div>
      )}

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        {/* Project Type */}
        <div>
          <label className="block text-sm font-medium mb-2">Project Type *</label>
          <select
            {...register('type_uri', { required: 'Project type is required' })}
            className="w-full p-2 border rounded focus:ring-2 focus:ring-blue-500"
          >
            <option value="">Select a type</option>
            {projectTypes.map(type => (
              <option key={type.uri} value={type.uri}>
                {type.term}
              </option>
            ))}
          </select>
          {errors.type_uri && (
            <p className="text-red-500 text-sm mt-1">{errors.type_uri.message}</p>
          )}
        </div>

        {/* Title */}
        <div>
          <label className="block text-sm font-medium mb-2">Title *</label>
          <input
            type="text"
            {...register('title', { required: 'Title is required' })}
            className="w-full p-2 border rounded focus:ring-2 focus:ring-blue-500"
          />
          {errors.title && (
            <p className="text-red-500 text-sm mt-1">{errors.title.message}</p>
          )}
        </div>

        {/* Short Title */}
        <div>
          <label className="block text-sm font-medium mb-2">Short Title</label>
          <input
            type="text"
            {...register('short_title')}
            className="w-full p-2 border rounded focus:ring-2 focus:ring-blue-500"
          />
        </div>

        {/* Description */}
        <div>
          <label className="block text-sm font-medium mb-2">Description</label>
          <textarea
            {...register('description')}
            rows={4}
            className="w-full p-2 border rounded focus:ring-2 focus:ring-blue-500"
          />
        </div>

        {/* Principal Investigator */}
        <div>
          <label className="block text-sm font-medium mb-2">Principal Investigator *</label>
          {selectedPI ? (
            <div className="p-3 bg-blue-50 border border-blue-200 rounded flex justify-between items-center">
              <div>
                <p className="font-medium">{selectedPI.first_name} {selectedPI.last_name}</p>
                {selectedPI.orcid && <p className="text-sm text-gray-600">ORCID: {selectedPI.orcid}</p>}
                {selectedPI.active_departments.length > 0 && (
                  <p className="text-sm text-gray-600">
                    Department: {selectedPI.active_departments[0].name}
                  </p>
                )}
              </div>
              <button
                type="button"
                onClick={() => setSelectedPI(null)}
                className="text-red-500 hover:text-red-700"
              >
                <Trash2 size={20} />
              </button>
            </div>
          ) : (
            <div className="space-y-2">
              <div className="flex gap-2">
                <input
                  type="text"
                  value={piSearch}
                  onChange={(e) => setPiSearch(e.target.value)}
                  placeholder="Search by name or ORCID"
                  className="flex-1 p-2 border rounded focus:ring-2 focus:ring-blue-500"
                />
                <button
                  type="button"
                  onClick={searchPI}
                  className="px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600 flex items-center gap-2"
                >
                  <Search size={20} /> Search
                </button>
              </div>
              {piResults.length > 0 && (
                <div className="border rounded max-h-60 overflow-y-auto">
                  {piResults.map(person => (
                    <div
                      key={person.uuid}
                      onClick={() => {
                        setSelectedPI(person);
                        setPiResults([]);
                      }}
                      className="p-3 hover:bg-gray-50 cursor-pointer border-b last:border-b-0"
                    >
                      <p className="font-medium">{person.first_name} {person.last_name}</p>
                      {person.orcid && <p className="text-sm text-gray-600">ORCID: {person.orcid}</p>}
                      {person.active_departments.length > 0 && (
                        <p className="text-sm text-gray-600">
                          {person.active_departments.map(d => d.name).join(', ')}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Funder */}
        <div>
          <label className="block text-sm font-medium mb-2">Funder *</label>
          {selectedFunder ? (
            <div className="p-3 bg-blue-50 border border-blue-200 rounded flex justify-between items-center">
              <div>
                <p className="font-medium">{selectedFunder.name}</p>
                {selectedFunder.ror_id && (
                  <p className="text-sm text-gray-600">ROR: {selectedFunder.ror_id}</p>
                )}
              </div>
              <button
                type="button"
                onClick={() => setSelectedFunder(null)}
                className="text-red-500 hover:text-red-700"
              >
                <Trash2 size={20} />
              </button>
            </div>
          ) : (
            <div className="space-y-2">
              <div className="flex gap-2">
                <input
                  type="text"
                  value={funderSearch}
                  onChange={(e) => setFunderSearch(e.target.value)}
                  placeholder="Search by name or ROR ID"
                  className="flex-1 p-2 border rounded focus:ring-2 focus:ring-blue-500"
                />
                <button
                  type="button"
                  onClick={searchFunder}
                  className="px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600 flex items-center gap-2"
                >
                  <Search size={20} /> Search
                </button>
              </div>
              {funderResults.length > 0 && (
                <div className="border rounded max-h-60 overflow-y-auto">
                  {funderResults.map(org => (
                    <div
                      key={org.uuid}
                      onClick={() => {
                        setSelectedFunder(org);
                        setFunderResults([]);
                      }}
                      className="p-3 hover:bg-gray-50 cursor-pointer border-b last:border-b-0"
                    >
                      <p className="font-medium">{org.name}</p>
                      {org.ror_id && <p className="text-sm text-gray-600">ROR: {org.ror_id}</p>}
                      {org.type && <p className="text-sm text-gray-600">Type: {org.type}</p>}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Funding Amount */}
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium mb-2">Funding Amount *</label>
            <input
              type="number"
              step="0.01"
              {...register('funding_amount', { required: 'Funding amount is required', min: 0 })}
              className="w-full p-2 border rounded focus:ring-2 focus:ring-blue-500"
            />
            {errors.funding_amount && (
              <p className="text-red-500 text-sm mt-1">{errors.funding_amount.message}</p>
            )}
          </div>
          <div>
            <label className="block text-sm font-medium mb-2">Currency</label>
            <input
              type="text"
              {...register('currency')}
              defaultValue="DKK"
              className="w-full p-2 border rounded focus:ring-2 focus:ring-blue-500"
            />
          </div>
        </div>

        {/* Award Date */}
        <div>
          <label className="block text-sm font-medium mb-2">Award Date *</label>
          <input
            type="date"
            {...register('award_date', { required: 'Award date is required' })}
            className="w-full p-2 border rounded focus:ring-2 focus:ring-blue-500"
          />
          {errors.award_date && (
            <p className="text-red-500 text-sm mt-1">{errors.award_date.message}</p>
          )}
        </div>

        {/* Project Dates */}
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium mb-2">Start Date</label>
            <input
              type="date"
              {...register('start_date')}
              className="w-full p-2 border rounded focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-2">End Date</label>
            <input
              type="date"
              {...register('end_date')}
              className="w-full p-2 border rounded focus:ring-2 focus:ring-blue-500"
            />
          </div>
        </div>

        {/* Collaborative */}
        <div>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              {...register('collaborative')}
              className="w-4 h-4"
            />
            <span className="text-sm font-medium">Collaborative Project</span>
          </label>
        </div>

        {/* Submit */}
        <button
          type="submit"
          disabled={loading || !selectedPI || !selectedFunder}
          className="w-full py-3 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed"
        >
          {loading ? 'Creating Award...' : 'Create Award'}
        </button>
      </form>
    </div>
  );
};
