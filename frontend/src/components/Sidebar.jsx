import React, { useContext } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { AuthContext } from '../context/AuthContext';
import { LayoutDashboard, Users, BarChart2, Settings, LogOut, GraduationCap, Video } from 'lucide-react';

const NAV_ITEMS = [
  { path: '/', icon: LayoutDashboard, label: 'Dashboard', exact: true },
  { path: '/students', icon: Users, label: 'Students' },
  { path: '/reports', icon: BarChart2, label: 'Reports' },
];

const ADMIN_NAV = [
  { path: '/admin', icon: Settings, label: 'Admin Console' },
];

const Sidebar = () => {
  const { user, role, logout } = useContext(AuthContext);
  const location = useLocation();
  const navigate = useNavigate();

  if (!user || (role !== 'teacher' && role !== 'admin')) return null;

  const isActive = (path, exact = false) => {
    if (exact || path === '/') return location.pathname === path;
    return location.pathname.startsWith(path);
  };

  const navItems = role === 'admin' ? ADMIN_NAV : NAV_ITEMS;

  return (
    <aside className="hidden md:flex w-60 h-screen fixed left-0 top-0 flex-col z-20 bg-surface"
      style={{ borderRight: '1px solid #e2e8f0' }}>

      {/* Brand */}
      <div className="px-5 pt-6 pb-5" style={{ borderBottom: '1px solid #e2e8f0' }}>
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-primary-container flex items-center justify-center shrink-0">
            <GraduationCap className="w-5 h-5 text-primary" />
          </div>
          <div>
            <div className="font-headline font-bold text-sm text-on-surface leading-tight">EduVision Attendence marker</div>
            <div className="text-xs text-on-surface-variant">AI Attendance</div>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-4 space-y-0.5">
        <p className="px-3 mb-2 text-[10px] font-bold uppercase tracking-widest text-on-surface-variant opacity-60">
          {role === 'admin' ? 'Admin' : 'Menu'}
        </p>
        {navItems.map(({ path, icon: Icon, label, exact }) => {
          const active = isActive(path, exact);
          return (
            <Link key={path} to={path}
              className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-all duration-150"
              style={active ? {
                background: '#eef2ff',
                color: '#4f46e5',
              } : {
                color: '#475569',
              }}
              onMouseEnter={e => { if (!active) { e.currentTarget.style.background = '#f1f5f9'; e.currentTarget.style.color = '#0f172a'; } }}
              onMouseLeave={e => { if (!active) { e.currentTarget.style.background = 'transparent'; e.currentTarget.style.color = '#475569'; } }}
            >
              <Icon className="w-4 h-4 shrink-0" style={{ color: active ? '#4f46e5' : 'inherit' }} />
              {label}
            </Link>
          );
        })}
      </nav>

      {/* Start Session CTA */}
      {role === 'teacher' && (
        <div className="px-4 mb-4">
          <button
            onClick={() => navigate('/')}
            className="btn-primary w-full py-2.5 text-sm"
          >
            <Video className="w-4 h-4" />
            Start Session
          </button>
        </div>
      )}

      {/* User footer */}
      <div className="px-4 pb-5 pt-3" style={{ borderTop: '1px solid #e2e8f0' }}>
        <div className="flex items-center gap-3 mb-3 px-1">
          <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center text-white text-xs font-bold shrink-0">
            {user.name.charAt(0).toUpperCase()}
          </div>
          <div className="flex-1 min-w-0">
            <div className="text-sm font-semibold text-on-surface truncate">{user.name}</div>
            <div className="text-xs text-on-surface-variant capitalize">{role}</div>
          </div>
        </div>
        <button onClick={logout} className="btn-ghost w-full justify-start text-sm py-1.5">
          <LogOut className="w-4 h-4" />
          Sign Out
        </button>
      </div>
    </aside>
  );
};

export default Sidebar;
