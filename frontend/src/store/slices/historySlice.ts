import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import { HistoryState, HistorySession } from '../types';
import { fetchHistoryFromApi } from '../api';

export const fetchHistoryThunk = createAsyncThunk(
    'history/fetchHistory',
    async (userId: string | undefined, { rejectWithValue }) => {
        try {
            const response = await fetchHistoryFromApi(userId);
            return response;
        } catch (error: any) {
            return rejectWithValue(error.message);
        }
    }
);

const initialState: HistoryState = {
    sessions: [],
    isLoading: false,
    error: null,
};

export const historySlice = createSlice({
    name: 'history',
    initialState,
    reducers: {},
    extraReducers: (builder) => {
        builder
            .addCase(fetchHistoryThunk.pending, (state) => {
                state.isLoading = true;
                state.error = null;
            })
            .addCase(fetchHistoryThunk.fulfilled, (state, action: PayloadAction<HistorySession[]>) => {
                state.isLoading = false;
                state.sessions = action.payload;
            })
            .addCase(fetchHistoryThunk.rejected, (state, action) => {
                state.isLoading = false;
                state.error = (action.payload as string) || 'Failed to load history';
            });
    }
});

export default historySlice.reducer;
