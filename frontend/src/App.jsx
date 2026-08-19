import React, { useContext } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { AuthContext, AuthProvider } from './context/AuthContext';
import Sidebar from './components/Sidebar';

import Login from './pages/Login';
import Register from './pages/Register';
import TeacherDashboard from './pages/TeacherDashboard';
import LiveAttendance from './pages/LiveAttendance';
import Reports from './pages/Reports';
import StudentManagement from './pages/StudentManagement';
import AddStudentData from './pages/AddStudentData';
import AdminDashboard from './pages/AdminDashboard';

// ── Spinner (defined before it is used) ──────────────────────
const SpinnerPage = () => (
  <div className="flex items-center justify-center h-screen" style={{ background: '#f8fafc' }}>
    <svg
      className="w-8 h-8 animate-spin"
      style={{ color: '#4f46e5' }}
      xmlns="http://www.w3.org/2000/svg"
      fill="none"
      viewBox="0 0 24 24"
    >
      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z" />
    </svg>
  </div>
);

// ── Guard: redirect to login if unauthenticated ───────────────
const RequireAuth = ({ children }) => {
  const { user, loading } = useContext(AuthContext);
  if (loading) return <SpinnerPage />;
  if (!user) return <Navigate to="/login" replace />;
  return children;
};

// ── Guard: redirect to /admin if admin, or /login if unauth ──
const RequireTeacher = ({ children }) => {
  const { user, role, loading } = useContext(AuthContext);
  if (loading) return <SpinnerPage />;
  if (!user) return <Navigate to="/login" replace />;
  if (role === 'admin') return <Navigate to="/admin" replace />;
  return children;
};

// ── Guard: redirect to / if not admin ────────────────────────
const RequireAdmin = ({ children }) => {
  const { user, role, loading } = useContext(AuthContext);
  if (loading) return <SpinnerPage />;
  if (!user) return <Navigate to="/login" replace />;
  if (role !== 'admin') return <Navigate to="/" replace />;
  return children;
};

function AppInner() {
  const { user, role } = useContext(AuthContext);
  const isAuth = !!user && (role === 'teacher' || role === 'admin');

  return (
    <div className="flex h-screen overflow-hidden" style={{ background: '#f8fafc' }}>
      <Sidebar />
      <main
        style={{ marginLeft: isAuth ? undefined : 0 }}
        className={`flex-1 ${isAuth ? 'md:ml-60' : ''} h-full overflow-y-auto overflow-x-hidden`}
      >
        <div className={isAuth ? 'max-w-6xl mx-auto px-6 py-7 lg:px-8' : ''}>
          <Routes>
            {/* ── Public ──────────────────── */}
            <Route path="/login"    element={<Login />} />
            <Route path="/register" element={<Register />} />

            {/* ── Admin ───────────────────── */}
            <Route path="/admin" element={
              <RequireAdmin><AdminDashboard /></RequireAdmin>
            } />

            {/* ── Teacher ─────────────────── */}
            <Route path="/" element={
              <RequireTeacher><TeacherDashboard /></RequireTeacher>
            } />
            <Route path="/students" element={
              <RequireTeacher><StudentManagement /></RequireTeacher>
            } />
            <Route path="/students/:id/add-data" element={
              <RequireTeacher><AddStudentData /></RequireTeacher>
            } />
            <Route path="/live-attendance/:sessionId" element={
              <RequireTeacher><LiveAttendance /></RequireTeacher>
            } />
            <Route path="/reports" element={
              <RequireTeacher><Reports /></RequireTeacher>
            } />

            {/* ── Catch-all ───────────────── */}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </div>
      </main>
    </div>
  );
}

function App() {
  return (
    <AuthProvider>
      <Router>
        <AppInner />
      </Router>
    </AuthProvider>
  );
}

export default App;
