import React, { createContext, useContext, useState, useEffect } from 'react';

const AnalysisContext = createContext(null);

const STORAGE_KEY_DATA = 'ai_business_validator_analysis';
const STORAGE_KEY_IDEA = 'ai_business_validator_idea';

export function AnalysisProvider({ children }) {
  const [currentAnalysis, setCurrentAnalysisState] = useState(() => {
    try {
      const saved = sessionStorage.getItem(STORAGE_KEY_DATA) || localStorage.getItem(STORAGE_KEY_DATA);
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });

  const [currentIdea, setCurrentIdeaState] = useState(() => {
    try {
      const saved = sessionStorage.getItem(STORAGE_KEY_IDEA) || localStorage.getItem(STORAGE_KEY_IDEA);
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const setCurrentAnalysis = (data) => {
    setCurrentAnalysisState(data);
    try {
      if (data) {
        const jsonStr = JSON.stringify(data);
        sessionStorage.setItem(STORAGE_KEY_DATA, jsonStr);
        localStorage.setItem(STORAGE_KEY_DATA, jsonStr);
      } else {
        sessionStorage.removeItem(STORAGE_KEY_DATA);
        localStorage.removeItem(STORAGE_KEY_DATA);
      }
    } catch (e) {
      console.warn('Storage write failed:', e);
    }
  };

  const setCurrentIdea = (idea) => {
    setCurrentIdeaState(idea);
    try {
      if (idea) {
        const jsonStr = JSON.stringify(idea);
        sessionStorage.setItem(STORAGE_KEY_IDEA, jsonStr);
        localStorage.setItem(STORAGE_KEY_IDEA, jsonStr);
      } else {
        sessionStorage.removeItem(STORAGE_KEY_IDEA);
        localStorage.removeItem(STORAGE_KEY_IDEA);
      }
    } catch (e) {
      console.warn('Storage write failed:', e);
    }
  };

  const clearAnalysis = () => {
    setCurrentAnalysis(null);
    setCurrentIdea(null);
    setError(null);
  };

  return (
    <AnalysisContext.Provider
      value={{
        currentAnalysis,
        setCurrentAnalysis,
        currentIdea,
        setCurrentIdea,
        loading,
        setLoading,
        error,
        setError,
        clearAnalysis,
      }}
    >
      {children}
    </AnalysisContext.Provider>
  );
}

export function useAnalysis() {
  const context = useContext(AnalysisContext);
  if (!context) {
    throw new Error('useAnalysis must be used within an AnalysisProvider');
  }
  return context;
}
