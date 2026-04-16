import { StrategyState, HistorySession } from './types';

export interface RecommendRequest {
    objective: string;
    user_id?: string;
}

export interface PreferenceUpdateRequest {
    user_id: string;
    preferences: Record<string, any>;
}

const getBaseUrl = () => process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';

// API Fetchers
export const fetchAgentRecommendation = async (objective: string): Promise<Partial<StrategyState>> => {
    const payload: RecommendRequest = { objective, user_id: 'default' };

    const response = await fetch(`${getBaseUrl()}/recommend`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
    });

    if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || 'Failed to fetch recommendation');
    }

    return response.json();
};

export const fetchHistoryFromApi = async (userId: string = "default"): Promise<HistorySession[]> => {
    const response = await fetch(`${getBaseUrl()}/history/${userId}`);

    if (!response.ok) {
        throw new Error('Failed to fetch history');
    }

    const data = await response.json();
    return data.session_history || [];
};

export const fetchPreferencesFromApi = async (userId: string = "default"): Promise<Record<string, any>> => {
    const response = await fetch(`${getBaseUrl()}/preferences/${userId}`);

    if (!response.ok) {
        throw new Error('Failed to fetch preferences');
    }

    const data = await response.json();
    return data.preferences || {};
};

export const savePreferencesToApi = async (userId: string = "default", preferences: Record<string, any>): Promise<boolean> => {
    const payload: PreferenceUpdateRequest = { user_id: userId, preferences };

    const response = await fetch(`${getBaseUrl()}/preferences`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
    });

    if (!response.ok) {
        throw new Error('Failed to update preferences');
    }

    const data = await response.json();
    return data.success;
};
