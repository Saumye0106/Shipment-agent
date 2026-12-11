import React from 'react';
import { Search, Plus } from 'lucide-react';
import { useLocation } from 'react-router-dom';
import { Button } from '../ui/Button';

export const Header: React.FC = () => {
  const location = useLocation();
  const getTitle = () => {
    if (location.pathname === '/' || location.pathname === '/results') return 'DASHBOARD';
    return location.pathname.substring(1).toUpperCase();
  };

  return (
    <header className="h-24 w-full flex items-center justify-between px-8 bg-[#f8fafc] z-40 sticky top-0">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          {getTitle()}
        </h1>
        {location.pathname === '/' && <p className="text-sm text-slate-500 mt-1">See all your shipment overview here.</p>}
      </div>

      <div className="flex items-center gap-4">
        <div className="relative flex items-center h-11 w-72 rounded-full bg-white border border-gray-100 px-4">
          <Search size={18} className="text-slate-400" />
          <input 
            type="text" 
            placeholder="Search tracking number" 
            className="w-full bg-transparent border-none outline-none ml-3 text-sm text-slate-900 placeholder:text-slate-400"
          />
        </div>
        
        <Button variant="primary" className="h-11 px-5 font-bold tracking-wide">
          <Plus size={18} strokeWidth={3} />
          Add Load
        </Button>
      </div>
    </header>
  );
};