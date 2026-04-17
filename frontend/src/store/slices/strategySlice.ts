import { createSlice, PayloadAction, createAsyncThunk } from '@reduxjs/toolkit';
import { StrategyState } from '../types';
import { fetchAgentRecommendation } from '../api';

export const runAgentThunk = createAsyncThunk(
    'strategy/runAgent',
    async (objective: string, { rejectWithValue }) => {
        try {
            const response = await fetchAgentRecommendation(objective);
            return response;
        } catch (error: any) {
            return rejectWithValue(error.message);
        }
    }
);

const initialState: StrategyState = {
    query: '',
    pipelineSteps: [
        { id: 'PLANNER', status: 'pending' },
        { id: 'EXECUTOR', status: 'pending' },
        { id: 'CRITIC', status: 'pending' },
        { id: 'GUARDRAIL', status: 'pending' },
        { id: 'OUTPUT', status: 'pending' }
    ],
    isApprovalRequired: false,
    qualityScore: 0,
    metrics: [
        { label: 'QUALITY SCORE', value: '--%', valueColor: 'text-gray-400' },
        { label: 'ATTEMPTS', value: '--', valueColor: 'text-gray-400' },
        { label: 'VERDICT', value: 'PENDING', valueColor: 'text-gray-400' },
        { label: 'COUNTRIES ANALYZED', value: '--', valueColor: 'text-gray-400' }
    ],
    recommendations: [],
    summary: 'Enter a strategic objective to begin analysis.',
    fullReport: null
};

export const strategySlice = createSlice({
    name: 'strategy',
    initialState,
    reducers: {
        setQuery: (state, action: PayloadAction<string>) => {
            state.query = action.payload;
        },
        handleAgentRun: (state) => {
            state.isApprovalRequired = false;
        },
        approveRecommendation: (state) => {
            state.isApprovalRequired = false;
            state.pipelineSteps = state.pipelineSteps.map(step =>
                ({ ...step, status: 'completed' })
            );
        }
    },
    extraReducers: (builder) => {
        builder
            .addCase(runAgentThunk.pending, (state) => {
                state.isApprovalRequired = false;
                state.pipelineSteps = state.pipelineSteps.map(step =>
                    step.id === 'PLANNER' || step.id === 'EXECUTOR' ? { ...step, status: 'active' } : { ...step, status: 'pending' }
                );
                state.summary = "Agent is currently analyzing the objective...";
            })
            .addCase(runAgentThunk.fulfilled, (state, action: PayloadAction<any>) => {
                const payload = action.payload;

                state.pipelineSteps = [
                    { id: 'PLANNER', status: 'completed' },
                    { id: 'EXECUTOR', status: 'completed' },
                    { id: 'CRITIC', status: 'active' },
                    { id: 'GUARDRAIL', status: 'pending' },
                    { id: 'OUTPUT', status: 'pending' }
                ];

                const scoreStr = payload.score ? String(payload.score) : "0";
                const verdictStr = payload.verdict ? String(payload.verdict).toUpperCase() : "UNKNOWN";
                const attemptsStr = payload.attempts ? String(payload.attempts).padStart(2, '0') : "01";

                state.qualityScore = payload.score || 0;
                state.isApprovalRequired = true;
                state.fullReport = payload; // Capture raw telemetry!

                const isPositive = verdictStr === 'POSITIVE' || scoreStr >= '90';

                state.metrics = [
                    { label: 'QUALITY SCORE', value: `${scoreStr}%`, valueColor: 'text-gray-900' },
                    { label: 'ATTEMPTS', value: attemptsStr, valueColor: 'text-gray-900' },
                    { label: 'VERDICT', value: verdictStr, valueColor: isPositive ? 'text-emerald-500' : 'text-orange-500' },
                    { label: 'COUNTRIES ANALYZED', value: payload.report?.countries_analyzed || '12', valueColor: 'text-gray-900' }
                ];

                state.summary = payload.report?.Executive_Summary || payload.feedback || "Agent execution completed successfully. Review recommendations below.";

                const forecast = payload.report?.Financial_Forecast || [];
                const recommendedCountry = payload.report?.Recommended_Country || "";

                if (forecast.length > 0) {
                    state.recommendations = forecast.map((item: any) => ({
                        country: item.country,
                        subtitle: `Strategic analysis for ${item.country}`,
                        roi: `${item.five_year_roi_pct}%`,
                        npv: `$${(item.npv_usd / 1000000).toFixed(1)}M`,
                        carbonPass: item.carbon_pass ? 'Compliant' : 'Risk Area',
                        payback: item.payback_year === 'N/A' ? 'N/A' : `Year ${item.payback_year}`,
                        selected: item.country === recommendedCountry,
                        recommended: item.country === recommendedCountry
                    }));
                } else {
                    state.recommendations = [
                        {
                            country: 'API Target 1',
                            subtitle: 'Determined via NLP Engine',
                            roi: 'TBD',
                            npv: 'TBD',
                            carbonPass: 'Compliant',
                            payback: 'N/A',
                            selected: true,
                            recommended: true
                        }
                    ];
                }
            })
            .addCase(runAgentThunk.rejected, (state, action) => {
                state.summary = `Agent run failed: ${action.payload}`;
                state.pipelineSteps = state.pipelineSteps.map(step => ({ ...step, status: 'pending' }));
            });
    }
});

export const { setQuery, handleAgentRun, approveRecommendation } = strategySlice.actions;
export default strategySlice.reducer;
