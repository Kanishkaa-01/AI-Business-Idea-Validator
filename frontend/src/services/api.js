import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 90000, // 90 seconds timeout for comprehensive LLM evaluation
});

/**
 * Submits a business idea to the FastAPI backend for Pydantic validation
 * and PydanticAI/Gemini analysis.
 *
 * @param {Object} ideaData - The business idea input fields
 * @returns {Promise<Object>} The structured BusinessAnalysisResponse
 */
export async function analyzeBusinessIdea(ideaData) {
  try {
    const payload = {
      title: ideaData.title?.trim(),
      description: ideaData.description?.trim(),
      industry: ideaData.industry?.trim(),
      target_audience: ideaData.target_audience?.trim(),
      target_market: ideaData.target_market?.trim(),
      business_type: ideaData.business_type?.trim(),
      estimated_budget: Number(ideaData.estimated_budget),
      currency: (ideaData.currency || 'INR').trim().toUpperCase(),
    };

    const response = await apiClient.post('/api/analysis/analyze', payload);
    return response.data;
  } catch (error) {
    if (error.response) {
      const { status, data } = error.response;

      if (status === 422) {
        // Pydantic validation error formatting
        let msg = 'Validation failed: ';
        if (Array.isArray(data?.detail)) {
          msg += data.detail.map((err) => `${err.loc?.slice(1).join('.') || 'field'}: ${err.msg}`).join('; ');
        } else if (typeof data?.detail === 'string') {
          msg += data.detail;
        } else {
          msg += 'Please verify that all fields meet requirements.';
        }
        throw new Error(msg);
      }

      if (status === 429) {
        throw new Error('Gemini API rate limit or quota exceeded. Please wait a few moments before trying again.');
      }

      if (status === 503) {
        throw new Error(data?.detail || 'AI Service is currently unavailable. Please verify backend/.env configuration.');
      }

      if (status === 502) {
        throw new Error(data?.detail || 'AI service communication error. Please check internet connection and retry.');
      }

      if (status === 401) {
        throw new Error('Authentication failed with Google Gemini API. Please check the GEMINI_API_KEY in backend/.env.');
      }

      throw new Error(data?.detail || `Server returned error (${status}). Please try again later.`);
    } else if (error.request) {
      // Network failure or backend down
      throw new Error(
        `Unable to reach the backend server at ${API_BASE_URL}. Ensure FastAPI is running on port 8000.`
      );
    } else {
      throw new Error(error.message || 'An unexpected error occurred while preparing your request.');
    }
  }
}

/**
 * Retrieves all saved business idea evaluations from PostgreSQL.
 *
 * @returns {Promise<Array<Object>>} Array of summarized history items
 */
export async function getAnalysisHistory() {
  try {
    const response = await apiClient.get('/api/history');
    return response.data;
  } catch (error) {
    if (error.response) {
      throw new Error(error.response.data?.detail || `Failed to fetch history (Status ${error.response.status}).`);
    } else if (error.request) {
      throw new Error(`Unable to reach backend server at ${API_BASE_URL}. Ensure FastAPI is running.`);
    } else {
      throw new Error(error.message || 'Failed to retrieve analysis history.');
    }
  }
}

/**
 * Retrieves a single complete saved analysis report with parent idea metadata.
 *
 * @param {number|string} analysisId - The analysis ID
 * @returns {Promise<Object>} The SavedAnalysisDetailResponse
 */
export async function getAnalysisById(analysisId) {
  try {
    const response = await apiClient.get(`/api/history/${analysisId}`);
    return response.data;
  } catch (error) {
    if (error.response) {
      if (error.response.status === 404) {
        throw new Error(`Analysis #${analysisId} was not found in the database.`);
      }
      throw new Error(error.response.data?.detail || `Failed to fetch analysis #${analysisId}.`);
    } else if (error.request) {
      throw new Error(`Unable to reach backend server at ${API_BASE_URL}. Ensure FastAPI is running.`);
    } else {
      throw new Error(error.message || `Failed to load analysis #${analysisId}.`);
    }
  }
}

/**
 * Deletes a saved analysis by ID from PostgreSQL.
 *
 * @param {number|string} analysisId - The analysis ID
 * @returns {Promise<Object>} Deletion confirmation response
 */
export async function deleteAnalysis(analysisId) {
  try {
    const response = await apiClient.delete(`/api/history/${analysisId}`);
    return response.data;
  } catch (error) {
    if (error.response) {
      if (error.response.status === 404) {
        throw new Error(`Analysis #${analysisId} does not exist or has already been deleted.`);
      }
      throw new Error(error.response.data?.detail || `Failed to delete analysis #${analysisId}.`);
    } else if (error.request) {
      throw new Error(`Unable to reach backend server at ${API_BASE_URL}. Ensure FastAPI is running.`);
    } else {
      throw new Error(error.message || `Failed to delete analysis #${analysisId}.`);
    }
  }
}

export default apiClient;



