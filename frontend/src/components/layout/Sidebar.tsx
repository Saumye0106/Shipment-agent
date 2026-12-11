import React from 'react';
import { NavLink } from 'react-router-dom';
import { Home, Truck, FileText, Users, Clock, MessageSquare, Headphones, Settings, User } from 'lucide-react';

export const Sidebar: React.FC = () => {
  const navItems = [
    { icon: <Home size={22} />, path: '/' },
    { icon: <Truck size={22} />, path: '/trucks' },
    { icon: <FileText size={22} />, path: '/documents' },
    { icon: <Users size={22} />, path: '/users' },
    { icon: <Clock size={22} />, path: '/history' },
    { icon: <MessageSquare size={22} />, path: '/messages' },
  ];
  
  const bottomItems = [
    { icon: <Headphones size={22} />, path: '/support' },
    { icon: <Settings size={22} />, path: '/settings' },
  ];

  return (
    <aside className="w-20 bg-white border-r border-gray-100 flex flex-col items-center py-6 h-screen sticky top-0 left-0 z-50">
      <div className="text-primary-500 mb-8 font-bold text-2xl">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" className="w-8 h-8">
          <path strokeLinecap="round" strokeLinejoin="round" d="M4 7l16 5-16 5V7z" />
        </svg>
      </div>
      <nav className="flex-1 flex flex-col gap-4 w-full items-center">
        {navItems.map((item, i) => (
          <NavLink
            key={i}
            to={item.path}
            className={({ isActive }) => `p-3 rounded-xl transition-all duration-200 ${isActive ? 'bg-primary-500 text-slate-900' : 'text-slate-400 hover:text-primary-500 hover:bg-gray-50'}`}
          >
            {item.icon}
          </NavLink>
        ))}
      </nav>
      <div className="flex flex-col gap-4 w-full items-center mb-6">
        {bottomItems.map((item, i) => (
          <NavLink
            key={i}
            to={item.path}
            className={({ isActive }) => `p-3 rounded-xl transition-all duration-200 ${isActive ? 'bg-primary-500 text-slate-900' : 'text-slate-400 hover:text-primary-500 hover:bg-gray-50'}`}
          >
            {item.icon}
          </NavLink>
        ))}
      </div>
      <div className="mt-4">
        <div className="w-10 h-10 rounded-full bg-slate-100 flex items-center justify-center text-slate-600">
          <User size={20} />
        </div>
      </div>
    </aside>
  );
};