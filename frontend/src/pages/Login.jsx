import React, { useState, useContext } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { AuthContext } from '../context/AuthContext';
import api from '../api';
import { Loader2, Eye, EyeOff, GraduationCap } from 'lucide-react';

const Login = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useContext(AuthContext);
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const response = await api.post('/auth/login', { email, password });
      if (response.data.success) {
        const { access_token, role, user } = response.data.data;
        login(user, role, access_token);
        navigate(role === 'admin' ? '/admin' : '/');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Invalid email or password.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen dot-pattern flex items-center justify-center p-4 bg-background">
      <div className="w-full max-w-sm animate-slide-up">

        {/* Brand */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-primary-container mb-4">
            <GraduationCap className="w-7 h-7 text-primary" />
          </div>
          <h1 className="font-headline text-2xl font-bold text-on-surface">EduVision Attendence marker</h1>
          <p className="text-sm text-on-surface-variant mt-1">AI-Powered Classroom Attendance</p>
        </div>

        {/* Card */}
        <div className="card p-6">
          <h2 className="font-headline text-lg font-semibold text-on-surface mb-1">Sign in to your account</h2>
          <p className="text-sm text-on-surface-variant mb-6">Welcome back, Professor</p>

          {error && (
            <div className="mb-4 px-3 py-2.5 rounded-lg text-sm font-medium animate-fade-in"
              style={{ background: '#fee2e2', color: '#991b1b', border: '1px solid #fca5a5' }}>
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-on-surface-variant uppercase tracking-wider mb-1.5">
                Email Address
              </label>
              <input
                id="login-email"
                type="email"
                required
                className="input-field"
                placeholder="faculty@college.edu"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-on-surface-variant uppercase tracking-wider mb-1.5">
                Password
              </label>
              <div className="relative">
                <input
                  id="login-password"
                  type={showPassword ? 'text' : 'password'}
                  required
                  className="input-field pr-10"
                  placeholder="••••••••"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-on-surface-variant hover:text-on-surface transition-colors"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <button
              id="login-submit"
              type="submit"
              disabled={loading}
              className="btn-primary w-full py-2.5"
            >
              {loading
                ? <Loader2 className="w-4 h-4 animate-spin" />
                : 'Sign In'}
            </button>
          </form>

          <p className="text-center text-sm text-on-surface-variant mt-5">
            New faculty member?{' '}
            <Link to="/register" className="text-primary font-semibold hover:underline">
              Create account
            </Link>
          </p>
        </div>

        <p className="text-center text-xs text-on-surface-variant mt-5 opacity-60">
          Secured with JWT · Face data processed in-memory only
        </p>
      </div>
    </div>
  );
};

export default Login;
