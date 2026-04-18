import React from 'react';
import Sidebar from './Sidebar';
import Header from './Header';

export default function PageContainer({ children }: { children: React.ReactNode }) {
    return (
        <div className="flex min-h-screen bg-gray-50 font-sans">
            <Sidebar />
            <div className="flex-1 ml-64 flex flex-col">
                <Header />
                <main className="p-8 flex-1 overflow-y-auto">
                    <div className="max-w-6xl mx-auto space-y-6">
                        {children}
                    </div>
                </main>
            </div>
        </div>
    );
}
