'use client';

import React from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Network, LineChart, History, Settings2, BrainCircuit } from 'lucide-react';

export default function Sidebar() {
  const pathname = usePathname();

  const navLinks = [
    { name: 'Analysis', href: '/', icon: LineChart },
    { name: 'History', href: '/history', icon: History },
    { name: 'Preferences', href: '/preferences', icon: Settings2, extraGutter: true },
    { name: 'Memory', href: '/memory', icon: BrainCircuit },
  ];

  return (
    <aside className="w-64 bg-white border-r border-[#f1f5f9] flex flex-col justify-between h-screen fixed top-0 left-0">
      {/* Top section */}
      <div className="flex flex-col">
        {/* Logo Area */}
        <div className="h-16 flex items-center px-6 mb-4">
          <div className="flex items-center gap-2">
            <div className="bg-indigo-600 p-1.5 rounded-md flex items-center justify-center">
              <Network className="text-white w-5 h-5" />
            </div>
            <span className="font-bold text-gray-900 tracking-tight">STRAT_ARCH</span>
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex flex-col px-3 gap-1">
          {navLinks.map((link) => {
            const isActive = pathname === link.href;
            const Icon = link.icon;

            return (
              <Link
                key={link.name}
                href={link.href}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-md font-medium text-sm transition-colors ${isActive
                  ? 'bg-indigo-50/50 text-indigo-600'
                  : 'text-gray-500 hover:text-gray-900 hover:bg-gray-50'
                  } ${link.extraGutter ? 'mt-4' : ''}`}
              >
                <Icon className="w-5 h-5" />
                {link.name}
              </Link>
            )
          })}
        </nav>
      </div>

      {/* Bottom section (Logo or empty) */}
      <div className="p-6 border-t border-[#f1f5f9] flex items-center justify-center">
        <div className="flex items-center gap-2 opacity-30">
          <Network className="text-gray-400 w-4 h-4" />
          <span className="text-[10px] font-bold text-gray-400 uppercase tracking-widest">Enterprise Neural Node</span>
        </div>
      </div>
    </aside>
  );
}
