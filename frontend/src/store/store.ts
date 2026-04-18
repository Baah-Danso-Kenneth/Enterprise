import { configureStore } from '@reduxjs/toolkit';
import strategyReducer from './slices/strategySlice';
import historyReducer from './slices/historySlice';
import preferencesReducer from './slices/preferencesSlice';

export const store = configureStore({
    reducer: {
        strategy: strategyReducer,
        history: historyReducer,
        preferences: preferencesReducer
    },
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
