import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import { PreferencesState } from '../types';
import { fetchPreferencesFromApi, savePreferencesToApi } from '../api';

export const fetchPreferencesThunk = createAsyncThunk(
    'preferences/fetchPreferences',
    async (userId: string | undefined, { rejectWithValue }) => {
        try {
            const response = await fetchPreferencesFromApi(userId);
            return response;
        } catch (error: any) {
            return rejectWithValue(error.message);
        }
    }
);

export const updatePreferencesThunk = createAsyncThunk(
    'preferences/updatePreferences',
    async (payload: { userId: string; prefs: Record<string, any> }, { rejectWithValue }) => {
        try {
            await savePreferencesToApi(payload.userId, payload.prefs);
            return payload.prefs;
        } catch (error: any) {
            return rejectWithValue(error.message);
        }
    }
);

const initialState: PreferencesState = {
    userId: 'default',
    preferences: {},
    isLoading: false,
    error: null,
};

export const preferencesSlice = createSlice({
    name: 'preferences',
    initialState,
    reducers: {
        setLocalPreference: (state, action: PayloadAction<{ key: string; value: any }>) => {
            state.preferences[action.payload.key] = action.payload.value;
        }
    },
    extraReducers: (builder) => {
        builder
            .addCase(fetchPreferencesThunk.pending, (state) => {
                state.isLoading = true;
                state.error = null;
            })
            .addCase(fetchPreferencesThunk.fulfilled, (state, action: PayloadAction<Record<string, any>>) => {
                state.isLoading = false;
                state.preferences = action.payload;
            })
            .addCase(fetchPreferencesThunk.rejected, (state, action) => {
                state.isLoading = false;
                state.error = (action.payload as string) || 'Failed to load preferences';
            })
            .addCase(updatePreferencesThunk.pending, (state) => {
                state.isLoading = true;
            })
            .addCase(updatePreferencesThunk.fulfilled, (state, action: PayloadAction<Record<string, any>>) => {
                state.isLoading = false;
                state.preferences = action.payload;
            });
    }
});

export const { setLocalPreference } = preferencesSlice.actions;
export default preferencesSlice.reducer;
