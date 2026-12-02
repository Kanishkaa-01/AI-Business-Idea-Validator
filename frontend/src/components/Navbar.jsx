import React, { useState } from 'react';
import { NavLink, Link } from 'react-router-dom';
import { Menu, X, BarChart3, History, Home as HomeIcon, Lightbulb } from 'lucide-react';

const navLinks = [
  { name: 'Home', path: '/', icon: HomeIcon },
  { name: 'Analysis Report', path: '/analysis', icon: BarChart3 },
  { name: 'History', path: '/history', icon: History }
];

export default function Navbar() {
  const [isOpen, setIsOpen] = useState(false);

  const getLinkClasses = ({ isActive }) =>
    `flex items-center gap-2 px-3.5 py-2 rounded-lg text-xs font-medium transition ${
      isActive
        ? 'bg-blue-50 text-blue-700 font-semibold'
        : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
    }`;

  return (
    <header className="sticky top-0 z-50 bg-white border-b border-slate-200">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-lg bg-blue-600 flex items-center justify-center text-white font-bold text-base shadow-sm">
              <Lightbulb className="h-5 w-5" />
            </div>
            <span className="text-base font-bold tracking-tight text-slate-900">
              Business Idea Validator
            </span>
          </Link>

          <nav className="hidden md:flex items-center gap-1">
            {navLinks.map(({ name, path, icon: Icon }) => (
              <NavLink key={path} to={path} end={path === '/'} className={getLinkClasses}>
                <Icon className="h-4 w-4" />
                <span>{name}</span>
              </NavLink>
            ))}
          </nav>

          <div className="md:hidden flex items-center">
            <button
              onClick={() => setIsOpen(!isOpen)}
              className="p-2 rounded-lg text-slate-600 hover:text-slate-900 hover:bg-slate-100 focus:outline-none"
              aria-label="Toggle menu"
            >
              {isOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>
      </div>

      {isOpen && (
        <div className="md:hidden border-t border-slate-200 bg-white px-4 py-3 space-y-1">
          {navLinks.map(({ name, path, icon: Icon }) => (
            <NavLink
              key={path}
              to={path}
              end={path === '/'}
              onClick={() => setIsOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-sm font-medium ${
                  isActive ? 'bg-blue-50 text-blue-700 font-semibold' : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
                }`
              }
            >
              <Icon className="h-4 w-4" />
              <span>{name}</span>
            </NavLink>
          ))}
        </div>
      )}
    </header>
  );
}
