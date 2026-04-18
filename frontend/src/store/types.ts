export type StepStatus = 'pending' | 'active' | 'completed';

export interface PipelineStep {
    id: string;
    status: StepStatus;
}

export interface Metric {
    label: string;
    value: string;
    valueColor: string;
}

export interface Recommendation {
    country: string;
    subtitle: string;
    roi: string;
    npv: string;
    carbonPass: 'Compliant' | 'Risk Area';
    payback: string;
    selected: boolean;
    recommended: boolean;
}

export interface StrategyState {
    query: string;
    pipelineSteps: PipelineStep[];
    isApprovalRequired: boolean;
    qualityScore: number;
    metrics: Metric[];
    recommendations: Recommendation[];
    summary: string;
    fullReport?: Record<string, any> | null;
}

// ==== Phase 1 Additions ====

export interface HistorySession {
    objective: string;
    verdict: string;
    score: number;
    attempts?: number;
    conversation_id?: string;
    report?: Record<string, any>;
}

export interface HistoryState {
    sessions: HistorySession[];
    isLoading: boolean;
    error: string | null;
}

export interface PreferencesState {
    userId: string;
    preferences: Record<string, any>;
    isLoading: boolean;
    error: string | null;
}
